use crate::io_traits::trait_definitions::{
    CacheVggAccount, DeleteVggAccount, GetRedisConnection, 
    GetVggAccount, SendMonitorRequest, SendVggCheckoutPost
};
use crate::io_traits::redis::utils::RedisEntityType;
use crate::cpu_traits::trait_definitions::ExtractMonitorInfoVgg;
use crate::monitor_stock::vgg::core_logic::utils::WreqClientProfile;
use kernel::endpoints::{ListingInfo, VggCheckoutBody};
use kernel::{
    accounts::VggAccount,
    browser_profiles::TrimmedKameleoBrowserProfile,
    events::VggEvent,
    extracted_info::{CalculatedComission, ExtractedMonitorInfo},
    utils::errors::{NanoServiceError, NanoServiceErrorStatus},
    utils::config::GetConfigVariable,
};
use dal::snapshot::{
    get_vgg_account,
    get_kameleo_profile,
    get_vgg_accounts_index,
};
use uuid::Uuid;
use rand::seq::SliceRandom;
use rand::{Rng, rng};
use chrono::{Utc};


/// Extracts digits from a formatted price (e.g., "£1,234.56" -> 1234).
/// Returns major units as `u64`. `None` if no digits or on overflow.
#[inline]
pub fn major_units_from_formatted_u64(s: &str) -> Option<u64> {
    let mut acc: u64 = 0;
    let mut seen = false;
    for b in s.bytes() {
        if (b'0'..=b'9').contains(&b) {
            seen = true;
            let d = (b - b'0') as u64;
            acc = acc.checked_mul(10)?.checked_add(d)?;
        }
    }
    if seen { Some(acc) } else { None }
}

/// Extracts digits from a formatted price (e.g., "€2.099,00" -> 2099).
/// Returns major units as `u32`. `None` if no digits or on overflow.
#[inline]
pub fn major_units_from_formatted_u32(s: &str) -> Option<u32> {
    let mut acc: u32 = 0;
    let mut seen = false;
    for b in s.bytes() {
        if (b'0'..=b'9').contains(&b) {
            seen = true;
            let d = (b - b'0') as u32;
            acc = acc.checked_mul(10)?.checked_add(d)?;
        }
    }
    if seen { Some(acc) } else { None }
}

/// Assert the validity of the result from the monitor ping.
pub fn assert_monitor_res_validity(vgg_event: &VggEvent, parsed_html_vec: &Vec<ExtractedMonitorInfo>) -> Result<bool, NanoServiceError> {
    if let Some(first_info_struct) = parsed_html_vec.get(0) {   
        let info_struct_price = major_units_from_formatted_u32(&first_info_struct.formatted_price_per_ticket)
            .ok_or_else(|| {
                NanoServiceError::new(
                    "Could not parse formatted_price_per_ticket into major units",
                    NanoServiceErrorStatus::BadRequest,
                )
        })?;
        let available_tickets: u32 = first_info_struct.available_tickets.trim().parse().map_err( |e| NanoServiceError::new(
            format!("Failure parsing first info struct ticket quantity to u32 - {}", e),
            NanoServiceErrorStatus::BadRequest,
        ))?;

        let ticket_quantity_validity = vgg_event.ticket_quantity == available_tickets;
        let vgg_price_validity = vgg_event.hit_price_threshold >= info_struct_price;
        let section_reverse_validation = vgg_event.sections_to_avoid.contains(&first_info_struct.section);

        if ticket_quantity_validity && vgg_price_validity && !section_reverse_validation {
            // We only log if valid to avoid overpopulating stdout.
            tracing::info!(
                valid_vgg_parsed_event = ?first_info_struct,
                "Monitor ping successful and valid"
            );
            return Ok(true);

        } else {
            // 1/10 of the time in debug mode we log.
            let mut rng = rand::rng();
            let random_num = rng.random_range(0..10);
            if random_num == 0 {
                tracing::debug!(
                    invalid_vgg_parsed_event = ?first_info_struct,
                    "Monitor ping successful but invalid"
                );
            }

            return Ok(false);
        };

    } else {
        return Err(
            NanoServiceError::new(
                format!("No parsed info structs found in vec after parsing monitor HTML response."),
                NanoServiceErrorStatus::BadRequest,
            )
        )
    }
}


/// Returns the target vgg account to use for script running.
/// We randomise the order of the vgg account uuids returned from snapshot so this method 
/// prioritises different accounts randomnly.
pub async fn cache_logic<X, Y>() -> Result<VggAccount, NanoServiceError> 
where 
    X: GetRedisConnection + CacheVggAccount + GetVggAccount + DeleteVggAccount,
    Y: GetConfigVariable,
{   
    // Fetch vgg accounts index and redis conn
    // Clone to leave original untocuhed
    let mut vgg_accounts_index = get_vgg_accounts_index::<Y>()?.clone();
    vgg_accounts_index.shuffle(&mut rng());
    let redis_url = Y::get_config_variable("REDIS_URL".to_string())?; 
    let mut redis_connection = X::get_redis_connection(&redis_url).await?;

    // Fetch vgg account if present
    for vgg_account_uuid in vgg_accounts_index {
        let vgg_account = X::get_vgg_account(
            &mut redis_connection, 
            &vgg_account_uuid, 
            RedisEntityType::VggAccount
        ).await?;

        // Account found - skip loop iteration
        if let Some(_) = vgg_account {
            continue 
        
        // If not let's use that to run the script assuming it's been logged in at an appropriate time
        } else {
            let full_vgg_account = get_vgg_account::<Y>(&vgg_account_uuid)?;
            let vgg_last_logged_in_period_cutoff = Y::get_config_variable("VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES".to_string())?; 
            let cutoff_minutes: i64 = vgg_last_logged_in_period_cutoff.trim().parse().map_err(|e| 
                NanoServiceError::new(format!("VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES must be an integer (minutes) - {e}"),
                NanoServiceErrorStatus::BadRequest)
            )?;

            // Use UTC since the field is NaiveDateTime (timezone-less).
            let now = Utc::now().naive_utc();
            let last = full_vgg_account.last_logged_in_vgg;

            // Age in minutes (clamped to 0 to avoid negatives from clock skew).
            let age_mins = (now - last).num_minutes().max(0);

            // True if logged in within the cutoff window
            let within_window = age_mins <= cutoff_minutes;
            if !within_window {
                // If not logged in recently enough time skip to next profile in loop
                continue
            };

            X::cache_vgg_account(
                &mut redis_connection, 
                &vgg_account_uuid, 
                RedisEntityType::VggAccount,
                &full_vgg_account,
            ).await?;

            // Only now once the correct account is chosen do we log it
            tracing::debug!(
                chosen_vgg_account = ?full_vgg_account,
                "Chosen vgg account for checkout and inserted it into the cache sucessfully"
            );
            return Ok(full_vgg_account.clone())
        }
    }

    return Err(
        NanoServiceError::new(
            format!("Ran through all vgg account indexes and couldn't find any available to run checkout script."), 
            NanoServiceErrorStatus::BadRequest,
        )
    )
}


