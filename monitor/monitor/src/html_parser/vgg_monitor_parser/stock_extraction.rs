use kernel::extracted_info::{ExtractedMonitorInfo, IndexData};
use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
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
    })?;

    let mut out = Vec::new();

    for item in index.grid.items.iter().take(4) {
        out.push(ExtractedMonitorInfo {
            listing_id: opt_num_to_string(item.listing_id),
            event_id: opt_num_to_string(item.event_id),
            section: item.section.clone().unwrap_or_default(),
            section_id: opt_num_to_string(item.section_id),
            available_tickets: opt_num_to_string(item.available_tickets),
            raw_price: opt_float_to_string(item.raw_price),
            formatted_price_per_ticket: item.price.clone().unwrap_or_default(),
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


/// HTML → extract `#index-data` JSON → map first four listings.
pub fn extract_first_four_from_html(html: &str) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
    // Use the shared HTML extractor (single source of truth for locating the JSON blob).
    let raw_json =
        crate::html_parser::vgg_monitor_parser::html_extraction::extract_index_data_json(html)?;
    extract_first_four_from_index_json(&raw_json)
}


// ---------- helpers ----------

fn opt_num_to_string<T: ToString>(n: Option<T>) -> String {
    n.map(|x| x.to_string()).unwrap_or_default()
}

fn opt_float_to_string(f: Option<f64>) -> String {
    f.map(|x| x.to_string()).unwrap_or_default()
}


// ---------- tests (HTML-only) ----------

#[cfg(all(test, not(any(feature = "integration-test", feature = "integration-test-long-running"))))]
mod tests {
    use super::*;

    // Canonical happy-path HTML fixture (shared with the HTML extractor tests)
    const TEST_HTML_HAPPY: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/test_html.html"
    ));

    // Edge - 6 listings -> ensure we cap at 4 and preserve order
    const TEST_HTML_SIX_ITEMS: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/test_html_six_items.html"
    ));

    // Edge - missing optional fields -> ensure we default to empty strings
    const TEST_HTML_MISSING_FIELDS: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/test_html_missing_fields.html"
    ));

    // Edge - malformed JSON inside #index-data -> ensure we bubble a parse error
    const TEST_HTML_BAD_JSON: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/test_html_bad_json.html"
    ));

    #[test]
    fn extracts_first_two_from_realistic_happy_fixture() {
        let items = extract_first_four_from_html(TEST_HTML_HAPPY)
            .expect("HTML -> JSON -> map ok");

        assert!(items.len() >= 2, "expected at least two items in happy fixture");

        // First item (Upper Tier) — values mirror the real snippet
        let a = &items[0];
        assert_eq!(a.listing_id, "10275037041");
        assert_eq!(a.event_id, "155368481");
        assert_eq!(a.section, "Upper Tier");
        assert_eq!(a.section_id, "57042");
        assert_eq!(a.available_tickets, "2");
        assert_eq!(a.raw_price, "420.02");
        assert_eq!(a.formatted_price_per_ticket, "£420");
        assert_eq!(a.listing_currency_code, "EUR");
        assert_eq!(a.buyer_currency_code, "GBP");
        assert_eq!(a.face_value, "120");
        assert_eq!(a.face_value_currency_code, "EUR");
        assert_eq!(a.formatted_active_since, "yesterday");
        assert!(!a.created_date_time.is_empty());

        // Second item (section 531)
        let b = &items[1];
        assert_eq!(b.listing_id, "10085226853");
        assert_eq!(b.event_id, "155368481");
        assert_eq!(b.section, "531");
        assert_eq!(b.section_id, "98541");
        assert_eq!(b.available_tickets, "2");
        assert_eq!(b.raw_price, "431.72");
        assert_eq!(b.formatted_price_per_ticket, "£432");
        assert_eq!(b.listing_currency_code, "GBP");
        assert_eq!(b.buyer_currency_code, "GBP");
        assert_eq!(b.face_value, "88");
        assert!(!b.created_date_time.is_empty());
        assert!(!b.formatted_active_since.is_empty());
    }

    #[test]
    fn caps_at_four_items_and_preserves_order() {
        let items = extract_first_four_from_html(TEST_HTML_SIX_ITEMS)
            .expect("should parse six-item HTML");

        assert_eq!(items.len(), 4, "must only take the first four items");
        assert_eq!(items[0].listing_id, "11");
        assert_eq!(items[1].listing_id, "12");
        assert_eq!(items[2].listing_id, "13");
        assert_eq!(items[3].listing_id, "14");
    }

    #[test]
    fn missing_optional_fields_become_empty_strings_html() {
        let items = extract_first_four_from_html(TEST_HTML_MISSING_FIELDS)
            .expect("should parse missing-fields HTML");

        assert_eq!(items.len(), 2);

        // Item 0: only IDs present, rest default to empty strings
        let a = &items[0];
        assert_eq!(a.listing_id, "1");
        assert_eq!(a.event_id, "10");
        assert_eq!(a.section, "");
        assert_eq!(a.section_id, "");
        assert_eq!(a.available_tickets, "");
        assert_eq!(a.raw_price, "");
        assert_eq!(a.formatted_price_per_ticket, "");
        assert_eq!(a.listing_currency_code, "");
        assert_eq!(a.buyer_currency_code, "");
        assert_eq!(a.face_value, "");
        assert_eq!(a.face_value_currency_code, "");
        assert_eq!(a.created_date_time, "");
        assert_eq!(a.formatted_active_since, "");

        // Item 1: a couple of fields set
        let b = &items[1];
        assert_eq!(b.listing_id, "2");
        assert_eq!(b.event_id, "20");
        assert_eq!(b.section, "B1");
        assert_eq!(b.formatted_price_per_ticket, "£200");
    }

    #[test]
    fn bad_json_inside_index_data_propagates_parse_error() {
        let err = extract_first_four_from_html(TEST_HTML_BAD_JSON).unwrap_err();
        let msg = err.to_string();
        assert!(
            msg.contains("Failed to parse index-data JSON"),
            "unexpected error message: {msg}"
        );
    }
}
