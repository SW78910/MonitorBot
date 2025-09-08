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
        x.to_string()
    })
    .unwrap_or_default()
}



#[cfg(test)]
mod tests {
    use super::*;

    // Two JSON fixtures that exercise happy path and "missing fields become empty strings".
    const JSON_MINIMAL_5: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/index_data_minimal.json"
    ));

    const JSON_MISSING_FIELDS: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/index_data_missing_fields.json"
    ));

    #[test]
    fn extracts_first_four_and_maps_fields_from_fixture() {
        let items = extract_first_four_from_index_json(JSON_MINIMAL_5)
            .expect("JSON should parse and map");

        // should cap at 4 even though fixture has 5
        assert_eq!(items.len(), 4, "must only take the first four items");

        // spot-check the first item
        let a = &items[0];
        assert_eq!(a.listing_id, "1");
        assert_eq!(a.event_id, "10");
        assert_eq!(a.section, "A1");
        assert_eq!(a.section_id, "101");
        assert_eq!(a.available_tickets, "2");
        assert_eq!(a.raw_price, "101");
        assert_eq!(a.price_per_ticket, "£101");
        assert_eq!(a.listing_currency_code, "GBP");
        assert_eq!(a.buyer_currency_code, "GBP");
        assert_eq!(a.face_value, "50");
        assert_eq!(a.face_value_currency_code, "GBP");
        assert!(!a.created_date_time.is_empty());
        assert!(!a.formatted_active_since.is_empty());

        // and the fourth (ensures ordering preserved)
        let d = &items[3];
        assert_eq!(d.listing_id, "4");
        assert_eq!(d.price_per_ticket, "£104");
    }

    #[test]
    fn missing_optional_fields_become_empty_strings() {
        let items = extract_first_four_from_index_json(JSON_MISSING_FIELDS)
            .expect("JSON should parse");
        assert_eq!(items.len(), 2);

        let a = &items[0];
        assert_eq!(a.listing_id, "1");
        assert_eq!(a.event_id, "10");
        // everything else should default to empty string
        assert_eq!(a.section, "");
        assert_eq!(a.section_id, "");
        assert_eq!(a.available_tickets, "");
        assert_eq!(a.raw_price, "");
        assert_eq!(a.price_per_ticket, "");
        assert_eq!(a.listing_currency_code, "");
        assert_eq!(a.buyer_currency_code, "");
        assert_eq!(a.face_value, "");
        assert_eq!(a.face_value_currency_code, "");
        assert_eq!(a.created_date_time, "");
        assert_eq!(a.formatted_active_since, "");

        let b = &items[1];
        // second item has a couple of fields set; ensure they come through
        assert_eq!(b.listing_id, "2");
        assert_eq!(b.event_id, "20");
        assert_eq!(b.section, "B1");
        assert_eq!(b.price_per_ticket, "£200");
    }

    #[test]
    fn invalid_json_reports_parse_error() {
        let bad = "{this is not valid json}";
        let err = extract_first_four_from_index_json(bad).unwrap_err();
        assert!(
            err.to_string().contains("Failed to parse index-data JSON"),
            "should return a friendly parse error"
        );
    }
}
