# Browser Microservice
## Prerequisites
You must have kameleo installed on the machine which is to run the browser microservice. More details can be found here `https://kameleo.io/downloads`.

## Venv
To create a new venv please navigate to `./browser_microservice` and run `sh scripts/bash_scripts/new_venv.sh`.

Then to activate it please from the same location run `source venv/bin/activate`.

## Env Variables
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

Similarly for our main python app, our config file largely ensures defaults. But if we wanted to manually set all variables, we'd want a .env file which looks like the below. Here, LOG_LEVEL is the threshold - it decides which logs will be shown/written to file or not. The MLX_EMAIL and MLX_PASSWORD are the only two required env vars. These are necessary for MLX auth.

```
# -------------------- App --------------------
PRODUCTION="FALSE"
LOG_LEVEL="INFO"
BROWSER_MICROSERVICE_LOG_DIR="<path to log dir>"

# -------------------- Script Config --------------------
VGG_LOGIN_URL="https://www.viagogo.com"

# -------------------- Kameleo Auth --------------------
KAMELEO_PORT="5050"
KAMELEO_IP="localhost"
KAMELEO_PROTOCOL="http"

# Optional: path to the Playwright bridge when using Firefox (or remove)
# PW_BRIDGE_PATH="/absolute/path/to/pw_bridge"

# -------------------- Multilogin Auth --------------------
MLX_API_BASE="https://api.multilogin.com"
MLX_LAUNCHER_BASE="https://launcher.mlx.yt:45001"
MLX_EMAIL="your_email@example.com"
MLX_PASSWORD="your_secure_password"
```

## Hardcoded Configs
In the fingerprint hardcoded configs for both kameleo and MLX it's best to put the os type as the OS of the computer running the actual browser profiles.

## Proxies
### Supported Kameleo Proxy Input Formats

The parser accepts HTTP/HTTPS ISP-style proxies only(Oxylabs-style), plus a general colon form. All accepted inputs must include credentials. `https` inputs are normalized to `http` internally.

1) **Schemeless URL** (defaults to `http`)
- Pattern: `user-<USERNAME>:<PASSWORD>@<HOST>:<PORT>`
- Example: `user-alice:Secr3t!@isp.oxylabs.io:60000`

2) **HTTP URL with credentials**
- Pattern: `http://user-<USERNAME>:<PASSWORD>@<HOST>:<PORT>`
- Example: `http://user-alice:Secr3t!@isp.oxylabs.io:60000`

3) **HTTPS URL with credentials** *(normalized to `http`)*
- Pattern: `https://user-<USERNAME>:<PASSWORD>@<HOST>:<PORT>`
- Example: `https://user-alice:Secr3t!@isp.oxylabs.io:60000`

4) **General colon style**
- Pattern: `<HOST>:<PORT>:<USERNAME>:<PASSWORD>`
- Example: `isp.oxylabs.io:60000:user-alice:Secr3t!`
- Notes:
  - Passwords **must not** contain `:` in this form. If your password includes `:`, use a URL form instead.
  - IPv6 literals are **not** supported in colon style. Use URL forms with brackets, e.g. `http://user:pass@[2001:db8::1]:60000`.

5) **Dict input (optional)**
If you prefer to pass a mapping (e.g. from a JSON config), use this shape:

```json
{
  "value": "http" | "https",
  "extra": {
    "host": "<HOST>",
    "port": <PORT>,
    "id": "<USERNAME>",
    "secret": "<PASSWORD>"
  }
}
```

The recommendation is to use an oxylabs ISP proxy in schemaless URL form.

## Testing Setup
All our kameleo tests also require you to set ISPs in our `./tests/integration_tests/test_isps.txt` file. The script tests require sensitive account info for the vgg account to be set in the env variables to run. See the env variable section above for more.

# PYTHONPATH and Unittesting
Before running the server, or running any tests, you need to set the pythonpath. To do this please navigate to `./browser_microservice` and run `source scripts/bash_scripts/set_pythonpath.sh`.

To run all unnittests, please from the same location run `sh scripts/bash_scripts/run_unittests.sh`.

## Server, Kameleo CLI and Integration Tests
Before we run integration tests, we need to run the server as we normally would. The means starting the Kameleo CLI and running the server.

Kameleo authentication requires starting the CLI with your Kameleo account credentials (email and password). This logs you into your account, validates your license, and starts the local API server (typically on http://localhost:5050).

### Kameleo Auth
On Windows you do this with the below -
1. `cd C:\Users\<YOUR_USERNAME>\AppData\Local\Programs\Kameleo`
2. `Kameleo.CLI.exe email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

On MacOS you can do the below instead - 
1. `cd /Applications/Kameleo.app/Contents/Resources/CLI/`
2. `./Kameleo.CLI email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

### Server Dev and Integration Tests
To start the server in development please from `./browser_microservice` run `python3 src/app.py`.

Then to run full integration tests please from the same location run `sh scripts/bash_scripts/run_integration_tests.sh`. Note, when running the checkout scripts we don't do the full checkout unless PRODUCTION=TRUE.

### Server Production
To start the server in production please from `./browser_microservice` run `gunicorn -c gunicorn.conf.py "src.app:app"`