/// Builds the vgg checkout endpoint body.
pub fn build_endpoint_body<Y: GetConfigVariable>(
    vgg_event: &VggEvent,
    parsed_html_vec: &[ExtractedMonitorInfo],
    vgg_account: &VggAccount,
    kameleo_profile: &TrimmedKameleoBrowserProfile,
) -> Result<VggCheckoutBody, NanoServiceError> {
    // Read retry count from config
    let retries = Y::get_config_variable("VGG_CHECKOUT_RETRIES".to_string())?;
    let retry_int: i32 = retries.trim().parse().map_err(|e| {
        NanoServiceError::new(
            format!("Failure parsing retry env variable to i32 in monitor task - {e}"),
            NanoServiceErrorStatus::BadRequest,
        )
    })?;

    // Pull the first listing (the one we intend to buy)
    let first_listing = parsed_html_vec.get(0).ok_or_else(|| {
        NanoServiceError::new(
            "No parsed info structs found in vec after parsing monitor HTML response.",
            NanoServiceErrorStatus::BadRequest,
        )
    })?;

    // Parse major units from formatted price (strip currency, commas, decimals, etc.)
    let per_ticket_major_units = major_units_from_formatted_u64(&first_listing.formatted_price_per_ticket)
        .ok_or_else(|| {
            NanoServiceError::new(
                "Could not parse formatted_price_per_ticket into major units",
                NanoServiceErrorStatus::BadRequest,
            )
        })?;

    // Create listing info struct with parsed units (as string) for min_price
    let listing_info = ListingInfo {
        url: vgg_event.url.clone(),
        listing_id: first_listing.listing_id.clone(),
        event_id: first_listing.event_id.clone(),
        // IMPORTANT - send integer major units, not the formatted string with currency
        min_price: per_ticket_major_units.to_string(),
        ticket_quantity: vgg_event.ticket_quantity.to_string(),
    };

    // Build and return endpoint body
    let vgg_checkout_body = VggCheckoutBody {
        script_uuid: Uuid::new_v4().to_string(),
        profile_uuid: kameleo_profile.kameleo_profile_uuid.clone(),
        profile_name: kameleo_profile.kameleo_profile_name.clone(),
        email: vgg_account.email.clone(),
        password: vgg_account.password.clone(),
        retries: retry_int,
        last_four_digits: vgg_account.last_four_digits_cc.to_string(),
        cvv: vgg_account.cvv.to_string(),
        listing_info,
    };

    tracing::debug!(
        created_vgg_checkout_body = ?vgg_checkout_body,
        "Created VGG checkout body successfully"
    );

    Ok(vgg_checkout_body)
}



