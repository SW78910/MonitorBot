import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import requests
import config
from logging_config import setup_logger

log = setup_logger("setup_scripts.create_profiles", config.LOG_LEVEL)


# --------- small IO helpers ---------

def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json_atomic(path: Path, data: Any) -> None:
    print(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    tmp.replace(path)


def write_text_atomic(path: Path, lines: List[str]) -> None:
    print(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(line.rstrip("\n") + "\n")
    tmp.replace(path)


def read_proxies_take(path: Path, count: int) -> Tuple[List[str], List[str]]:
    """
    Read proxies from file, return (used[:count], remaining).
    Ignores blank lines; preserves order for non-blank.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        return [], []

    with path.open("r", encoding="utf-8") as f:
        all_lines = [ln.strip() for ln in f.readlines()]

    proxies = [ln for ln in all_lines if ln]
    used = proxies[:count]
    remaining = proxies[count:]
    return used, remaining


# --------- payload / http ---------

def build_payload(
    profiles_in: List[Dict[str, Any]],
    proxies_in: List[str],
    export_dir: Path,
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """
    Pair profiles (customer_name, profile_email) with proxies in order.
    Returns (payload, email->proxy map).
    """
    n = min(len(profiles_in), len(proxies_in))
    if n == 0:
        raise ValueError("No proxies available to pair with profiles")

    # Keep only the first n profiles to match available proxies
    paired_profiles = []
    email_to_proxy: Dict[str, str] = {}

    for i in range(n):
        entry = profiles_in[i]
        try:
            customer_name = str(entry["customer_name"])
            profile_email = str(entry["profile_email"])
        except KeyError as e:
            raise ValueError(f"Profile #{i+1} missing field: {e.args[0]}") from e

        proxy = str(proxies_in[i])
        email_to_proxy[profile_email] = proxy

        paired_profiles.append({
            "customer_name": customer_name,
            "profile_email": profile_email,
            "proxy": proxy,                          # server parses this
            "export_path_dir": str(export_dir),      # uniform default
        })

    payload = {"profiles_to_create": paired_profiles}
    return payload, email_to_proxy


def call_create_batch(url: str, payload: Dict[str, Any], timeout_s: int) -> Dict[str, Any]:
    log.info(f"POST {url}")
    resp = requests.post(url, json=payload, timeout=timeout_s)
    log.info(f"Status {resp.status_code}")
    body = resp.json()
    if resp.status_code >= 400:
        raise RuntimeError(f"Server error {resp.status_code}: {body}")
    return body


# --------- write outputs ---------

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
        name = item.get("profile_name")
        extra = item.get("extra", {})
        customer = extra.get("customer_name")
        email = extra.get("profile_email")

        if not uuid:
            log.warning("Skipping response item without 'profile_uuid'")
            continue

        current[uuid] = {
            "kameleo_profile_uuid": uuid,
            "kameleo_profile_name": name,
            "customer_name": customer,
            "profile_email": email,
            "proxy_str": "",   # filled in below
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
    # Fill proxy_str fields
    data = read_json(browser_profiles_json)
    if not isinstance(data, dict):
        data = {}

    for item in created_profiles:
        uuid = item.get("profile_uuid")
        extra = item.get("extra", {})
        email = extra.get("profile_email")
        if uuid and uuid in data:
            data[uuid]["proxy_str"] = email_to_proxy.get(email, "")

    write_json_atomic(browser_profiles_json, data)

    # Move proxies - remove used from source, append to active
    write_text_atomic(src_proxy_file, remaining_proxies)
    active_proxy_file.parent.mkdir(parents=True, exist_ok=True)
    with active_proxy_file.open("a", encoding="utf-8") as f:
        for p in used_proxies:
            f.write(p + "\n")
    log.info(f"Moved {len(used_proxies)} proxies -> {active_proxy_file}, {len(remaining_proxies)} remaining in {src_proxy_file}")


# --------- main orchestration ---------

def main() -> None:
    log.info("Starting create_profiles script")

    # Ensure default export dir exists
    config.KAMELEO_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Load profiles (list of {customer_name, profile_email})
    profiles_list = read_json(config.CREATE_PROFILES_JSON)
    if not isinstance(profiles_list, list):
        raise ValueError("Input JSON must be a list of profile objects")

    # Take as many proxies as profiles (or fewer if not enough)
    used_proxies, remaining_proxies = read_proxies_take(
        config.PROFILE_PROXIES_TXT, count=len(profiles_list)
    )
    if not used_proxies:
        raise ValueError(f"No proxies available in {config.PROFILE_PROXIES_TXT}")

    payload, email_to_proxy = build_payload(
        profiles_in=profiles_list,
        proxies_in=used_proxies,
        export_dir=config.KAMELEO_EXPORT_DIR,
    )

    # Call MS
    body = call_create_batch(
        config.BROWSER_MS_CREATE_URL, payload, config.HTTP_TIMEOUT_SECONDS
    )

    created_profiles = body.get("created_profiles", [])
    if not isinstance(created_profiles, list) or not created_profiles:
        raise RuntimeError("No 'created_profiles' found in response body")

    # Merge core profile info
    merge_browser_profiles(created_profiles, config.BROWSER_PROFILES_JSON)

    # Fill proxies + move used proxies from source -> active
    fill_proxy_fields_and_move_proxies(
        created_profiles=created_profiles,
        email_to_proxy=email_to_proxy,
        browser_profiles_json=config.BROWSER_PROFILES_JSON,
        used_proxies=used_proxies[:len(created_profiles)],
        remaining_proxies=remaining_proxies,
        src_proxy_file=config.PROFILE_PROXIES_TXT,
        active_proxy_file=config.ISP_PROFILE_PROXIES_ACTIVE,
    )

    log.info("Done.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.exception(f"Script failed: {e}")
        raise
