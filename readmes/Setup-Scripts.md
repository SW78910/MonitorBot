# Intro
Within our `./browser_microservice/scripts/python_scripts/kameleo` folder we have various scripts we can run to setup kameleo profiles. We need our server running in the background, and the Kameleo CLI running too. See the env variable section for details on env variables. 

Before running all scripts we need to do the steps outlined in `Python-Ms.md` such as creating a venv, activating it, setting the pythonpath, running docker (for the login script) etc.

## Script Setup Files
If we want to create profiles, we need to populate the setup files at `./browser_microservice/scripts/python_scripts/kameleo/tmp_script_files`.

The `tmp_script_files/create_profiles.json` file looks like the below.

```json
[
  { "customer_name": "customer_1", "profile_email": "user1@example.com" },
  { "customer_name": "customer_2", "profile_email": "user2@example.com" },
  { "customer_name": "customer_3", "profile_email": "user3@example.com" }
]
```

And the `tmp_script_files/profile_proxies.txt` file is just a text file of proxies.

## Running Setup Scripts
To create profiles, please from `./browser_microservice` run `python3 scripts/python_scripts/kameleo/create_profiles.py`.

There's also a utils script, which can do things like cleaning the workspace - `python3 scripts/python_scripts/kameleo/kameleo_utils.py clean_workspace`.

Listing all profiles - `python3 scripts/python_scripts/kameleo/kameleo_utils.py get_all_profiles_in_workspace`.

And checking a profile's status - `python3 scripts/python_scripts/kameleo/kameleo_utils.py get_profile_status --profile-id <id>`.

To login profiles, please from `./browser_microservice` run `python3 scripts/python_scripts/kameleo/vgg_login.py`. Because this relies on redis, you'll need to run `docker compose up -d` from `./` before running the login script.

## File Writing
These scripts will write to files within the `./files/active` folder.

**Required Before Run**
- `tmp_script_files/create_profiles.json`
  - Used by create_profiles.
  - Must contain a list of profiles with fields: customer_name, profile_email.

- `tmp_script_files/profile_proxies.txt`
  - Used by create_profiles.
  - One proxy per line; blank lines are ignored. Order matters (paired in order with profiles).

- `./files/active/vgg_accounts.json`
  - Used by vgg_login.
  - Each account will be logged in, with the last logged in field updated.
  - A JSON object keyed by vgg_account_uuid. Each entry must include: kameleo_profile_uuid, email, password.

**Files Created/Updated By Scripts**
- `./files/active/browser_profiles.json` (created/merged by create_profiles)
  - A JSON map keyed by kameleo_profile_uuid containing basic profile info.
  - After creation, proxy_str is filled from the proxy assigned to that profile.
  - If the file exists, it’s merged, if not, it’s created.

- `tmp_script_files/profile_proxies.txt` (overwritten by create_profiles)
  - Rewritten to contain only the remaining (unused) proxies after profile creation.

- `./files/active/isp_profile_proxies_active.txt` (appended by create_profiles)
  - Appended with the proxies that were just used to create profiles (one per line). File is created if missing.
  
- `./files/active/vgg_acounts.json` (updated by vgg_login)
  - For each successful login, the entry’s last_logged_in_vgg is set to the current UTC time (naive ISO).
  - The file is written after each success (and once again at the end if there were changes).

- `./files/active/browser_profiles.json` (wiped by clean_workspace)
  - The clean_workspace kameleo_utils script wipes this.

- `./files/active/isp_profile_proxies_active.txt` (wiped by clean_workspace)
  - The clean_workspace kameleo_utils script wipes this.

**Other Dirs**
- KAMELEO_EXPORT_DIR (ensured by create_profiles)
  - The directory is created if missing. It’s passed through to the service (no files are written here by these scripts).

**Redis**
- Redis keys (pattern: VGG_ACCOUNT:<uuid>) are set/cleared by vgg_login to mark an account “in use” with a TTL; they are not persisted to disk.

## Env Vars
Then if we want to run our setup scripts which hit the microservice, our config file ensures all env variables have defaults. But if we didn't want to rely on defaults, and instead wanted to set all variables, we'd want a .env file which looks like the below. Here, LOG_LEVEL is the level of the logs which will be emitted from the script.

```
# --- helpers (for this file only) ---
REPO_ROOT="/Users/you/projects/myrepo"
SCRIPTS_DIR="${REPO_ROOT}/scripts"

# ---------- Paths ----------
CREATE_PROFILES_JSON="${SCRIPTS_DIR}/tmp_script_files/create_profiles.json"
PROFILE_PROXIES_TXT="${SCRIPTS_DIR}/tmp_script_files/profile_proxies.txt"

ACTIVE_DIR="${REPO_ROOT}/files/active"
BROWSER_PROFILES_JSON="${ACTIVE_DIR}/browser_profiles.json"
ISP_PROFILE_PROXIES_ACTIVE="${ACTIVE_DIR}/isp_profile_proxies_active.txt"
VGG_ACCOUNTS_JSON="${ACTIVE_DIR}/vgg_accounts.json"

KAMELEO_EXPORT_DIR="${SCRIPTS_DIR}/tmp/kameleo_exports"

# ---------- Service URL / HTTP ----------
BROWSER_MS_BASE_URL="http://localhost:5004"
HTTP_TIMEOUT_SECONDS="300"
CONNECT_TIMEOUT_SECONDS="5"

# ---------- Logging ----------
LOG_LEVEL="INFO"
SETUP_SCRIPTS_LOG_DIR="<path to setup scripts log dir>"

# ---------- Script-specific defaults ----------
VGG_LOGIN_RETRIES="2"

# ---------- Redis ----------
REDIS_URL="redis://localhost:6379"
VGG_REDIS_TTL_SECS="1200"
```
