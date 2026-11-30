# MonitorBot
## About
This was a bot I built which monitored for different events on VGG (Viagogo), and spun up headless browsers to checkout via accounts you loaded into the bot. At the time of building this back in late 2025 it worked and would bypass antibot protection. But of course this kind of thing is a cat and mouse game so things have likely changed since then.

The monitor part was built with pure Rust and just rotating proxies and HTTP fingerprints. The headless browser part required much higher levels of antibot evasion and serious fingerprinting considerations. To do this I used the Kameleo headless browser, which is a 3rd party company built solely allowing users to spin up headless browsers which have unique fingerpirnts. 

Kameleos APIs have changed drastically since building this, so it no longer works. But the code structure is still quite nice I think. 

Because this was really just automation software to buy tickets, this is completely legal. This kind of thing is only illegal if you're using fake aliases to purchase whatever you're botting. But monitoring a website and spinning up automated browsers to checkout using real information you load into the bot is fully legal. 

## Browser Microservice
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

Similarly for our main python app, our config file ensures defaults. But if we wanted to manually set all variables, we'd want a .env file which looks like the below. Here, LOG_LEVEL is the threshold - it decides which logs will be shown or not.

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
Before running the server, or running any tests, you need to set the pythonpath. To do this please navigate to `./browser_microservice` and run `source scripts/bash_scripts/set_pythonpath.sh`.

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

#### Server Dev and Integration Tests
To start the server in development please from `./browser_microservice` run `python3 src/app.py`.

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

### Server Production
To start the server in production please from `./browser_microservice` run `gunicorn -c gunicorn.conf.py "src.app:app"`.

## Rust Monitor
### Input Event Data
Some notes on events which we monitor. Below is the VggEvent Struct -

```rust
/// This represents an event to monitor.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct VggEvent {
    pub url: String,
    pub ticket_quantity: u32,
    /// The base ticket price (before tax and fees) at below which you hit on a ticket.
    pub hit_price_threshold: u32,
    /// Any section numbers to not hit on.
    pub sections_to_avoid: Vec<String>,
    /// Tax as a % of the base ticket price per ticket
    pub per_ticket_tax_percentage: u32,
    /// Fees as a % of the base ticket price per ticket
    pub per_ticket_fee_percentage: u32,
}
```

Notes - 
- We want to bake in the filtering into the url. Even though it'll be baked into the URL, we also supply the quanity of tickets to buy. 
- The base ticket price is the price per ticket. On vgg this is the main price displayed when browsing tickets. Vgg only calculate total price in the checkout flow, so the listing price is always the per ticket price. And it's this which we compare againts in the hit_price_threshold field. This doesn't take into account fees/tax.
- Sections to avoid are seat sections we won't hit on for that event.
- Per ticket tax % is the tax amount added onto the ticket price per ticket.
- Per ticket fee % is the amount added onto the ticket price in fees per ticket.

### Commission Calculation
So although the commission struct contains both, really it's the buyer currency which sets the currency for all of the other data. This I believe VGG auto sets from the proxy, and it allows them to serve the buyer listing in their native currency.

Also, when we calculate the price, and send info to the checkout endpoint, we do that by extracting the number from what's the original "price" field from vgg. This we store in our `ExtractedMonitorInfo` struct as `formatted_price_per_ticket`. It's initially shown as something like `£420` but we extract the integer from that.

When we calculate commission, we note the currency. (I believe) all integers shown in that commission calculation will be in that currency. We assume that the benchmark listings and listing bought hold the same currency. Currency is likely to be set via proxy. 

The struct for this is shown below. It makes understanding it easy.

