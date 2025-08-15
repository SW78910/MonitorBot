from __future__ import annotations
import time
from typing import List, Dict, Any, Tuple
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp

from logging_config import get_logger
from loaders.proxy_loader import load_proxies
from loaders.email_loader import load_emails
from camoufox_module.setup.browser import run_one_job_sync

log = get_logger("camoform.runner")

# ---- Top-level worker wrappers (must be picklable under spawn) ----

def _job_once(job: Dict[str, Any]) -> dict:
    """Run a single job once (called inside a worker process)."""
    return run_one_job_sync(
        url=job["url"],
        email_record=job["email_record"],
        proxy=job["proxy"],
        settings=job["settings"],
    )

def _job_with_retries(job_and_retries: Tuple[Dict[str, Any], int]) -> dict:
    """
    Retry wrapper around _job_once. Re-attempts in the same process.
    Receives (job_dict, retries).
    """
    job, retries = job_and_retries
    last = {"ok": False, "email": job["email_record"].get("email", ""), "proxy": job["proxy"].get("server", "")}
    for attempt in range(retries + 1):
        res = _job_once(job)
        if res.get("ok"):
            return res
        last = res
        time.sleep(1.0)
    return last

# ---- Orchestration ----

def run_all(
    *,
    url: str,
    proxies_path: str,
    emails_path: str,
    concurrency: int,
    settings: Dict[str, Any],
) -> List[dict]:
    """
    Run up to `concurrency` (capped at 5) Camoufox jobs in parallel processes.
    Pairs emails 1:1 with proxies.
    """
    # Load inputs
    proxies = load_proxies(proxies_path)
    emails = load_emails(emails_path)

    if len(proxies) < len(emails):
        raise RuntimeError(
            f"Need at least as many proxies as emails. "
            f"Got {len(proxies)} proxies for {len(emails)} emails."
        )

    workers = max(1, min(int(concurrency), 10))  # hard cap at 10
    retries = int(settings["retries"])

    # Build jobs: first N emails use first N proxies (1:1)
    assignments = list(zip(emails, proxies))
    jobs = [
        {
            "url": url,
            "email_record": email_record,
            "proxy": proxy,
            "settings": settings,
        }
        for (email_record, proxy) in assignments
    ]

    # Use spawn context for portability (Windows/macOS default). :contentReference[oaicite:3]{index=3}
    ctx = mp.get_context("spawn")
    results: List[dict] = []

    log.info("Starting pool: workers=%d, jobs=%d (retries=%d)", workers, len(jobs), retries)
    with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
        # pair each job with its retry count
        futs = [ex.submit(_job_with_retries, (job, retries)) for job in jobs]
        for fut in as_completed(futs):
            try:
                r = fut.result()
            except Exception as e:
                # Catch unexpected worker crashes (not just clean error returns)
                r = {"ok": False, "email": "", "proxy": "", "error": str(e)}
            results.append(r)

            # Central, simple logging
            if r.get("ok"):
                log.info("OK email=%s proxy=%s", r.get("email", ""), r.get("proxy", ""))
            else:
                log.error("FAIL email=%s proxy=%s err=%s",
                          r.get("email", ""), r.get("proxy", ""), r.get("error", "unknown"))

    # Optional summary
    ok = sum(1 for r in results if r.get("ok"))
    fail = len(results) - ok
    log.info("All done. Success=%d, Failed=%d", ok, fail)
    return results
