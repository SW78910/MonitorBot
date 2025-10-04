import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

from scripts.python_scripts.kameleo.config import LOG_LEVEL, VGG_ACCOUNTS_JSON, VGG_LOGIN_RETRIES
from scripts.python_scripts.kameleo.logging_config import setup_logger
from scripts.python_scripts.kameleo.kameleo_setup_script_error import KameleoSetupScriptError
from scripts.python_scripts.kameleo.python_ms_client import PythonMSClient
from scripts.python_scripts.kameleo.redis_cache import (
    get_redis_connection,
    get_vgg_account,
    cache_vgg_account,
    delete_vgg_account,
)

log = setup_logger("setup_scripts.vgg_login", LOG_LEVEL, True)

"""
VGG login runner (clean + modular)

- Marks each account as "in use" in Redis just before login (TTL-backed).
- Calls the Python MS login endpoint.
- On success, updates `last_logged_in_vgg` (naive UTC ISO, no microseconds).
- Always releases the "in use" mark after each attempt.
- Keeps logging and error handling minimal.
"""

# ---------- IO ----------

def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    tmp.replace(path)

# ---------- Small utils ----------

def now_iso_naive_utc() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0).isoformat()

def build_login_payload(acct: Dict[str, Any], retries: int) -> Dict[str, Any]:
    return {
        "script_uuid": str(uuid.uuid4()),
        "profile_uuid": acct["kameleo_profile_uuid"],
        "email": acct["email"],
        "password": acct["password"],
        "retries": retries,
    }

def is_success(body: Dict[str, Any]) -> bool:
    so = body.get("status_object")
    return (isinstance(so, dict) and so.get("current_status") == "success") or ("status_object" not in body)

def validate_accounts_map(data: Any) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise KameleoSetupScriptError(f"{VGG_ACCOUNTS_JSON} must be a JSON object map")
    return data

def missing_required(acct: Dict[str, Any]) -> Tuple[str, ...]:
    return tuple(k for k in ("kameleo_profile_uuid", "email", "password") if not acct.get(k))

# ---------- Redis helpers (thin) ----------

def is_marked_running(r, account_id: str) -> bool:
    try:
        return get_vgg_account(r, account_id) is not None
    except Exception:
        log.exception(f"Redis GET failed for {account_id}")
        # Treat as busy to avoid double-running when Redis is flaky
        return True

def mark_running(r, account_id: str, acct: Dict[str, Any]) -> None:
    try:
        cache_vgg_account(
            r,
            account_id,
            {"email": acct["email"], "profile_uuid": acct["kameleo_profile_uuid"], "started_at": now_iso_naive_utc()},
        )
    except Exception as e:
        # Keep behavior: escalate as domain error
        raise KameleoSetupScriptError(f"Redis SET failed for {account_id}: {e}") from e

def release_running(r, account_id: str) -> None:
    # keep 2 attempts, but simplify the logging (use exception in handlers)
    for attempt in (1, 2):
        try:
            delete_vgg_account(r, account_id)
            return
        except Exception:
            log.exception(f"Redis DEL attempt {attempt} failed for {account_id}")
    # After two failures, proceed (non-fatal, mirrors original intent)

# ---------- Per-account flow ----------

def login_one_account(ms: PythonMSClient, r, account_id: str, acct: Dict[str, Any]) -> bool:
    missing = missing_required(acct)
    if missing:
        log.warning(f"Skip {account_id}: missing {', '.join(missing)}")
        return False

    if is_marked_running(r, account_id):
        log.info(f"Busy - skipping {account_id}")
        return False

    mark_running(r, account_id, acct)
    try:
        payload = build_login_payload(acct, retries=VGG_LOGIN_RETRIES)
        log.debug(f"Logging In - acct={account_id} email={acct['email']} profile_uuid={acct['kameleo_profile_uuid']}")
        body = ms.vgg_login(payload)
        
        if is_success(body):
            acct["last_logged_in_vgg"] = now_iso_naive_utc()
            log.info(f"Success - acct={account_id}, last_logged_in_vgg={acct['last_logged_in_vgg']}")
            return True

        hint = body.get("script_success_message") or body.get("error") or str(body)[:200]
        log.error(f"Failed - acct={account_id} status={hint}")
        return False

    except Exception:
        log.exception(f"Login error for {account_id}")
        return False
    finally:
        release_running(r, account_id)

# ---------- Orchestration ----------

def run_login() -> None:
    log.info("Starting VGG login")
    accounts_path = Path(VGG_ACCOUNTS_JSON)
    accounts = validate_accounts_map(read_json(accounts_path))

    ms = PythonMSClient()
    r = get_redis_connection()

    total = len(accounts)
    successes = 0
    updated = False

    for account_id, acct in accounts.items():
        if login_one_account(ms, r, account_id, acct):
            successes += 1
            updated = True
            # persist after each success for resilience
            write_json_atomic(accounts_path, accounts)

    if updated:
        write_json_atomic(accounts_path, accounts)

    log.info(f"VGG login complete - total={total} ok={successes} failed={total - successes}")

# ---------- CLI ----------

def main() -> None:
    run_login()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.exception("Unhandled error in VGG login runner")
        raise KameleoSetupScriptError(str(e))
