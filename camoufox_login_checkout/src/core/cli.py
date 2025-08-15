from __future__ import annotations
import argparse
import multiprocessing as mp

from config import Settings
from camoufox_module.setup.runner import run_all
from logging_config import get_logger


log = get_logger("camoform.cli")

def _parse_bool(s: str) -> bool:
    return str(s).lower() in {"1", "true", "t", "yes", "y"}

def _parse_humanize(val: str):
    v = str(val).strip().lower()
    if v in {"false", "0", ""}:
        return False
    if v in {"true", "1"}:
        return True
    try:
        return float(v)
    except ValueError:
        raise SystemExit("--humanize must be false|true|<float seconds>")

# This is the only place in the whole program where one needs to change settings defaults
# For the Settings dataclass
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="camoform",
        description="Run Camoufox browsers with per-instance proxies to fill forms (sync + multiprocessing)."
    )
    p.add_argument("command", choices=["run"], help="Use 'run' to execute jobs.")
    p.add_argument("--url", required=True, help="Target site URL to visit.")
    p.add_argument("--proxies", required=True, help="Path to proxies file (one per line).")
    p.add_argument("--emails", required=True, help="Path to emails file (csv or txt).")
    p.add_argument("--concurrency", type=int, default=1, help="Max concurrent browsers (cap 5).")
    p.add_argument("--headless", default="false", help="Run headless (true/false).")
    p.add_argument("--humanize", default="true", help="Humanize cursor (false|true|float seconds).")
    p.add_argument("--disable-coop", default="false", help="Disable COOP to allow iframe interactions (true/false).")
    p.add_argument("--block-images", default="false", help="Block image requests (true/false).")
    p.add_argument("--nav-timeout-ms", type=int, default=60_000, help="Navigation timeout ms.")
    p.add_argument("--retries", type=int, default=0, help="Retries per job on failure.")
    return p

def main():
    # For portability, ensure spawn (Win/macOS default; fine on Linux). :contentReference[oaicite:4]{index=4}
    try:
        mp.set_start_method("spawn")
    except RuntimeError:
        # Already set by parent/runtime—ignore
        pass

    parser = build_parser()
    args = parser.parse_args()

    if args.command != "run":
        parser.error("Unsupported command")

    settings = Settings(
        url=args.url,
        proxies_path=args.proxies,
        emails_path=args.emails,
        concurrency=int(args.concurrency),
        headless=_parse_bool(args.headless),
        humanize=_parse_humanize(args.humanize),
        disable_coop=_parse_bool(args.disable_coop),
        block_images=_parse_bool(args.block_images),
        navigation_timeout_ms=int(args.nav_timeout_ms),
        retries=int(args.retries),
    )

    log.info("Starting with concurrency=%d (hard cap 5)", settings.concurrency)
    results = run_all(
        url=settings.url,
        proxies_path=settings.proxies_path,
        emails_path=settings.emails_path,
        concurrency=settings.concurrency,
        settings={
            "headless": settings.headless,
            "humanize": settings.humanize,
            "disable_coop": settings.disable_coop,
            "block_images": settings.block_images,
            "navigation_timeout_ms": settings.navigation_timeout_ms,
            "retries": settings.retries,
        },
    )

    # Exit code: 0 if all ok, 1 otherwise
    fail = [r for r in results if not r.get("ok")]
    if fail:
        log.error("Some jobs failed (%d).", len(fail))
        raise SystemExit(1)
    log.info("All jobs succeeded.")
