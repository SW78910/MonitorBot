# MonitorBot systemd
## What this is
- Manage local processes via `systemd --user`.
- Long-running: `rust-monitor.service`.
- One-shot with schedule: `vgg-login.service` + `vgg-login@.timer`.
- Python deps prepared by `python-scripts-setup.service` (auto-runs when `vgg-login.service` runs).

## Layout
- systemd/user/
  - python-scripts-setup.service — create venv, install/refresh deps (oneshot).
  - vgg-login.service — run Python login (oneshot); Requires=python-scripts-setup.service.
  - vgg-login@.timer — template timer (OnUnitActiveSec=%i) to run vgg-login.service periodically.
  - rust-monitor.service — Rust monitor daemon (long-running).

- systemd/scripts/symlinks/
  - `sync.sh` — symlink all units into `~/.config/systemd/user/` and reload.
  - `wipe.sh` — disable/stop and remove any symlinked units that point to this repo.

- systemd/scripts/manage/
  - `set_vgg_login_interval.sh <interval>` — enable exactly one `vgg-login@<interval>.timer` - disable others.
  - `enable_core.sh`, `disable_core.sh` — legacy - we prefer overall_usage scripts.

- systemd/scripts/logs/
  - `tail.sh` — live logs for browser-ms, rust-monitor, vgg-login.
  - `export.sh [SINCE]` — export logs to `logs/journal_exports/` (default since `-24h`).

- systemd/scripts/overall_usage/
  - `prepare_repo.sh` — chmod scripts, link units, quick dependency checks.
  - `vgg_setup.sh [interval]` — set/enable timer (default `30min`).
  - `vgg_run.sh` — run `vgg-login.service` once now (does not start the timer).
  - `rust_monitor_setup.sh` — enable+start `rust-monitor.service`.
  - `rust_monitor_run.sh` — start or restart `rust-monitor.service`.
  - `stop_all.sh` — disable all `vgg-login@*.timer`, stop `vgg-login.service`, disable+stop `rust-monitor.service`.
  - `status_all.sh` — status snapshot for services; list timers.
  - `reset_units.sh` — wipe then relink unit symlinks.

## Prereqs
- systemd user services available (`systemctl --user`).
- `python3` with `venv`.
- `docker` + `docker compose` plugin.
- the wreq prerequisite installation.
- setting up the `systemd/env` files.

## First-time setup (paths from repo root)
- chmod + link units -
  - `chmod +x systemd/scripts/**/*.sh`
  - `systemd/scripts/overall_usage/prepare_repo.sh`

- set the VGG timer (continuous schedule) -
  - `systemd/scripts/overall_usage/vgg_setup.sh 30min`

- run VGG once now (pulls in python-scripts-setup.service) -
  - `systemd/scripts/overall_usage/vgg_run.sh`

- enable and start rust monitor -
  - `systemd/scripts/overall_usage/rust_monitor_setup.sh`

- check status -
  - `systemd/scripts/overall_usage/status_all.sh`

## VGG Login (scheduled Python)
- set/enable timer (examples: `5min`, `300s`, `1h`) -
  - `systemd/scripts/overall_usage/vgg_setup.sh 30min`
- run once now -
  - `systemd/scripts/overall_usage/vgg_run.sh`
- change interval later -
  - `systemd/scripts/manage/set_vgg_login_interval.sh 1h`

Note - `vgg_run.sh` runs once and does not affect the timer; `vgg_setup.sh` controls continuous runs.

## Rust Monitor (long-running)
- enable + start -
  - `systemd/scripts/overall_usage/rust_monitor_setup.sh`
- restart / start -
  - `systemd/scripts/overall_usage/rust_monitor_run.sh`

## Stop / Status / Reset
- stop everything -
  - `systemd/scripts/overall_usage/stop_all.sh`
- status snapshot -
  - `systemd/scripts/overall_usage/status_all.sh`
- reset unit symlinks (wipe → relink) -
  - `systemd/scripts/overall_usage/reset_units.sh`

## Logs
- live tail -
  - `systemd/scripts/logs/tail.sh`
- export to files (default `-24h`; example `-12h`) -
  - `systemd/scripts/logs/export.sh`
  - `systemd/scripts/logs/export.sh -12h`
- direct journal examples -
  - `journalctl --user -u rust-monitor.service -f`
  - `journalctl --user -t vgg-login -f`

## Notes
- ensure env file exists: `systemd/env/kameleo-scripts.env` (path referenced by `vgg-login.service`).
- `vgg-login.service` is oneshot and not enabled; timer instances (`vgg-login@<interval>.timer`) handle scheduling.
- confirm `vgg-login.service` deps:
  - `Wants=network-online.target python-scripts-setup.service`
  - `After=network-online.target python-scripts-setup.service`
- if docker permissions error: add user to docker group and re-login (or `newgrp docker`).
