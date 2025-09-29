import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
from scripts.python_scripts.kameleo.config import (
    LOG_LEVEL,
    KAMELEO_EXPORT_DIR,
    CREATE_PROFILES_JSON,
    PROFILE_PROXIES_TXT,
    BROWSER_PROFILES_JSON,
    ISP_PROFILE_PROXIES_ACTIVE,
)
from scripts.python_scripts.kameleo.logging_config import setup_logger
from scripts.python_scripts.kameleo.kameleo_setup_script_error import KameleoSetupScriptError
from scripts.python_scripts.kameleo.python_ms_client import PythonMSClient


log = setup_logger("setup_scripts.create_profiles", LOG_LEVEL)

# --- small IO ---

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

def write_text_atomic(path: Path, lines: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(line.rstrip("\n") + "\n")
    tmp.replace(path)

def read_proxies_take(path: Path, count: int) -> Tuple[List[str], List[str]]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        return [], []
    with path.open("r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f.readlines()]
    proxies = [ln for ln in lines if ln]
    return proxies[:count], proxies[count:]

# --- payload ---

def build_payload(
    profiles_in: List[Dict[str, Any]],
    proxies_in: List[str],
    export_dir: Path,
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    n = min(len(profiles_in), len(proxies_in))
    if n == 0:
        raise KameleoSetupScriptError("No proxies available to pair with profiles")

    paired, email_to_proxy = [], {}
    for i in range(n):
        entry = profiles_in[i]
        try:
            customer_name = str(entry["customer_name"])
            profile_email = str(entry["profile_email"])
        except Exception:
            raise KameleoSetupScriptError(f"Profile #{i+1} missing required fields")
        proxy = str(proxies_in[i])
        email_to_proxy[profile_email] = proxy
        paired.append({
            "customer_name": customer_name,
            "profile_email": profile_email,
            "proxy": proxy,
            "export_path_dir": str(export_dir),
        })

    return {"profiles_to_create": paired}, email_to_proxy

# --- outputs ---

def merge_browser_profiles(created_profiles: List[Dict[str, Any]], output_json: Path) -> Dict[str, Any]:
    current: Dict[str, Any] = {}
    if output_json.exists():
        try:
            existing = read_json(output_json)
            if isinstance(existing, dict):
                current = existing
        except Exception:
            log.warning(f"Could not read existing {output_json}; will overwrite")

    for item in created_profiles:
        uuid = item.get("profile_uuid")
        if not uuid:
            log.warning("Skipping response item without 'profile_uuid'")
            continue
        extra = item.get("extra", {})
        current[uuid] = {
            "kameleo_profile_uuid": uuid,
            "kameleo_profile_name": item.get("profile_name"),
            "customer_name": extra.get("customer_name"),
            "profile_email": extra.get("profile_email"),
            "proxy_str": "",
            "clipped": False,
        }

    write_json_atomic(output_json, current)
    return current

def fill_proxy_fields_and_move_proxies(
    created_profiles: List[Dict[str, Any]],
    email_to_proxy: Dict[str, str],
    browser_profiles_json: Path,
    used_proxies: List[str],
    remaining_proxies: List[str],
    src_proxy_file: Path,
    active_proxy_file: Path,
) -> None:
    data = read_json(browser_profiles_json)
    if not isinstance(data, dict):
        data = {}

    for item in created_profiles:
        uuid = item.get("profile_uuid")
        email = item.get("extra", {}).get("profile_email")
        if uuid and uuid in data:
            data[uuid]["proxy_str"] = email_to_proxy.get(email, "")

    write_json_atomic(browser_profiles_json, data)
    write_text_atomic(src_proxy_file, remaining_proxies)
    active_proxy_file.parent.mkdir(parents=True, exist_ok=True)
    with active_proxy_file.open("a", encoding="utf-8") as f:
        for p in used_proxies:
            f.write(p + "\n")
    log.info(f"Moved {len(used_proxies)} proxies -> {active_proxy_file}, {len(remaining_proxies)} remaining in {src_proxy_file}")

# --- main ---

def main() -> None:
    log.info("Starting create_profiles")
    KAMELEO_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    profiles_list = read_json(CREATE_PROFILES_JSON)
    if not isinstance(profiles_list, list):
        raise KameleoSetupScriptError("Input JSON must be a list of profile objects")

    used_proxies, remaining_proxies = read_proxies_take(PROFILE_PROXIES_TXT, count=len(profiles_list))
    if not used_proxies:
        raise KameleoSetupScriptError(f"No proxies available in {PROFILE_PROXIES_TXT}")

    payload, email_to_proxy = build_payload(
        profiles_in=profiles_list,
        proxies_in=used_proxies,
        export_dir=KAMELEO_EXPORT_DIR,
    )

    ms = PythonMSClient()
    body = ms.profiles_create_batch(payload)
    created_profiles = body["created_profiles"]
    if not created_profiles:
        raise KameleoSetupScriptError("Empty 'created_profiles' in response")

    merge_browser_profiles(created_profiles, BROWSER_PROFILES_JSON)

    fill_proxy_fields_and_move_proxies(
        created_profiles=created_profiles,
        email_to_proxy=email_to_proxy,
        browser_profiles_json=BROWSER_PROFILES_JSON,
        used_proxies=used_proxies[:len(created_profiles)],
        remaining_proxies=remaining_proxies,
        src_proxy_file=PROFILE_PROXIES_TXT,
        active_proxy_file=ISP_PROFILE_PROXIES_ACTIVE,
    )

    log.info("Done.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.exception(str(e))
        raise KameleoSetupScriptError(str(e))