/// Calculate the commission for the monitor ping.
/// Compensates for possible vec not being full.
/// Calculate the commission for the monitor ping.
/// Compensates for possible vec not being full.
pub fn calculate_commission(
    vgg_event: &VggEvent,
    parsed: &[ExtractedMonitorInfo],
    script_uuid: &str,
    vgg_account_uuid: &str,
    kameleo_proifle_uuid: &str,
    customer_name: &str,
    profile_email: &str,
) -> Result<CalculatedComission, NanoServiceError> {
    // --- Preconditions ---
    let first_listing = parsed.first().ok_or_else(|| {
        NanoServiceError::new("No listings to calculate commission", NanoServiceErrorStatus::BadRequest)
    })?;

    let quantity_of_tickets: u32 = vgg_event.ticket_quantity;

    // --- Helpers ---
    let parse_major_units = |s: &str| -> Result<u64, NanoServiceError> {
        major_units_from_formatted_u64(s).ok_or_else(|| {
            NanoServiceError::new("could not parse formatted price", NanoServiceErrorStatus::BadRequest)
        })
    };

    // Use 0 for optional fields when just populating output (do not fail output population).
    let extract_major_units_or_zero = |s: &str| -> String {
        major_units_from_formatted_u64(s).unwrap_or(0).to_string()
    };

    // Combine tax and fee percentages with overflow checks.
    let combined_percentage: u32 = vgg_event
        .per_ticket_tax_percentage
        .checked_add(vgg_event.per_ticket_fee_percentage)
        .ok_or_else(|| {
            NanoServiceError::new(
                "overflow while adding tax and fee percentages",
                NanoServiceErrorStatus::BadRequest,
            )
        })?;

    // Compute total fees+tax for a given per-ticket base (major units, i.e., whole currency units) and quantity.
    // total = floor((per_ticket_base * combined_pct) / 100) * qty, done in wide ints then checked downcast.
    let compute_total_fees_and_tax_major_units =
        |per_ticket_base_major: u64, qty: u32, pct: u32| -> Result<u64, NanoServiceError> {
            let per_ticket_component = (per_ticket_base_major as u128)
                .checked_mul(pct as u128)
                .ok_or_else(|| {
                    NanoServiceError::new(
                        "overflow while calculating per-ticket fee/tax component",
                        NanoServiceErrorStatus::BadRequest,
                    )
                })? / 100u128;

            let total = per_ticket_component
                .checked_mul(qty as u128)
                .ok_or_else(|| {
                    NanoServiceError::new(
                        "overflow while calculating total fees/tax",
                        NanoServiceErrorStatus::BadRequest,
                    )
                })?;

            if total > u64::MAX as u128 {
                return Err(NanoServiceError::new(
                    "fees/tax exceeds u64 range",
                    NanoServiceErrorStatus::BadRequest,
                ));
            }
            Ok(total as u64)
        };

    // --- Bought values (based on the first listing) ---
    let bought_per_ticket_major_units =
        parse_major_units(&first_listing.formatted_price_per_ticket)?;

    // Total raw price paid for tickets (ignores decimals by design).
    let bought_raw_price_total_major_units =
        bought_per_ticket_major_units.saturating_mul(quantity_of_tickets as u64);

    // Fees + tax for bought tickets.
    let bought_total_fees_and_tax_major_units =
        compute_total_fees_and_tax_major_units(bought_per_ticket_major_units, quantity_of_tickets, combined_percentage)?;

    // Overall bought cost = raw total + fees+tax.
    let bought_overall_cost_major_units = bought_raw_price_total_major_units
        .saturating_add(bought_total_fees_and_tax_major_units);

    // --- Benchmark values (average of up to first 4 listings, using formatted digits) ---
    let (sum_of_per_ticket_prices, count_of_prices): (u64, u32) = parsed
        .iter()
        .take(4)
        .enumerate()
        .try_fold((0u64, 0u32), |(sum, count), (idx, item)| {
            let value = major_units_from_formatted_u64(&item.formatted_price_per_ticket)
                .ok_or_else(|| NanoServiceError::new(
                    format!("could not parse formatted price at index {idx}"),
                    NanoServiceErrorStatus::BadRequest,
                ))?;
            let new_sum = sum.checked_add(value).ok_or_else(|| {
                NanoServiceError::new(
                    "overflow while summing per-ticket prices",
                    NanoServiceErrorStatus::BadRequest,
                )
            })?;
            Ok::<(u64, u32), NanoServiceError>((new_sum, count + 1))
        })?;

    let average_per_ticket_price_major_units: u64 =
        if count_of_prices > 0 { sum_of_per_ticket_prices / (count_of_prices as u64) } else { 0 };

    let benchmark_raw_total_major_units =
        average_per_ticket_price_major_units.saturating_mul(quantity_of_tickets as u64);

    let benchmark_total_fees_and_tax_major_units =
        compute_total_fees_and_tax_major_units(average_per_ticket_price_major_units, quantity_of_tickets, combined_percentage)?;

    let benchmark_overall_cost_major_units = benchmark_raw_total_major_units
        .saturating_add(benchmark_total_fees_and_tax_major_units);

    // Profit (benchmark - bought), can be negative.
    let overall_profit_after_fees_signed =
        (benchmark_overall_cost_major_units as i128) - (bought_overall_cost_major_units as i128);

    // --- Nearby listings for output (do not fail if missing) ---
    let listing_2 = parsed.get(1).map(|x| x.formatted_price_per_ticket.as_str()).unwrap_or("0");
    let listing_3 = parsed.get(2).map(|x| x.formatted_price_per_ticket.as_str()).unwrap_or("0");
    let listing_4 = parsed.get(3).map(|x| x.formatted_price_per_ticket.as_str()).unwrap_or("0");

    // --- Build result ---
    let calculated_commission = CalculatedComission {
        // User / ticket context
        script_uuid: script_uuid.to_string(),
        vgg_account_uuid: vgg_account_uuid.to_string(),
        kameleo_proifle_uuid: kameleo_proifle_uuid.to_string(),
        customer_name: customer_name.to_string(),
        profile_email: profile_email.to_string(),
        url: vgg_event.url.clone(),
        ticket_quantity: quantity_of_tickets.to_string(),
        event_id: first_listing.event_id.clone(),
        listing_id: first_listing.listing_id.clone(),
        section: first_listing.section.clone(),

        // Currency & thresholds
        buyer_currency_code: first_listing.buyer_currency_code.clone(),
        listing_currency_code: first_listing.listing_currency_code.clone(),
        hit_threshold_per_ticket: vgg_event.hit_price_threshold.to_string(),
        per_ticket_tax_percentage: vgg_event.per_ticket_tax_percentage.to_string(),
        per_ticket_fees_percentage: vgg_event.per_ticket_fee_percentage.to_string(),

        // Bought (first listing)
        bought_formatted_price_per_ticket: first_listing.formatted_price_per_ticket.clone(),
        bought_raw_price_per_ticket: bought_per_ticket_major_units.to_string(),
        bought_raw_price_total: bought_raw_price_total_major_units.to_string(),
        bought_tickets_overall_fees_and_tax: bought_total_fees_and_tax_major_units.to_string(),
        bought_tickets_overall_cost: bought_overall_cost_major_units.to_string(),

        // Nearby listings info (digits extracted; "0" if unavailable)
        listing_2_raw_price_per_ticket: extract_major_units_or_zero(listing_2),
        listing_3_raw_price_per_ticket: extract_major_units_or_zero(listing_3),
        listing_4_raw_price_per_ticket: extract_major_units_or_zero(listing_4),

        // Benchmarks (avg of up to first 4 listings)
        average_benchmark_per_ticket: average_per_ticket_price_major_units.to_string(),
        benchmark_total: benchmark_raw_total_major_units.to_string(),
        benchmark_tickets_overall_fees_and_tax: benchmark_total_fees_and_tax_major_units.to_string(),
        benchmark_tickets_overall_cost: benchmark_overall_cost_major_units.to_string(),

        // Profit after fees/taxes
        overall_profit_after_fees: overall_profit_after_fees_signed.to_string(),
    };

    tracing::info!(
        calculated_commission = ?calculated_commission,
        "Successfully calculated commission post checkout"
    );

    Ok(calculated_commission)
}



