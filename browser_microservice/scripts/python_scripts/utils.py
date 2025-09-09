import argparse
import sys
from typing import Any, Dict, List

from kameleo.local_api_client import KameleoLocalApiClient

import config
from logging_config import setup_logger

log = setup_logger("setup_scripts.kameleo_utils", config.LOG_LEVEL)


def _profile_summary(p: Any) -> Dict[str, Any]:
    """
    Best-effort serialization for logging.
    Prefers attributes .id/.name/.status; falls back to dict/vars.
    """
    try:
        out = {
            "id": getattr(p, "id", None),
            "name": getattr(p, "name", None),
            "status": getattr(p, "status", None),
        }
        # Trim Nones
        out = {k: v for k, v in out.items() if v is not None}
        if out:
            return out
    except Exception:
        pass

    if isinstance(p, dict):
        return p

    try:
        return {k: v for k, v in vars(p).items() if not k.startswith("_")}
    except Exception:
        return {"repr": repr(p)}


def clean_workspace(client: KameleoLocalApiClient) -> None:
    """
    Stop/delete all profiles in the workspace.
    Logs how many were removed.
    """
    try:
        profiles = client.profile.list_profiles() or []
        for prof in profiles:
            # If you need to stop first: client.profile.stop_profile(prof.id)
            client.profile.delete_profile(prof.id)
        log.info(f"Deleted {len(profiles)} profiles successfully.")
    except Exception as e:
        log.exception("Error cleaning workspace")
        raise RuntimeError(f"Error cleaning workspace: {e}") from e


def get_all_profiles_in_workspace(client: KameleoLocalApiClient) -> List[Any]:
    """
    Fetch all profiles and log them.
    """
    try:
        profiles = client.profile.list_profiles() or []
        summaries = [_profile_summary(p) for p in profiles]
        log.info(f"Found {len(summaries)} profiles")
        for s in summaries:
            log.info(f"Profile - {s}")
        return profiles
    except Exception as e:
        log.exception("Error fetching profiles")
        raise RuntimeError(f"Error fetching profiles: {e}") from e


def get_profile_status(client: KameleoLocalApiClient, profile_id: str) -> Any:
    """
    Fetch and log the status for a single profile.
    """
    try:
        status = client.profile.get_profile_status(profile_id)
        log.info(f"status for {profile_id}: {_profile_summary(status)}")
        return status
    except Exception as e:
        log.exception("Error fetching profile status")
        raise RuntimeError(f"Error fetching profile status - {e}") from e


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Kameleo workspace utilities"
    )
    parser.add_argument(
        "op",
        choices=[
            "clean_workspace",
            "get_all_profiles_in_workspace",
            "get_profile_status",
        ],
        help="Operation to perform",
    )
    parser.add_argument(
        "--profile-id",
        dest="profile_id",
        help="Required for get_profile_status",
    )

    args = parser.parse_args(argv)

    client = KameleoLocalApiClient(endpoint=config.KAMELEO_HTTP_ENDPOINT)

    try:
        if args.op == "clean_workspace":
            clean_workspace(client)
        elif args.op == "get_all_profiles_in_workspace":
            get_all_profiles_in_workspace(client)
        elif args.op == "get_profile_status":
            if not args.profile_id:
                parser.error("--profile-id is required for get_profile_status")
            get_profile_status(client, args.profile_id)
        else:
            parser.error(f"Unknown op: {args.op}")
        return 0
    except Exception as e:
        log.error(str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
