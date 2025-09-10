# Browser Microservice
This is our browser microservice which executes headless browser scripts. The first sections of this README are notes on structure, limitations etc. Then we have one big final section which contains everything needed to setup, use, run this server.

## Structural Notes
### Code Structure
In our `browser_microservice/src/core/kameleo_core`, our `KameleoProfileService` wraps all the kameleo commands into `ClientStatusResponse` objects and then logs and returns them. Our `ScriptTaskManager` module does something similar. It calls the playwright runner, and logs and returns a `ScriptStatusResponse` object. However, one thing to note is that our `PlaywrightScriptRunner` module doesn't log or create these status objects. It just raises errors for the task manager to turn into an object and log.

Then in the endpoint, we log specifc endpoint errors such as a validation error, but generally leave the hardcode logging to core. 

The Kameleo SDK will raise automatically if the underlying api call returns a non 2xx code. When we have helper classes e.g. `PlaywrightScriptRunner` any helper methods we leave errors unhandled, and wrap caller code in a try/except to minimise need for error handling.

We always run our browser instances in headful mode, as it's maintained better.

### Script Endpoint Bodys
One thing is that all our schemas take in str(ints). We like to have all script input info as a string.

The other thing is that when calling with a listing, we expect to call with URL params so we can navigate to a page where a given listing ID is present.

## Production and Testing Notes
### General
So everything is unittested outside of the core Kameleo modules which use the Kameleo SDK. So the `KameleoProfileService` and `PlaywrightScriptRunner`, and our Playwright scripts we don't unittest. We just run integration tests on these. This could be changed in the future.

### Integration Testing
- Tests assume a server is already running at `http://127.0.0.1:5004` (don’t POST to `0.0.0.0`).
- wE use a shared `requests.Session` with **separate timeouts** and a long read window, e.g. `timeout=(5, 600)` (5s connect, 10m read).
- In the future we can switch tests to a tiny in-process WSGI (Werkzeug `make_server`) if we want the server lifecycle managed entirely by the test harness.

### Production Notes
- Serve Flask with a real WSGI server (e.g. Gunicorn); don’t use `app.run()` in prod.
- Set the Gunicorn worker timeout above your worst-case runtime, e.g.  
  `gunicorn app:app --workers 2 --threads 8 --timeout 600 --bind 0.0.0.0:5004`
- If you sit behind a proxy/load balancer, raise its upstream/idle read timeout **or** stream periodic bytes (heartbeat) to keep the connection alive.
- Preferably: offload long work to a queue and return **202 Accepted** with a `task_id`, then poll a status endpoint.

## Limitations
### To Improve
- In our finally block of our playwright runner, we currently just print. We could log here, if we raise it overwrites the previous error. So we need a solution to this.

### Future Additions
A list of things to add  (not in Notion).
- Overriding accounts - further than just changing a proxy.
- Import/export.
- Logging in into checkout script.
- Upgrade profile endpoint (browser version), kernels, folders.

## Project Setup and Usage
### Prerequisites
You must have kameleo installed on the machine which is to run the browser microservice. More details can be found here `https://kameleo.io/downloads`.

### Venv
To create a new venv please navigate to `./browser_microservice` and run `sh scripts/bash_scripts/new_venv.sh`.

Then to activate it please from the same location run `source venv/bin/activate`.

### Env Variables
So there are different env variables needed for different parts of this microservice. In order to run integration tests, you must set something which looks like the below as env variables.

```
PRODUCTION="FALSE"
VGG_TEST_EMAIL="<email here>"
VGG_TEST_PASSWORD="<password here>"
VGG_TEST_LISTING_URL="https://www.viagogo.co.uk/Concert-Tickets/Alternative-and-Indie/Coldplay-Tickets/E-155467758?quantity=2&sortDirection=0&sortBy=NEWPRICE"
VGG_TEST_LISTING_ID="10201959288"
VGG_TEST_EVENT_ID="155467758"
VGG_TEST_MIN_PRICE="250"
VGG_TEST_TICKET_QUANTITY="2"
VGG_TEST_CARD_LAST4="2162"
VGG_TEST_CVV="470"
```