/// This contains our main monitor task logic. 
pub async fn monitor_task_logic<X, Y, Z>(
    vgg_event: &VggEvent,
    wreq_client_profile: &WreqClientProfile,
) -> Result<bool, NanoServiceError> 
where 
    X: SendMonitorRequest + GetRedisConnection + CacheVggAccount + GetVggAccount + DeleteVggAccount + SendVggCheckoutPost,
    Y: GetConfigVariable,
    Z: ExtractMonitorInfoVgg,
{
    let monitor_request_res = X::send_monitor_request(&vgg_event.url, wreq_client_profile.client.clone(), wreq_client_profile.profile.clone()).await?;
    let parsed_html_vec = Z::extract_monitor_info_vgg(&monitor_request_res)?;

    // Return early if ping not valid
    let validity = assert_monitor_res_validity(&vgg_event, &parsed_html_vec)?;
    if validity == false {
        return Ok(false);
    };

    // Build endpoint body
    let vgg_account = cache_logic::<X, Y>().await?;
    let kameleo_profile = get_kameleo_profile::<Y>(&vgg_account.kameleo_profile_uuid)?;
    let endpoint_body = build_endpoint_body::<Y>(&vgg_event, &parsed_html_vec, &vgg_account, &kameleo_profile)?;

    // Call the python MS and log
    // We'll leave account in cache and leave cache to wipe itself - this gives accounts a 20m rest too
    let base_url = Y::get_config_variable("PYTHON_MS_BASE_URL".to_string())?; 
    let result = X::send_vgg_checkout_post(&base_url, &endpoint_body).await?;
    tracing::debug!(response_body = %result, "Request to vgg checkout python MS endpoint successful");

    // Calculate commission - no need to use struct in rest of task.
    calculate_commission(
        &vgg_event, 
        &parsed_html_vec, 
        &endpoint_body.script_uuid,
        &vgg_account.vgg_account_uuid, 
        &kameleo_profile.kameleo_profile_uuid, 
        &kameleo_profile.customer_name, 
        &kameleo_profile.profile_email
    )?;

    return Ok(true)
}


#[cfg(all(test, not(any(feature = "integration-test", feature = "integration-test-long-running"))))]
mod tests {
    use super::*;
    use chrono::{NaiveDate, NaiveDateTime};
    use cpu_tx::cpu_transaction;
    use io_tx::io_transaction;
    use kernel::define_static_config;
    use redis::{aio::ConnectionManager as RedisConnManager, Client as RedisClient};
    use std::path::PathBuf;
    use wreq::Client;
    use wreq_util::Emulation;
    use crate::logging::init_test_logging;

    // ---------- path helpers (aligned with snapshot tests) ----------
    fn crate_path() -> PathBuf { PathBuf::from(env!("CARGO_MANIFEST_DIR")) }
    fn test_file(rel: &str) -> String { crate_path().join(rel).to_string_lossy().to_string() }

    fn browser_profiles_path() -> String { test_file("../dal/files/test_files/test_browser_profiles.json") }
    fn monitored_events_path() -> String { test_file("../dal/files/test_files/test_monitored_vgg_events.json") }
    fn vgg_accounts_path() -> String { test_file("../dal/files/test_files/test_vgg_accounts.json") }
    fn vgg_accounts_index_path() -> String { test_file("../dal/files/test_files/test_vgg_accounts_index.json") }
    fn isp_monitor_proxies_active_path() -> String { test_file("../dal/files/test_files/test_isp_monitor_proxies_active.json") }
    fn monitor_proxies_index_path() -> String { test_file("../dal/files/test_files/test_isp_monitor_proxies_index.json") }

    // ---------- configs (include snapshot file paths + monitor vars) ----------
    define_static_config!(
        MonitorGoodCfg,
        // snapshot file paths
        "BROWSER_PROFILES_PATH" => browser_profiles_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path(),
        // monitor/redis/runtime
        "REDIS_URL" => "redis://127.0.0.1:6379",
        "PYTHON_MS_BASE_URL" => "http://localhost:9999",
        "VGG_CHECKOUT_RETRIES" => "3",
        // very lenient to ensure fixture accounts count as "recent"
        "VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES" => "100000000"
    );

    define_static_config!(
        MonitorBadRetriesCfg,
        // snapshot file paths
        "BROWSER_PROFILES_PATH" => browser_profiles_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path(),
        // monitor/redis/runtime
        "REDIS_URL" => "redis://127.0.0.1:6379",
        "PYTHON_MS_BASE_URL" => "http://localhost:9999",
        "VGG_CHECKOUT_RETRIES" => "abc",
        "VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES" => "100000000"
    );

    // strict cutoff: ensures no account is within window -> cache_logic error path
    define_static_config!(
        MonitorStrictCutoffCfg,
        // snapshot file paths
        "BROWSER_PROFILES_PATH" => browser_profiles_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path(),
        // monitor/redis/runtime
        "REDIS_URL" => "redis://127.0.0.1:6379",
        "PYTHON_MS_BASE_URL" => "http://localhost:9999",
        "VGG_CHECKOUT_RETRIES" => "3",
        "VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES" => "0"
    );

    // bad cutoff: parse error path in cache_logic
    define_static_config!(
        MonitorBadCutoffCfg,
        // snapshot file paths
        "BROWSER_PROFILES_PATH" => browser_profiles_path(),
        "MONITORED_VGG_EVENTS_PATH" => monitored_events_path(),
        "VGG_ACCOUNTS_PATH" => vgg_accounts_path(),
        "VGG_ACCOUNTS_INDEX_PATH" => vgg_accounts_index_path(),
        "ISP_MONITOR_PROXIES_ACTIVE" => isp_monitor_proxies_active_path(),
        "ISP_MONITOR_PROXIES_INDEX" => monitor_proxies_index_path(),
        // monitor/redis/runtime
        "REDIS_URL" => "redis://127.0.0.1:6379",
        "PYTHON_MS_BASE_URL" => "http://localhost:9999",
        "VGG_CHECKOUT_RETRIES" => "3",
        "VGG_LAST_LOGGED_IN_PERIOD_CUTOFF_MINUTES" => "not-an-int"
    );

    // ---------- small helpers ----------
    fn dt(y: i32, m: u32, d: u32, h: u32, min: u32, s: u32) -> NaiveDateTime {
        NaiveDate::from_ymd_opt(y, m, d).unwrap().and_hms_opt(h, min, s).unwrap()
    }

