import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Tuple
import requests
import config
from logging_config import setup_logger

log = setup_logger("vgg_login", config.LOG_LEVEL)


# ---- tiny IO helpers ----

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


# ---- login call ----

def build_login_payload(account: Dict[str, Any], retries: int) -> Dict[str, Any]:
    """
    Build VGGLoginBody payload from vgg_accounts.json entry.
    VGGLoginBody extends ScriptCommon: script_uuid, profile_uuid, email, password, retries.
    """
    return {
        "script_uuid": str(uuid.uuid4()),
        "profile_uuid": account["kameleo_profile_uuid"],
        "email": account["email"],
        "password": account["password"],
        "retries": retries,
    }


def call_login(url: str, payload: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """
    POST login; return (success, body).
    Success = HTTP 2xx AND (status_object.current_status == 'success' if present).
    Uses (connect, read) timeouts and 'Connection: close'.
    """
    resp = requests.post(
        url,
        json=payload,
        headers={"Connection": "close", "Content-Type": "application/json"},
        timeout=(config.CONNECT_TIMEOUT_SECONDS, config.SCRIPT_TIMEOUT_SECONDS),
    )

    # Try to parse JSON regardless of status; helpful for logging
    try:
        body = resp.json()
    except ValueError:
        body = {"_non_json_body": resp.text[:500]}

    ok_http = 200 <= resp.status_code < 300
    status_ok = body.get("status_object", {}).get("current_status") == "success"

    success = ok_http and (status_ok or "status_object" not in body)
    return success, body


# ---- main orchestration ----

def main() -> None:
    log.info("Starting VGG login run")

    accounts_raw = read_json(config.VGG_ACCOUNTS_JSON)
    if not isinstance(accounts_raw, dict):
        raise ValueError(f"{config.VGG_ACCOUNTS_JSON} must be a JSON object map")

    updated_any = False
    total = len(accounts_raw)
    successes = 0
    failures = 0

    for vgg_account_uuid, acct in accounts_raw.items():
        # Validate required fields
        missing = [k for k in ("kameleo_profile_uuid", "email", "password") if k not in acct or not acct[k]]
        if missing:
            log.warning(f"Skipping {vgg_account_uuid}: missing {', '.join(missing)}")
            continue

        payload = build_login_payload(acct, retries=config.VGG_LOGIN_RETRIES)

        # Minimal, useful logs (avoid logging passwords)
        log.info(f"Login: acct={vgg_account_uuid} email={acct['email']} profile_uuid={acct['kameleo_profile_uuid']}")

        try:
            success, body = call_login(config.BROWSER_MS_VGG_LOGIN_URL, payload)
        except requests.RequestException as e:
            failures += 1
            log.error(f"HTTP error for {vgg_account_uuid}: {e}")
            continue

        if success:
            successes += 1
            now_str = datetime.now().replace(microsecond=0).isoformat()
            acct["last_logged_in_vgg"] = now_str
            updated_any = True
            log.info(f"Success: acct={vgg_account_uuid}, last_logged_in_vgg={now_str}")
            # Persist after each success (so partial progress is saved)
            write_json_atomic(config.VGG_ACCOUNTS_JSON, accounts_raw)
        else:
            failures += 1
            # Keep log concise: status code + a small hint from body
            hint = body.get("script_success_message") or body.get("error") or body.get("_non_json_body") or str(body)[:200]
            log.error(f"Failed: acct={vgg_account_uuid} status={hint}")

    if updated_any:
        # Ensure final write (harmless if already written per-success)
        write_json_atomic(config.VGG_ACCOUNTS_JSON, accounts_raw)

    log.info(f"VGG login run complete: total={total} ok={successes} failed={failures}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.exception(f"Script failed: {e}")
        raise