```rust
/// Calculated Commission Struct.
/// This is the commission and profit details calculated when hitting on a ticket.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct CalculatedComission {
    /// Starting with information on the user and ticket
    pub script_uuid: String,
    pub vgg_account_uuid: String,
    pub kameleo_proifle_uuid: String,
    pub customer_name: String,
    pub profile_email: String,
    pub url: String,
    pub ticket_quantity: String,
    pub event_id: String,
    pub listing_id: String,
    pub section: String,
    /// Assume currency stays same for all listings. All below calcs are done with this currency in mind.
    /// This is taken from the buyer_currency_code of the first listing in the HTML response.
    /// This is what determines the actual values we see in the calculation cause it determines the listing price in the HTML.
    pub buyer_currency_code: String,
    /// This is taken from the listing_currency_code of the first listing in the HTML response.
    pub listing_currency_code: String,
    /// The price at which anything below we hit.
    pub hit_threshold_per_ticket: String,
    /// The tax as a % of raw price per ticket
    pub per_ticket_tax_percentage: String,
    /// The fees as a % of raw price per ticket
    pub per_ticket_fees_percentage: String,
    /// The informal formatted price for each ticket (incudes currency code)
    pub bought_formatted_price_per_ticket: String,
    /// The price of each ticket bought (price per ticket = main listing info on vgg website)
    /// When we say raw we meant raw price extracted from formatted price. Not the actual raw data.
    pub bought_raw_price_per_ticket: String,
    /// Total price paid (pp ticket * quantity bought)
    pub bought_raw_price_total: String,
    /// Combined total of fees and tax cost for all tickets bought
    pub bought_tickets_overall_fees_and_tax: String,
    /// Bought tickets overall cost - includes fees, tax, raw price and quantity bought
    pub bought_tickets_overall_cost: String,
    /// Info for next 3 listings
    pub listing_2_raw_price_per_ticket: String,
    pub listing_3_raw_price_per_ticket: String,
    pub listing_4_raw_price_per_ticket: String,
    /// Average ticket price of next 3 listings to compare to
    pub average_benchmark_per_ticket: String,
    /// Average total to compare to based on the average benchmark calculated
    pub benchmark_total: String,
    /// Combined total of fees and tax cost at benchmark price for amount of tickets bought
    pub benchmark_tickets_overall_fees_and_tax: String,
    /// Benchmark tickets overall cost - includes fees, tax, raw price and quantity bought
    pub benchmark_tickets_overall_cost: String,
    /// Overall profit  - difference between benchmark and bought
    pub overall_profit_after_fees: String,
}
```

### Proxy Notes
So we don't need as many proxies as events to monitor. We use a round robin algo in our `spawn_monitor_tasks.rs` file to randomnly allocate proxies to the amount of events we need to monitor. We allow monitor requests to fail up to a threshold, then rotate the proxy at that point. If there are no new proxies to rotate to we end that task/monitor.

If we need test ISPs for anything, the best place to look at is the`./browser_microservice/scripts/python_scripts/tmp_script_files/profile_proxies.txt` file. Or the `./browser_microservice/tests/integration_tests/test_isps.txt`. Of course the proxies in the `profile_proxies.txt` file will be used to create actual profiles, but that can be cleaned pretty easily.

### Proxy Spec
In `./files/active` we of course store our proxies. This is both the monitor proxies within `./isp_monitor_proxes_active` and `isp_proxile_proxies_active.txt`. The main thing is that these need to be in full URL form. It's acceptable to call the python MS with a shorthand version of a proxy e.g. `82.26.15.218:6535:B1WgTh4RlM:z4ZXdqMXJh` because the proxy parsing logic will parse that into a Kameleo `ProxyChoice` object. However, this doesn't work with the monitor proxies. wreq expects a full **http** url such as `http://B1WgTh4RlM:z4ZXdqMXJh@82.26.9.254:7892`. https doesn't work.

### Docker
You must have docker installed on your machine. And you must spin up the necessary containers via `docker compose up -d`.

### Dal Files
Our python setup scripts talked about in the python microservice section populate the `./files/active/browser_profiles.json` and the `./files/active/isp_profile_proxies_active.txt` files. But every other file needs to be manually managed. We need to set the vgg accounts, the isp monitor proxies and the vgg events to monitor. And we need to maintain index files for the proxies and accounts.

See `./monitor/dal/files/test_files` for how these should look.

### Env Variables
You'll need to have a .env file which looks something like the below to run this the rust server.

All paths (e.g., BROWSER_PROFILES_PATH) should be absolute or relative to the working directory, pointing to valid JSON files with the expected structure as shown in the test fixtures.

Proxy files should list at least 1-2 entries for rotation, format proxy strings as "http://user:pass@ip:port" for Wreq compatibility.

