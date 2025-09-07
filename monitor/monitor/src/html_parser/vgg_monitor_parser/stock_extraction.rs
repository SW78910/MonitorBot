use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use kernel::extracted_info::{
    ExtractedMonitorInfo,
    IndexData
};
use serde_json;


/// Extracts up to 4 items from the JSON string and maps to `ExtractedMonitorInfo`.
pub fn extract_first_four_from_index_json(
    raw_json: &str,
) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
    let index: IndexData = serde_json::from_str(raw_json).map_err(|e| {
        NanoServiceError::new(
            format!("Failed to parse index-data JSON - {}", e.to_string()),
            NanoServiceErrorStatus::BadRequest,
        )
    })?; // :contentReference[oaicite:4]{index=4}

    let mut out = Vec::new();

    for item in index.grid.items.iter().take(4) {
        out.push(ExtractedMonitorInfo {
            listing_id: opt_num_to_string(item.listing_id),
            event_id: opt_num_to_string(item.event_id),
            section: item.section.clone().unwrap_or_default(),
            section_id: opt_num_to_string(item.section_id),
            available_tickets: opt_num_to_string(item.available_tickets),
            raw_price: opt_float_to_string(item.raw_price),
            price_per_ticket: item.price.clone().unwrap_or_default(),
            listing_currency_code: item.listing_currency_code.clone().unwrap_or_default(),
            buyer_currency_code: item.buyer_currency_code.clone().unwrap_or_default(),
            face_value: opt_float_to_string(item.face_value),
            face_value_currency_code: item.face_value_currency_code.clone().unwrap_or_default(),
            created_date_time: item.created_date_time.clone().unwrap_or_default(),
            formatted_active_since: item.formatted_active_since.clone().unwrap_or_default(),
        });
    }

    Ok(out)
}


/// Helper to convert from number to string.
fn opt_num_to_string<T: ToString>(n: Option<T>) -> String {
    n.map(|x| x.to_string()).unwrap_or_default()
}


/// Helper to convert from float to string.
fn opt_float_to_string(f: Option<f64>) -> String {
    f.map(|x| {
        // Keep it simple; default Display is fine (matches JSON numbers).
        // If needed later, format with 2dp or locale.
        x.to_string()
    })
    .unwrap_or_default()
}