    fn sample_event_ok() -> VggEvent {
        VggEvent {
            url: "https://vgg.example.com/events/12345".into(),
            ticket_quantity: 2,
            hit_price_threshold: 150,
            sections_to_avoid: vec!["101".into(), "102".into(), "305".into()],
            per_ticket_tax_percentage: 40,
            per_ticket_fee_percentage: 8,
        }
    }

    fn listing(
        listing_id: &str,
        event_id: &str,
        section: &str,
        available_tickets: &str,
        raw_price: &str,
        price_per_ticket: &str,
    ) -> ExtractedMonitorInfo {
        ExtractedMonitorInfo {
            listing_id: listing_id.into(),
            event_id: event_id.into(),
            section: section.into(),
            section_id: "secid".into(),
            available_tickets: available_tickets.into(),
            raw_price: raw_price.into(),
            formatted_price_per_ticket: price_per_ticket.into(),
            listing_currency_code: "GBP".into(),
            buyer_currency_code: "GBP".into(),
            face_value: "0".into(),
            face_value_currency_code: "GBP".into(),
            created_date_time: "2025-01-01T00:00:00Z".into(),
            formatted_active_since: "just now".into(),
        }
    }

    // =========================================================
    // IO HANDLE impls — MUST match the trait signatures exactly
    // =========================================================

    pub struct TestIo;

    #[io_transaction(TestIo, SendMonitorRequest)]
    async fn send_monitor_request(_url: &str, _client: Client, _profile: Emulation) -> Result<String, NanoServiceError> {
        Ok("<html>irrelevant</html>".to_string())
    }

    #[io_transaction(TestIo, GetRedisConnection)]
    async fn get_redis_connection(redis_url: &str) -> Result<RedisConnManager, NanoServiceError> {
        let client = RedisClient::open(redis_url)
            .map_err(|e| NanoServiceError::new(format!("open redis client: {e}"), NanoServiceErrorStatus::BadRequest))?;
        let mgr = client
            .get_connection_manager()
            .await
            .map_err(|e| NanoServiceError::new(format!("connect redis: {e}"), NanoServiceErrorStatus::BadRequest))?;
        Ok(mgr)
    }

    #[io_transaction(TestIo, GetVggAccount)]
    async fn get_vgg_account(_conn: &mut RedisConnManager, _uuid: &str, _ty: RedisEntityType)
        -> Result<Option<VggAccount>, NanoServiceError>
    {
        Ok(None) // behave as "not cached", so we hit snapshot
    }

    #[io_transaction(TestIo, CacheVggAccount)]
    async fn cache_vgg_account(_conn: &mut RedisConnManager, _uuid: &str, _ty: RedisEntityType, _account: &VggAccount)
        -> Result<(), NanoServiceError>
    {
        Ok(()) // no-op
    }

    #[io_transaction(TestIo, DeleteVggAccount)]
    async fn delete_vgg_account(_conn: &mut RedisConnManager, _uuid: &str, _ty: RedisEntityType)
        -> Result<(), NanoServiceError>
    {
        Ok(()) // no-op
    }

    #[io_transaction(TestIo, SendVggCheckoutPost)]
    async fn send_vgg_checkout_post(_base_url: &str, body: &VggCheckoutBody) -> Result<String, NanoServiceError> {
        Ok(r#"{"ok":true}"#.to_string())
    }

    // failing variant to test error propagation
    pub struct FailingIo;

    #[io_transaction(FailingIo, SendMonitorRequest)]
    async fn send_monitor_request(_url: &str, _client: Client, _profile: Emulation) -> Result<String, NanoServiceError> {
        Ok("<html>irrelevant</html>".into())
    }

    #[io_transaction(FailingIo, GetRedisConnection)]
    async fn get_redis_connection(redis_url: &str) -> Result<RedisConnManager, NanoServiceError> {
        let client = RedisClient::open(redis_url)
            .map_err(|e| NanoServiceError::new(format!("open redis client: {e}"), NanoServiceErrorStatus::BadRequest))?;
        let mgr = client
            .get_connection_manager()
            .await
            .map_err(|e| NanoServiceError::new(format!("connect redis: {e}"), NanoServiceErrorStatus::BadRequest))?;
        Ok(mgr)
    }

    #[io_transaction(FailingIo, GetVggAccount)]
    async fn get_vgg_account(_conn: &mut RedisConnManager, _uuid: &str, _ty: RedisEntityType)
        -> Result<Option<VggAccount>, NanoServiceError>
    { Ok(None) }

    #[io_transaction(FailingIo, CacheVggAccount)]
    async fn cache_vgg_account(_conn: &mut RedisConnManager, _uuid: &str, _ty: RedisEntityType, _account: &VggAccount)
        -> Result<(), NanoServiceError>
    { Ok(()) }

    #[io_transaction(FailingIo, DeleteVggAccount)]
    async fn delete_vgg_account(_conn: &mut RedisConnManager, _uuid: &str, _ty: RedisEntityType)
        -> Result<(), NanoServiceError>
    { Ok(()) }

    #[io_transaction(FailingIo, SendVggCheckoutPost)]
    async fn send_vgg_checkout_post(_base_url: &str, _body: &VggCheckoutBody) -> Result<String, NanoServiceError> {
        Err(NanoServiceError::new("boom", NanoServiceErrorStatus::BadRequest))
    }

    // =========================================================
    // CPU HANDLE impls — function name MUST match the trait
    // =========================================================

    pub struct CpuOk;
    #[cpu_transaction(CpuOk, ExtractMonitorInfoVgg)]
    fn extract_monitor_info_vgg(_html: &str) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
        // qty=2, price=80 <= 150, section "201" (not avoided)
        Ok(vec![listing("L_OK","E_OK","201","2","160","80")])
    }

