import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from config import LOG_LEVEL
from logging_config import setup_logger
from kameleo_setup_script_error import KameleoSetupScriptError
from setup_scripts.ms_client import PythonMSClient

log = setup_logger("setup_scripts.kameleo_utils_ms", LOG_LEVEL)


"""
CLI:
  python3 <path to script>.py clean_workspace
  python <path to script>.py get_all_profiles_in_workspace
  python <path to script>.py get_profile_status --profile-id <uuid>
"""

def _pretty(x: Any) -> str:
    try:
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=str)
    except Exception:
        return str(x)

def _summary(item: Dict[str, Any]) -> str:
    keep = {k: item[k] for k in ("profile_uuid","profile_id","status","running","name","browser","proxy","workspace","note") if k in item}
    return _pretty(keep or item)

# --- ops ---

def clean_workspace(client: PythonMSClient) -> None:
    body = client.profiles_clean_workspace()
    deleted = body["deleted_profiles"]
    log.info(f"Deleted {len(deleted)} profiles.")

def get_all_profiles_in_workspace(client: PythonMSClient) -> None:
    profiles = client.profiles_get_all()
    log.info(f"Found {len(profiles)} profiles")
    for p in profiles:
        log.info(f"Profile - {_pretty(p)}")

def get_profile_status(client: PythonMSClient, profile_id: str) -> None:
    statuses = client.profiles_get_statuses([profile_id])
    if not statuses:
        log.info(f"No status found for profile_id={profile_id}")
        return
    for i, st in enumerate(statuses, 1):
        log.info(f"[{i}/{len(statuses)}] status for {profile_id}: {_summary(st)}")

# --- CLI ---

def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Kameleo workspace utilities (MS-backed)")
    p.add_argument("op", choices=["clean_workspace","get_all_profiles_in_workspace","get_profile_status"])
    p.add_argument("--profile-id", dest="profile_id")
    args = p.parse_args(argv)

    try:
        client = PythonMSClient()

        if args.op == "clean_workspace":
            clean_workspace(client)
        elif args.op == "get_all_profiles_in_workspace":
            get_all_profiles_in_workspace(client)
        elif args.op == "get_profile_status":
            if not args.profile_id:
                p.error("--profile-id is required for get_profile_status")
            get_profile_status(client, args.profile_id)
        return 0

    except Exception as e:
        log.error(str(e))
        return 1

if __name__ == "__main__":
    sys.exit(main())
