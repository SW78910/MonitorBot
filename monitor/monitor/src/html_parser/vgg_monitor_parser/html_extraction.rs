use kernel::utils::errors::{NanoServiceError, NanoServiceErrorStatus};
use scraper::{Html, Selector};
use crate::html_parser::vgg_monitor_parser::stock_extraction::extract_first_four_from_index_json;
use kernel::extracted_info::{
    ExtractedMonitorInfo
};


/// Central place for the JSON blob selector.
/// Keeping it simple; add attributes if needed later.
// pub const INDEX_DATA_SELECTOR: &str = "script#index-data[type='application/json']";
pub const INDEX_DATA_SELECTOR: &str = "script#index-data";

/// Parses raw HTML into a document.
fn parse_html(document: &str) -> Html {
    // `Html::parse_document` parses a string into a DOM tree. 
    Html::parse_document(document) // :contentReference[oaicite:1]{index=1}
}

/// Extracts the raw JSON text from the `#index-data` script tag.
pub fn extract_index_data_json(html: &str) -> Result<String, NanoServiceError> {
    let doc = parse_html(html);

    let selector = Selector::parse(INDEX_DATA_SELECTOR).map_err(|e| {
        // Preserve the `scraper` selector error message.
        NanoServiceError::new(
            format!(
                "Failed to build selector '{}': {}",
                INDEX_DATA_SELECTOR,
                e.to_string()
            ),
            NanoServiceErrorStatus::BadRequest,
        )
    })?; // :contentReference[oaicite:2]{index=2}

    let mut scripts = doc.select(&selector);

    let el = scripts
        .next()
        .ok_or_else(|| NanoServiceError::new("index-data script not found", NanoServiceErrorStatus::NotFound))?;

    // Join text nodes from the <script> element.
    let raw = el.text().collect::<Vec<_>>().join("").trim().to_string(); // :contentReference[oaicite:3]{index=3}
    if raw.is_empty() {
        return Err(NanoServiceError::new(
            "index-data script contained no text",
            NanoServiceErrorStatus::NotFound,
        ));
    }

    Ok(raw)
}

/// Our highest level callable function to extract info from HTML.
/// Returns the vector of extrated monitor info for our first 4 items of stock.
/// Item at index = 0 is the lowest priced stock - preserves order.
pub fn extract_monitor_info_from_html(
    html: &str,
) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
    let json = extract_index_data_json(html)?;
    extract_first_four_from_index_json(&json)
}


#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::Value;

    // Load the real-ish HTML fixture you keep in parser_test_files.
    const TEST_HTML: &str = include_str!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/src/html_parser/vgg_monitor_parser/parser_test_files/test_html.html"
    ));

    #[test]
    fn extract_index_data_json_reads_fixture_and_is_valid_json() {
        let json = extract_index_data_json(TEST_HTML)
            .expect("should find #index-data and return JSON string");
        assert!(!json.is_empty(), "JSON should not be empty");
        // sanity check: it parses as JSON
        serde_json::from_str::<Value>(&json).expect("returned string should be valid JSON");
    }

    #[test]
    fn extract_monitor_info_from_html_returns_up_to_four_items() {
        let infos = extract_monitor_info_from_html(TEST_HTML)
            .expect("should parse and map first four items");
        assert!(!infos.is_empty(), "should get at least one item from the fixture");
        assert!(infos.len() <= 4, "must cap at 4 items");
        // a couple of important fields should not be empty for the first item
        let first = &infos[0];
        assert!(
            !first.listing_id.is_empty(),
            "listing_id should be populated from JSON"
        );
        assert!(
            !first.price_per_ticket.is_empty(),
            "price_per_ticket should be populated from JSON"
        );
    }

    #[test]
    fn extract_index_data_json_errors_when_script_missing() {
        let html = "<html><body><div>no index-data script here</div></body></html>";
        let err = extract_index_data_json(html).unwrap_err();
        let msg = err.to_string();
        assert!(
            msg.contains("index-data script not found"),
            "unexpected error message: {msg}"
        );
    }

    #[test]
    fn extract_index_data_json_errors_when_script_empty() {
        let html = r#"<html><body><script id="index-data"></script></body></html>"#;
        let err = extract_index_data_json(html).unwrap_err();
        assert!(
            err.to_string().contains("contained no text"),
            "should report empty script content"
        );
    }
}
