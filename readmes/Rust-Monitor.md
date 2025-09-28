# Rust Monitor
## Input Event Data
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

## Commission Calculation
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

## Proxy Notes
So we don't need as many proxies as events to monitor. We use a round robin algo in our `spawn_monitor_tasks.rs` file to randomnly allocate proxies to the amount of events we need to monitor. We allow monitor requests to fail up to a threshold, then rotate the proxy at that point. If there are no new proxies to rotate to we end that task/monitor.

If we need test ISPs for anything, the best place to look at is the`./browser_microservice/scripts/python_scripts/tmp_script_files/profile_proxies.txt` file. Or the `./browser_microservice/tests/integration_tests/test_isps.txt`. Of course the proxies in the `profile_proxies.txt` file will be used to create actual profiles, but that can be cleaned pretty easily.

## Proxy Spec
In `./files/active` we of course store our proxies. This is both the monitor proxies within `./isp_monitor_proxes_active` and `isp_proxile_proxies_active.txt`. The main thing is that these need to be in full URL form. It's acceptable to call the python MS with a shorthand version of a proxy e.g. `82.26.15.218:6535:B1WgTh4RlM:z4ZXdqMXJh` because the proxy parsing logic will parse that into a Kameleo `ProxyChoice` object. However, this doesn't work with the monitor proxies. wreq expects a full **http** url such as `http://B1WgTh4RlM:z4ZXdqMXJh@82.26.9.254:7892`. https doesn't work.

## Docker
You must have docker installed on your machine. And you must spin up the necessary containers via `docker compose up -d`.

## Dal Files
Our python setup scripts talked about in the python microservice section populate the `./files/active/browser_profiles.json` and the `./files/active/isp_profile_proxies_active.txt` files. But every other file needs to be manually managed. We need to set the vgg accounts, the isp monitor proxies and the vgg events to monitor. And we need to maintain index files for the proxies and accounts.

See `./monitor/dal/files/test_files` for how these should look.

## Env Variables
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

## Testing
To run full unittests please run `sh ./bash_scripts/run_unittests.sh`. As a pre-requisite to this you just need to have the docker compose running.

To run core integration tests please run `sh ./bash_scripts/run_integration_tests.sh`. As a pre-requisite to this you again just need to have docker compose running, but you do also need to have the integration testing .env variables discussed in the above section. This bash script starts the test with the `integration-test` feature which integration tests are gated behind. This allows us to test redis transactions, and the HTTP I/O operations. It basically allows us to test our trait operations.

Then to run the long running integration tests please run `sh ./bash_scripts/run_long_running_integration_tests.sh`. We also need to have docker compose running, and the correct .env variables. This bash script starts the test with the `integration-test-long-running` feature which integration tests are gated behind. This tests long running benchmarking HTTP operations - for example continuously polling 2 urls with a proxy to look at rate limits.

## Running Formatter and Server
To run the rust formatter, please run `sh ./bash_sripts/rust_formatter.sh`.

To run the server please run `sh ./bash_scripts/run_monitor.sh`.
