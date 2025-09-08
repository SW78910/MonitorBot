use crate::html_parser::vgg_monitor_parser::html_extraction::extract_monitor_info_from_html;
use crate::io_traits::trait_definitions::{
    CacheVggAccount, DeleteVggAccount, GetRedisConnection, GetVggAccount, SendMonitorRequest, SendVggCheckoutPost
};
use crate::io_traits::redis::utils::RedisEntityType;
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
use wreq::Client;
use wreq_util::Emulation;


/// Assert the validity of the result from the monitor ping.
pub fn assert_monitor_res_validity(vgg_event: &VggEvent, parsed_html_vec: &Vec<ExtractedMonitorInfo>) -> Result<bool, NanoServiceError> {
    if let Some(first_info_struct) = parsed_html_vec.get(0) {   
            let info_struct_price: u32 = first_info_struct.price_per_ticket.trim().parse().map_err( |e| NanoServiceError::new(
            format!("Failure parsing first info struct price per ticket to u32 - {}", e),
            NanoServiceErrorStatus::BadRequest,
        ))?;
        let available_tickets: u32 = first_info_struct.available_tickets.trim().parse().map_err( |e| NanoServiceError::new(
            format!("Failure parsing first info struct ticket quantity to u32 - {}", e),
            NanoServiceErrorStatus::BadRequest,
        ))?;
        let section_number: u32 = first_info_struct.section.trim().parse().map_err( |e| NanoServiceError::new(
            format!("Failure parsing first info struct section number to u32 - {}", e),
            NanoServiceErrorStatus::BadRequest,
        ))?;

        // TODO => Log this info
        let ticket_quantity_validity = vgg_event.ticket_quantity == available_tickets;
        let vgg_price_validity = vgg_event.hit_price_threshold >= info_struct_price;
        let section_reverse_validation = vgg_event.sections_to_avoid.contains(&section_number);

        if ticket_quantity_validity && vgg_price_validity && !section_reverse_validation {
            return Ok(true);
        } else {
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

/// Calculate the commission for the monitor ping.
/// Compensates for possible vec not being full.
pub fn calculate_commission(
    vgg_event: &VggEvent,
    parsed: &[ExtractedMonitorInfo],
    vgg_account_uuid: &str,
    kameleo_proifle_uuid: &str,
    customer_name: &str,
    profile_email: &str,
) -> Result<CalculatedComission, NanoServiceError> {
    let first = parsed.first().ok_or_else(|| {
        NanoServiceError::new("No listings to calculate commission", NanoServiceErrorStatus::BadRequest)
    })?;

    let p = |label: &str, s: &str| -> Result<u32, NanoServiceError> {
        s.trim().parse::<u32>().map_err(|e| {
            NanoServiceError::new(format!("Parse {label} failed: {e}"), NanoServiceErrorStatus::BadRequest)
        })
    };

    let qty = vgg_event.ticket_quantity;
    let first_pp = p("price_per_ticket[0]", &first.price_per_ticket)?;
    let first_total = p("raw_price[0]", &first.raw_price)?;

    let mut sum = 0u32;
    let mut count = 0u32;
    for i in 0..4 {
        if let Some(it) = parsed.get(i) {
            sum = sum.checked_add(p(&format!("price_per_ticket[{i}]"), &it.price_per_ticket)?) // propagate error
                     .ok_or_else(|| NanoServiceError::new("overflow while summing prices", NanoServiceErrorStatus::BadRequest))?;
            count += 1;
        }
    }
    let avg_per_ticket = if count > 0 { sum / count } else { 0 };
    let benchmark_total = avg_per_ticket.saturating_mul(qty);
    let overall_profit = (benchmark_total as i64 - first_total as i64).to_string();

    let listing_pp = |i: usize| parsed.get(i).map(|x| x.price_per_ticket.clone()).unwrap_or_else(|| "0".into());

    Ok(CalculatedComission {
        vgg_account_uuid: vgg_account_uuid.to_string(),
        kameleo_proifle_uuid: kameleo_proifle_uuid.to_string(),
        customer_name: customer_name.to_string(),
        profile_email: profile_email.to_string(),
        url: vgg_event.url.clone(),
        ticket_quantity: qty.to_string(),
        event_id: first.event_id.clone(),
        listing_id: first.listing_id.clone(),
        section: first.section.clone(),
        currency: first.listing_currency_code.clone(),
        hit_threshold_per_ticket: vgg_event.hit_price_threshold.to_string(),
        bought_raw_price_per_ticket: first_pp.to_string(),
        bought_raw_price_total: first_total.to_string(),
        listing_2_raw_price_per_ticket: listing_pp(1),
        listing_3_raw_price_per_ticket: listing_pp(2),
        listing_4_raw_price_per_ticket: listing_pp(3),
        average_benchmark_per_ticket: avg_per_ticket.to_string(),
        benchmark_total: benchmark_total.to_string(),
        overall_profit,
    })
}


/// TODO => Randomise order of indexes so you randomly use different accounts.
/// Returns the target vgg account to use for script running.
pub async fn cache_logic<X, Y>() -> Result<VggAccount, NanoServiceError> 
where 
    X: GetRedisConnection + CacheVggAccount + GetVggAccount + DeleteVggAccount,
    Y: GetConfigVariable,
{   
    // Fetch vgg accounts index and redis conn
    let vgg_accounts_index = get_vgg_accounts_index()?;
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
        
        // If not let's use that to run the script 
        } else {
            let full_vgg_account = get_vgg_account(&vgg_account_uuid)?;            
            X::cache_vgg_account(
                &mut redis_connection, 
                &vgg_account_uuid, 
                RedisEntityType::VggAccount,
                &full_vgg_account,
            ).await?;

            return Ok(full_vgg_account.clone())
        }
    }

    return Err(
        NanoServiceError::new(
            format!("Ran through all vgg account indexes and couldn't find any available."), 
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
    // Find right vgg account to use, and insert it into the cache temporarily.

    let retries = Y::get_config_variable("VGG_CHECKOUT_RETRIES".to_string())?; 
    let retry_int: i32 = retries.trim().parse().map_err( |e| NanoServiceError::new(
        format!("Failure parsing retry env variable to i32 in monitor task - {}", e),
        NanoServiceErrorStatus::BadRequest,
    ))?;

    // Create listing info struct
    let listing_info = match parsed_html_vec.get(0) {
        Some(listing) => {
            ListingInfo {
                url: vgg_event.url.clone(),
                listing_id: listing.listing_id.clone(),
                event_id: listing.event_id.clone(),
                min_price: listing.price_per_ticket.clone(),
                ticket_quantity: format!("{}", vgg_event.ticket_quantity),
            }
        },
        None => {
            return Err(
                NanoServiceError::new(
                    format!("No parsed info structs found in vec after parsing monitor HTML response."),
                    NanoServiceErrorStatus::BadRequest,
                )
            )
        },
    };

    // Build and return endpoint body
    Ok(VggCheckoutBody {
        script_uuid: Uuid::new_v4().to_string(),
        profile_uuid: kameleo_profile.kameleo_profile_uuid.clone(),
        profile_name: kameleo_profile.kameleo_profile_name.clone(),
        email: vgg_account.email.clone(),
        password: vgg_account.password.clone(),
        retries: retry_int,
        last_four_digits: vgg_account.last_four_digits_cc.to_string(),
        cvv: vgg_account.cvv.to_string(),
        listing_info: listing_info
    })
}


/// This contains our main monitor task logic. 
/// TODO => Logging throughout this method
pub async fn monitor_task_logic<X, Y, Z>(
    vgg_event: VggEvent,
    wreq_client: Client,
    wreq_profile: Emulation,
) -> Result<bool, NanoServiceError> 
where 
    X: SendMonitorRequest + GetRedisConnection + CacheVggAccount + GetVggAccount + DeleteVggAccount + SendVggCheckoutPost,
    Y: GetConfigVariable,
{
    let monitor_request_res = X::send_monitor_request(&vgg_event.url, wreq_client, wreq_profile).await?;
    let parsed_html_vec = extract_monitor_info_from_html(&monitor_request_res)?;

    // Return early if ping not valid
    let validity = assert_monitor_res_validity(&vgg_event, &parsed_html_vec)?;
    if validity == false {
        return Ok(false);
    };

    // Build endpoint body
    let vgg_account = cache_logic::<X, Y>().await?;
    let kameleo_profile = get_kameleo_profile(&vgg_account.kameleo_profile_uuid)?;
    let endpoint_body = build_endpoint_body::<Y>(&vgg_event, &parsed_html_vec, &vgg_account, &kameleo_profile)?;

    // Call the python MS
    // TODO => Err handling of response/logging
    // We'll leave account in cache and leave cache to wipe itself - this gives accounts a 20m rest too...
    let base_url = Y::get_config_variable("PYTHON_MS_BASE_URL".to_string())?; 
    let result = X::send_vgg_checkout_post(&base_url, &endpoint_body).await?;

    // Calculate commission
    // TODO => Logging
    let commission = calculate_commission(
        &vgg_event, 
        &parsed_html_vec, 
        &vgg_account.vgg_account_uuid, 
        &kameleo_profile.kameleo_profile_uuid, 
        &kameleo_profile.customer_name, 
        &kameleo_profile.profile_email
    )?;

    return Ok(true)
}