Then if we want to run our setup scripts which hit the microservice, our config file ensures all env variables have defaults. But if we didn't want to rely on defaults, and instead wanted to set all variables, we'd want a .env file which looks like the below.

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
CREATE_BATCH_PATH="/v1/profiles/batch/create/post"
VGG_LOGIN_PATH="/v1/vgg/login/post"

HTTP_TIMEOUT_SECONDS="60"
CONNECT_TIMEOUT_SECONDS="5"
SCRIPT_TIMEOUT_SECONDS="600"

# ---------- Kameleo Local API ----------
KAMELEO_PORT="5050"
KAMELEO_IP="localhost"
KAMELEO_PROTOCOL="http"

# ---------- Logging ----------
LOG_LEVEL="INFO"

# ---------- Script-specific ----------
VGG_LOGIN_RETRIES="2"
```

Similarly for our main python app, our config file ensures defaults. But if we wanted to manually set all variables, we'd want a .env file which looks like the below.

```
# -------------------- App --------------------
PRODUCTION="FALSE"
LOG_LEVEL="INFO"

# -------------------- Kameleo --------------------
KAMELEO_PORT="5050"
KAMELEO_IP="localhost"
KAMELEO_PROTOCOL="http"
PW_BRIDGE_PATH="/absolute/path/to/pw_bridge"  # or remove

# -------------------- Script Config --------------------
VGG_LOGIN_URL="https://www.viagogo.com"
```

### Testing Setup
All our kameleo tests also require you to set ISPs in our `./tests/integration_tests/test_isps.txt` file. The script tests require sensitive account info for the vgg account to be set in the env variables to run. See the env variable section above for more.

### PYTHONPATH and Unittesting
Before running the server, or running any tests, you need to set the pythonpath. To do this please navigate to `./browser_microservice` and run `sh scripts/bash_scripts/set_pythonpath.sh`.

To run all unnittests, please from the same location run `sh scripts/bash_scripts/run_unittests.sh`.

### Server, Kameleo CLI and Integration Tests
Before we run integration tests, we need to run the server as we normally would. The means starting the Kameleo CLI and running the server.

Kameleo authentication requires starting the CLI with your Kameleo account credentials (email and password). This logs you into your account, validates your license, and starts the local API server (typically on http://localhost:5050).

#### Kameleo Auth
On Windows you do this with the below -
1. `cd C:\Users\<YOUR_USERNAME>\AppData\Local\Programs\Kameleo`
2. `Kameleo.CLI.exe email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

On MacOS you can do the below instead - 
1. `cd /Applications/Kameleo.app/Contents/Resources/CLI/`
2. `./Kameleo.CLI email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

#### Server and Integration Tests
To start the server please from `./browser_microservice` run `python3 src/app.py`.

Then to run full integration tests please from the same location run `sh scripts/bash_scripts/run_integration_tests.sh`. Note, when running the checkout scripts we don't do the full checkout unless PRODUCTION=TRUE.

### Running setup scripts
Within our `./browser_microservice/scripts/python_scripts` folder we have various scripts we can run to setup kameleo profiles. We need our server running in the background, and the Kameleo CLI running too. See the env variable section for details on env variables. 

#### Script Setup Files
If we want to create profiles, we need to populate the setup files at `./browser_microservice/scripts/python_scripts/tmp_script_files`.

The `tmp_script_files/create_profiles.json` file looks like the below.

```json
[
  { "customer_name": "customer_1", "profile_email": "user1@example.com" },
  { "customer_name": "customer_2", "profile_email": "user2@example.com" },
  { "customer_name": "customer_3", "profile_email": "user3@example.com" }
]
```

And the `tmp_script_files/profile_proxies.txt` file is just a text file of proxies.

This script will write to files within the `./files/active` folder.

#### Running Setup Scripts
To create profiles, please from `./browser_microservice` run `python3 scripts/python_scripts/create_profiles.py`.

There's also a utils script, which can do things like cleaning the workspace -

`python3 scripts/python_scripts/kameleo_utils.py clean_workspace`

Listing all profiles -

`python3 scripts/python_scripts/kameleo_utils.py get_all_profiles_in_workspace`

And checking a profile's status -

`python3 scripts/python_scripts/kameleo_utils.py get_profile_status --profile-id <id>`