Logging levels are now set via `LOG_LEVEL` (for running the app). The script for running the server constructs `RUST_LOG` using this value. If unset, the init functions fall back to "info" for live and "trace" for tests. For manual test runs without the script, set `RUST_LOG=monitor=trace` (or your desired level) before `cargo test`. Test bash scripts are set to trace, although the fallback as said is also trace with the init_test_logging function.

```
# Redis connection URL
REDIS_URL=redis://localhost:6379

# Base URL for the Python microservice handling VGG checkouts 
# This should have a trailing slash
PYTHON_MS_BASE_URL=http://localhost:5004/

# Number of retries for VGG checkout attempts (integer, e.g. 2)
VGG_CHECKOUT_RETRIES=2

# Maximum age in minutes for a VGG account's last login to be considered recent (integer, e.g., 1440 for 24 hours)
VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES=1440

# Path to JSON file containing browser profiles (key: UUID, value: TrimmedKameleoBrowserProfile)
BROWSER_PROFILES_PATH=/path/to/browser_profiles.json

# Path to JSON file containing monitored VGG events (key: "events", value: array of VggEvent)
MONITORED_VGG_EVENTS_PATH=/path/to/monitored_vgg_events.json

# Path to JSON file containing VGG accounts (key: UUID, value: VggAccount)
VGG_ACCOUNTS_PATH=/path/to/vgg_accounts.json

# Path to JSON file containing index of VGG account UUIDs (key: "vgg_accounts_index", value: array of strings)
VGG_ACCOUNTS_INDEX_PATH=/path/to/vgg_accounts_index.json

# Path to JSON file containing active ISP monitor proxies (key: "monitor_proxy_<id>", value: proxy string like "http://user:pass@ip:port")
ISP_MONITOR_PROXIES_ACTIVE=/path/to/isp_monitor_proxies_active.json

# Path to JSON file containing index of monitor proxy IDs (key: "monitor_proxies_index", value: array of strings like "monitor_proxy_1")
ISP_MONITOR_PROXIES_INDEX=/path/to/isp_monitor_proxies_index.json

# Interval in milliseconds between monitor polls (integer, minimum 2 for rate limiting)
VGG_POLLING_INTERVAL_MILLISECONDS=3000

# Threshold for consecutive Wreq errors before rotating proxy/client (integer, e.g., 3-5)
VGG_WREQ_ERROR_THRESHOLD=5

# Logging level for run script (e.g., info, debug, trace)
LOG_LEVEL=info
```

Then for integration testing we need further env variables. For basic integration tests we want the below `.env` file.

```
INTEGRATION_TEST_PROXY_URL="<real proxy url>" 
INTEGRATION_TEST_EVENT_URL="real event url>" 
INTEGRATION_TEST_PYTHON_MS_BASE_URL="python MS base url"
```

And for long running integration tests we'll want the below.

```
INTEGRATION_TEST_PROXY_URL="<real proxy url>" 
INTEGRATION_TEST_EVENT_URL="real event url>"
INTEGRATION_TEST_EVENT_URL_2="real event url 2"
INTEGRATION_TEST_PROXY_URL_2="real proxy url 2"
INTEGRATION_TEST_POLL_INTERVAL_SECS=5 
INTEGRATION_TEST_DURATION_MINS=2 
```

### Testing
To run full unittests please run `sh ./bash_scripts/run_unittests.sh`. As a pre-requisite to this you just need to have the docker compose running.

To run core integration tests please run `sh ./bash_scripts/run_integration_tests.sh`. As a pre-requisite to this you again just need to have docker compose running, but you do also need to have the integration testing .env variables discussed in the above section. This bash script starts the test with the `integration-test` feature which integration tests are gated behind. This allows us to test redis transactions, and the HTTP I/O operations. It basically allows us to test our trait operations.

Then to run the long running integration tests please run `sh ./bash_scripts/run_long_running_integration_tests.sh`. We also need to have docker compose running, and the correct .env variables. This bash script starts the test with the `integration-test-long-running` feature which integration tests are gated behind. This tests long running benchmarking HTTP operations - for example continuously polling 2 urls with a proxy to look at rate limits.

### Running Formatter and Server
To run the rust formatter, please run `sh ./bash_sripts/rust_formatter.sh`.

To run the server please run `sh ./bash_scripts/run_monitor.sh`.
