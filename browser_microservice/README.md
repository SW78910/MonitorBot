# Browser Microservice
This is our browser microservice which executes headless browser scripts.

## Commands
To set the PYTHONPATH, from the root of this repo please run `source ./scripts/set_pythonpath.sh`.

## Structural Notes
In our `./src/core/kameleo_core`, our `KameleoProfileService` wraps all the kameleo commands into `ClientStatusResponse` objects and then logs and returns them. Our `ScriptTaskManager` module does something similar. It calls the playwright runner, and logs and returns a `ScriptStatusResponse` object. However, one thing to note is that our `PlaywrightScriptRunner` module doesn't log or create these status objects. It just raises errors for the task manager to turn into an object and log.

Then in the endpoint, we log specifc endpoint errors such as a validation error, but generally leave the hardcode logging to core. 

The Kameleo SDK will raise automatically if the underlying api call returns a non 2xx code. When we have helper classes e.g. `PlaywrightScriptRunner` any helper methods we leave errors unhandled, and wrap caller code in a try/except to minimise need for error handling.

We always run our browser instances in headful mode, as it's maintained better.

## Calling this server
One thing is that all our schemas take in str(ints). We like to have all script input info as a string.

The other thing is that when calling with a listing, we expect to call with URL params so we can navigate to a page where a given listing ID is present.

## Kameleo Auth
Kameleo auth is handled at the application level when you download Kameleo. You can download the GUI and login there, or download the CLI. 

Authentication requires starting the CLI with your Kameleo account credentials (email and password). This logs you into your account, validates your license, and starts the local API server (typically on http://localhost:5050).

On Windows you do this with the below -
1. `cd C:\Users\<YOUR_USERNAME>\AppData\Local\Programs\Kameleo`
2. `Kameleo.CLI.exe email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

On MacOS you can do the below instead - 
1. `cd /Applications/Kameleo.app/Contents/Resources/CLI/`
2. `./Kameleo.CLI email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

## Production and Testing
### General
So everything is unittested outside of the core Kameleo modules which use the Kameleo SDK. So the `KameleoProfileService` and `PlaywrightScriptRunner`, and our Playwright scripts we don't unittest. We just run integration tests on these. This could be changed in the future.

When testing our scripts, as a prerequisite they require a setup kameleo profile, and of course a pre-existing account. Checkout requires the profile previously be logged into. Also, if PRODUCTION=FALSE we don't do the final checkout in the case of the checkout script.

All our kameleo tests also require you to set ISPs in our `./tests/integration_tests/test_isps.txt` file. The script tests require sensitive account info for the vgg account to be set in the env variables to run.

### Integration Testing
- Tests assume a server is already running at `http://127.0.0.1:5004` (don’t POST to `0.0.0.0`).
- Use a shared `requests.Session` with **separate timeouts** and a long read window, e.g. `timeout=(5, 600)` (5s connect, 10m read).
- Add a tiny retry and send `Connection: close` to avoid stale keep-alive reuse.
- _Future option:_ we can switch tests to a tiny in-process WSGI (Werkzeug `make_server`) if we want the server lifecycle managed entirely by the test harness.

### Production Notes
- Serve Flask with a real WSGI server (e.g. Gunicorn); don’t use `app.run()` in prod.
- Set the Gunicorn worker timeout above your worst-case runtime, e.g.  
  `gunicorn app:app --workers 2 --threads 8 --timeout 600 --bind 0.0.0.0:5004`
- If you sit behind a proxy/load balancer, raise its upstream/idle read timeout **or** stream periodic bytes (heartbeat) to keep the connection alive.
- Preferably: offload long work to a queue and return **202 Accepted** with a `task_id`, then poll a status endpoint.

## Script Running
To run the scripts in `scripts/python_scripts`, please have the correct env vars and file setup. You also of course need to have the venv activated just like if you were running tests.

The `scripts/python_scripts/files/create_profiles.json` file should look like the below - 
```json
[
  { "customer_name": "customer_1", "profile_email": "user1@example.com" },
  { "customer_name": "customer_2", "profile_email": "user2@example.com" },
  { "customer_name": "customer_3", "profile_email": "user3@example.com" }
]
```

Then in terms of env vars - 
```
# --- Required if not using defaults ---
BROWSER_MS_BASE_URL=http://localhost:8000
CREATE_BATCH_PATH=/v1/profiles/batch/create/post

# --- Paths (override only if you want different locations) ---
# Input JSON of profiles (list)
CREATE_PROFILES_JSON=./browser_microservice/python_scripts/files/create_profiles.json
# Source proxies (one per line)
PROFILE_PROXIES_TXT=./browser_microservice/python_scripts/files/profile_proxies.txt
# Output directory for active files
ACTIVE_DIR=./files/active
# Output JSON mapping of created profiles
BROWSER_PROFILES_JSON=./files/active/browser_profiles.json
# Append used proxies here after success
ISP_PROFILE_PROXIES_ACTIVE=./files/active/isp_profile_proxies_active.txt
# Default export dir for Kameleo exports (used in request body)
KAMELEO_EXPORT_DIR=./tmp/kameleo_exports

# --- Network / logging (optional) ---
HTTP_TIMEOUT_SECONDS=60
LOG_LEVEL=INFO
```

## Limitations
A list of things to improve - 
- We could unpack Kameleo errors into body, status before logging them. Currently we just log the `e`.
- In our finally block of our playwright runner, we currently just print. We could log here, if we raise it overwrites the previous error.

## Future to add
A list of things to add -
- Overriding accounts - further than just changing a proxy.
- Import/export.
- Get list of profiles.
- Check status endpoint/SDK wrapper - and poll this.
- Upgrade profile endpoint (browser version).
- Kernels, folders, cleaning a workspace (more Kameleo features).
- A script to generate sample Kameleo logs.
- We could add logging in into the checkout script. 
- We need to direct the logs better with Systemd.
- Add captcha logic to browser scripts