    pub struct CpuInvalid;
    #[cpu_transaction(CpuInvalid, ExtractMonitorInfoVgg)]
    fn extract_monitor_info_vgg(_html: &str) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
        // section "101" is avoided in sample_event_ok -> triggers early false
        Ok(vec![listing("L_BAD","E_BAD","101","2","160","80")])
    }

    pub struct CpuEmpty;
    #[cpu_transaction(CpuEmpty, ExtractMonitorInfoVgg)]
    fn extract_monitor_info_vgg(_html: &str) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
        Ok(vec![])
    }

    // =========================
    // major_units extractors
    // =========================

    #[test]
    fn major_units_from_formatted_u64_basic_and_commas() {
        init_test_logging();
        assert_eq!(major_units_from_formatted_u64("£1,234"), Some(1234));
        assert_eq!(major_units_from_formatted_u64("USD 999"), Some(999));
        assert_eq!(major_units_from_formatted_u64("no-digits"), None);
    }

    #[test]
    fn major_units_from_formatted_u64_overflow_none() {
        init_test_logging();
        let s = "9".repeat(40);
        assert!(major_units_from_formatted_u64(&s).is_none());
    }

    #[test]
    fn major_units_from_formatted_u32_basic_and_commas() {
        init_test_logging();
        assert_eq!(major_units_from_formatted_u32("€2.099"), Some(2099));
        assert_eq!(major_units_from_formatted_u32("GBP 0"), Some(0));
        assert_eq!(major_units_from_formatted_u32("none"), None);
    }

    #[test]
    fn major_units_from_formatted_u32_overflow_none() {
        init_test_logging();
        // definitely beyond u32
        let s = "9".repeat(20);
        assert!(major_units_from_formatted_u32(&s).is_none());
    }

    // =========================
    // assert_monitor_res_validity
    // =========================

    #[test]
    fn validity_ok_when_qty_threshold_and_not_avoided() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L1","E1","201","2","160","80")];
        assert!(assert_monitor_res_validity(&ev, &parsed).unwrap());
    }

    #[test]
    fn validity_false_when_over_threshold() {
        init_test_logging();
        let mut ev = sample_event_ok();
        ev.hit_price_threshold = 90;
        let parsed = vec![listing("L1","E1","201","2","200","100")];
        assert!(!assert_monitor_res_validity(&ev, &parsed).unwrap());
    }

    #[test]
    fn validity_false_when_qty_mismatch() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L1","E1","201","3","300","100")];
        assert!(!assert_monitor_res_validity(&ev, &parsed).unwrap());
    }

    #[test]
    fn validity_false_when_section_is_avoided() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L1","E1","101","2","160","80")];
        assert!(!assert_monitor_res_validity(&ev, &parsed).unwrap());
    }

    #[test]
    fn validity_errors_on_non_numeric_price() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L1","E1","201","2","160","eighty")];
        let err = assert_monitor_res_validity(&ev, &parsed).unwrap_err();
        assert!(format!("{err}").contains("Could not parse formatted_price_per_ticket"));
    }

    #[test]
    fn validity_errors_on_non_numeric_ticket_qty() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L1","E1","201","two","160","80")];
        let err = assert_monitor_res_validity(&ev, &parsed).unwrap_err();
        assert!(format!("{err}").contains("Failure parsing first info struct ticket quantity to u32"));
    }

    #[test]
    fn validity_errors_when_no_listings() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed: Vec<ExtractedMonitorInfo> = vec![];
        let err = assert_monitor_res_validity(&ev, &parsed).unwrap_err();
        assert!(format!("{err}").contains("No parsed info structs"));
    }

    // =========================
    // build_endpoint_body
    // =========================

    #[test]
    fn build_endpoint_body_ok() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L2","E2","201","2","160","80")];

        // minimal hand-made fixtures (snapshot is used in monitor/cache tests)
        let acc = VggAccount {
            vgg_account_uuid: "acc-uuid-1".into(),
            kameleo_profile_uuid: "prof-uuid-1".into(),
            // this field exists on VggAccount (not on browser profile)
            last_logged_in_vgg: dt(2025, 1, 1, 0, 0, 0),
            email: "acc@example.com".into(),
            password: "secret".into(),
            last_four_digits_cc: 4242,
            cvv: 123,
        };
        let prof = TrimmedKameleoBrowserProfile {
            kameleo_profile_uuid: "prof-uuid-1".into(),
            kameleo_profile_name: "Profile One".into(),
            customer_name: "Alice".into(),
            profile_email: "alice@example.com".into(),
            proxy_str: "".into(),
            clipped: false,
        };

        let body = build_endpoint_body::<MonitorGoodCfg>(&ev, &parsed, &acc, &prof).unwrap();
        assert_eq!(body.retries, 3);
        assert_eq!(body.listing_info.listing_id, "L2");
        assert_eq!(body.listing_info.min_price, "80");
        assert_eq!(body.listing_info.ticket_quantity, "2");
    }

    #[test]
    fn build_endpoint_body_parses_currency_and_commas() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L3","E3","201","2","160","£1,234")];

        let acc = VggAccount {
            vgg_account_uuid: "acc-uuid-2".into(),
            kameleo_profile_uuid: "prof-uuid-2".into(),
            last_logged_in_vgg: dt(2025, 1, 1, 0, 0, 0),
            email: "acc2@example.com".into(),
            password: "secret".into(),
            last_four_digits_cc: 1111,
            cvv: 222,
        };
        let prof = TrimmedKameleoBrowserProfile {
            kameleo_profile_uuid: "prof-uuid-2".into(),
            kameleo_profile_name: "Profile Two".into(),
            customer_name: "Bob".into(),
            profile_email: "bob@example.com".into(),
            proxy_str: "".into(),
            clipped: false,
        };

        let body = build_endpoint_body::<MonitorGoodCfg>(&ev, &parsed, &acc, &prof).unwrap();
        assert_eq!(body.listing_info.min_price, "1234"); // currency/commas stripped
    }

    #[test]
    fn build_endpoint_body_errors_when_no_listings() {
        init_test_logging();
        let ev = sample_event_ok();
        let acc = VggAccount {
            vgg_account_uuid: "acc-uuid-1".into(),
            kameleo_profile_uuid: "prof-uuid-1".into(),
            last_logged_in_vgg: dt(2025, 1, 1, 0, 0, 0),
            email: "acc@example.com".into(),
            password: "secret".into(),
            last_four_digits_cc: 4242,
            cvv: 123,
        };
        let prof = TrimmedKameleoBrowserProfile {
            kameleo_profile_uuid: "prof-uuid-1".into(),
            kameleo_profile_name: "Profile One".into(),
            customer_name: "Alice".into(),
            profile_email: "alice@example.com".into(),
            proxy_str: "".into(),
            clipped: false,
        };

        let err = build_endpoint_body::<MonitorGoodCfg>(&ev, &[], &acc, &prof).unwrap_err();
        assert!(format!("{err}").contains("No parsed info structs"));
    }

    #[test]
    fn build_endpoint_body_errors_when_retries_not_int() {
        init_test_logging();
        let ev = sample_event_ok();
        let parsed = vec![listing("L1","E1","201","2","160","80")];
        let acc = VggAccount {
            vgg_account_uuid: "acc-uuid-1".into(),
            kameleo_profile_uuid: "prof-uuid-1".into(),
            last_logged_in_vgg: dt(2025, 1, 1, 0, 0, 0),
            email: "acc@example.com".into(),
            password: "secret".into(),
            last_four_digits_cc: 4242,
            cvv: 123,
        };
        let prof = TrimmedKameleoBrowserProfile {
            kameleo_profile_uuid: "prof-uuid-1".into(),
            kameleo_profile_name: "Profile One".into(),
            customer_name: "Alice".into(),
            profile_email: "alice@example.com".into(),
            proxy_str: "".into(),
            clipped: false,
        };

        let err = build_endpoint_body::<MonitorBadRetriesCfg>(&ev, &parsed, &acc, &prof).unwrap_err();
        assert!(format!("{err}").contains("Failure parsing retry env variable"));
    }

    // =========================
    // calculate_commission (returns struct)
    // =========================

    #[test]
    fn calculate_commission_ok_returns_struct() {
        init_test_logging();
        // Use 0% fees/taxes to mirror old "no-fees" baseline and assert new fields.
        let ev = VggEvent {
            url: "x".into(),
            ticket_quantity: 2,
            hit_price_threshold: 999,
            sections_to_avoid: vec![],
            per_ticket_tax_percentage: 0,
            per_ticket_fee_percentage: 0,
        };
        let parsed = vec![listing("L1","E1","201","2","100","50")];
        let c = calculate_commission(&ev, &parsed, "script-1", "acc-uuid-1", "prof-uuid-1", "Alice", "alice@example.com").unwrap();

        assert_eq!(c.script_uuid, "script-1");
        assert_eq!(c.event_id, "E1");
        assert_eq!(c.listing_id, "L1");

        // Averages/benchmarks unchanged
        assert_eq!(c.average_benchmark_per_ticket, "50");
        assert_eq!(c.benchmark_total, "100");

        // New fields reflect zero fees/taxes
        assert_eq!(c.per_ticket_tax_percentage, "0");
        assert_eq!(c.per_ticket_fees_percentage, "0");
        assert_eq!(c.bought_tickets_overall_fees_and_tax, "0");
        assert_eq!(c.benchmark_tickets_overall_fees_and_tax, "0");
        assert_eq!(c.bought_tickets_overall_cost, "100");
        assert_eq!(c.benchmark_tickets_overall_cost, "100");

        // Profit field renamed and now "after fees"
        assert_eq!(c.overall_profit_after_fees, "0");

        // Optional neighbor listing fields should default to "0"
        assert_eq!(c.listing_2_raw_price_per_ticket, "0");
        assert_eq!(c.listing_3_raw_price_per_ticket, "0");
        assert_eq!(c.listing_4_raw_price_per_ticket, "0");

        // Currency code propagation (from first listing)
        assert_eq!(c.buyer_currency_code, "GBP");
        assert_eq!(c.listing_currency_code, "GBP");
    }

    #[test]
    fn calculate_commission_includes_fees_and_taxes() {
        init_test_logging();
        // qty=3, prices: 100,120,140,160 -> avg = 130
        // tax 10% + fee 5% = 15%
        let ev = VggEvent {
            url: "x".into(),
            ticket_quantity: 3,
            hit_price_threshold: 999,
            sections_to_avoid: vec![],
            per_ticket_tax_percentage: 10,
            per_ticket_fee_percentage: 5,
        };
        let parsed = vec![
            listing("L1","E1","201","3","300","100"),
            listing("L2","E1","201","3","360","120"),
            listing("L3","E1","201","3","420","140"),
            listing("L4","E1","201","3","480","160"),
        ];
        let c = calculate_commission(&ev, &parsed, "script-2", "acc-uuid-2", "prof-uuid-2", "Bob", "bob@example.com").unwrap();

        // Benchmarks
        assert_eq!(c.average_benchmark_per_ticket, "130"); // (100+120+140+160)/4
        assert_eq!(c.benchmark_total, "390");              // 130 * 3

        // Fees/taxes:
        // bought: 100 * 15% = 15 per ticket -> *3 = 45
        assert_eq!(c.bought_raw_price_total, "300");
        assert_eq!(c.bought_tickets_overall_fees_and_tax, "45");
        assert_eq!(c.bought_tickets_overall_cost, "345");

        // benchmark: 130 * 15% = 19 (integer floor) per ticket -> *3 = 57
        assert_eq!(c.benchmark_tickets_overall_fees_and_tax, "57");
        assert_eq!(c.benchmark_tickets_overall_cost, "447");

        // Profit after fees = 447 - 345 = 102
        assert_eq!(c.overall_profit_after_fees, "102");

        // Percentages are echoed through
        assert_eq!(c.per_ticket_tax_percentage, "10");
        assert_eq!(c.per_ticket_fees_percentage, "5");

        // Neighbor listing digits extraction
        assert_eq!(c.listing_2_raw_price_per_ticket, "120");
        assert_eq!(c.listing_3_raw_price_per_ticket, "140");
        assert_eq!(c.listing_4_raw_price_per_ticket, "160");
    }

    #[test]
    fn calculate_commission_partial_vec_and_non_digit_neighbors() {
        init_test_logging();
        // qty=2; second listing has a non-numeric formatted price -> strict average should error
        let ev = VggEvent {
            url: "x".into(),
            ticket_quantity: 2,
            hit_price_threshold: 999,
            sections_to_avoid: vec![],
            per_ticket_tax_percentage: 1,
            per_ticket_fee_percentage: 1,
        };
        let parsed = vec![
            listing("L1","E1","201","2","200","£100"), // ok, parses to 100
            listing("L2","E1","201","2","??","foo"),   // BAD: fails parsing for average at idx 1
        ];

        let err = calculate_commission(
            &ev,
            &parsed,
            "script-3",
            "acc-uuid-3",
            "prof-uuid-3",
            "Cara",
            "cara@example.com",
        )
        .unwrap_err();

        assert!(format!("{err}").contains("could not parse formatted price at index 1"));
    }

    #[test]
    fn calculate_commission_overflow_in_combined_percentage_errors() {
        init_test_logging();
        let ev = VggEvent {
            url: "x".into(),
            ticket_quantity: 1,
            hit_price_threshold: 0,
            sections_to_avoid: vec![],
            per_ticket_tax_percentage: u32::MAX,
            per_ticket_fee_percentage: 1,
        };
        let parsed = vec![listing("L1","E1","201","1","100","50")];
        let err = calculate_commission(&ev, &parsed, "script-4", "acc-uuid-4", "prof-uuid-4", "D", "d@example.com").unwrap_err();
        assert!(format!("{err}").contains("overflow while adding tax and fee percentages"));
    }

    #[test]
    fn calculate_commission_negative_profit_is_allowed() {
        init_test_logging();
        // Bought per ticket = 200, neighbors cheap (avg 100)
        let ev = VggEvent {
            url: "x".into(),
            ticket_quantity: 2,
            hit_price_threshold: 999,
            sections_to_avoid: vec![],
            per_ticket_tax_percentage: 0,
            per_ticket_fee_percentage: 0,
        };
        let parsed = vec![
            listing("L1","E1","201","2","400","200"), // bought
            listing("L2","E1","201","2","200","100"),
            listing("L3","E1","201","2","200","100"),
        ];
        let c = calculate_commission(&ev, &parsed, "script-5", "acc-uuid-5", "prof-uuid-5", "E", "e@example.com").unwrap();

        // avg per ticket = floor((200 + 100 + 100) / 3) = 133 (integer division in code is u64 sum / count)
        // benchmark_total = 133 * 2 = 266
        // bought_total = 200 * 2 = 400
        // profit after fees = 266 - 400 = -134
        assert_eq!(c.average_benchmark_per_ticket, "133");
        assert_eq!(c.benchmark_total, "266");
        assert_eq!(c.bought_raw_price_total, "400");
        assert_eq!(c.overall_profit_after_fees, "-134");
    }

    #[test]
    fn calculate_commission_errors_when_no_listings() {
        init_test_logging();
        let ev = VggEvent {
            url: "x".into(),
            ticket_quantity: 1,
            hit_price_threshold: 0,
            sections_to_avoid: vec![],
            per_ticket_tax_percentage: 0,
            per_ticket_fee_percentage: 0,
        };
        let err = calculate_commission(&ev, &[], "script-3", "acc-uuid-1", "prof-uuid-1", "Alice", "alice@example.com").unwrap_err();
        assert!(format!("{err}").contains("No listings"));
    }

    // =========================
    // cache_logic (uses snapshot via Monitor*Cfg)
    // =========================

    #[tokio::test]
    async fn cache_logic_ok_chooses_account() {
        init_test_logging();
        let acc = cache_logic::<TestIo, MonitorGoodCfg>().await.unwrap();
        assert!(!acc.vgg_account_uuid.is_empty());
        assert!(!acc.kameleo_profile_uuid.is_empty());
    }

    #[tokio::test]
    async fn cache_logic_errors_when_all_accounts_too_old() {
        init_test_logging();
        let err = cache_logic::<TestIo, MonitorStrictCutoffCfg>().await.unwrap_err();
        assert!(format!("{err}").contains("couldn't find any available"));
    }

    #[tokio::test]
    async fn cache_logic_errors_when_bad_cutoff_env() {
        init_test_logging();
        let err = cache_logic::<TestIo, MonitorBadCutoffCfg>().await.unwrap_err();
        assert!(format!("{err}").contains("must be an integer"));
    }

    // =========================
    // monitor_task_logic end-to-end
    // =========================

    #[tokio::test]
    async fn monitor_task_returns_false_when_validity_fails() {
        init_test_logging();
        let ev = sample_event_ok();
        let client = Client::builder().build().unwrap();
        let wreq_client_profile = WreqClientProfile {
            client,
            profile: Emulation::Chrome136,
        };
        let ok = monitor_task_logic::<TestIo, MonitorGoodCfg, CpuInvalid>(&ev, &wreq_client_profile).await.unwrap();
        assert!(!ok);
    }

    #[tokio::test]
    async fn monitor_task_success_happy_path() {
        init_test_logging();
        let ev = sample_event_ok();
        let client = Client::builder().build().unwrap();
        let wreq_client_profile = WreqClientProfile {
            client,
            profile: Emulation::Chrome136,
        };
        let ok = monitor_task_logic::<TestIo, MonitorGoodCfg, CpuOk>(&ev, &wreq_client_profile).await.unwrap();
        assert!(ok);
    }

    #[tokio::test]
    async fn monitor_task_propagates_checkout_error() {
        init_test_logging();
        let ev = sample_event_ok();
        let client = Client::builder().build().unwrap();
        let wreq_client_profile = WreqClientProfile {
            client,
            profile: Emulation::Chrome136,
        };
        let err = monitor_task_logic::<FailingIo, MonitorGoodCfg, CpuOk>(&ev, &wreq_client_profile).await.unwrap_err();
        assert!(format!("{err}").contains("boom"));
    }

    #[tokio::test]
    async fn monitor_task_propagates_empty_parse_error() {
        init_test_logging();
        let ev = sample_event_ok();
        let client = Client::builder().build().unwrap();
        let wreq_client_profile = WreqClientProfile {
            client,
            profile: Emulation::Chrome136,
        };
        let err = monitor_task_logic::<TestIo, MonitorGoodCfg, CpuEmpty>(&ev, &wreq_client_profile).await.unwrap_err();
        assert!(format!("{err}").contains("No parsed info structs"));
    }
}
