use serde::{Deserialize, Serialize};


/// Calculated Commission Struct.
/// This is the commission and profit details calculated when hitting on a ticket.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct CalculatedComission {
    vgg_account_uuid: String,
    kameleo_proifle_uuid: String,
    customer_name: String,
    profile_email: String,
    url: String,
    ticket_quantity: String,
    event_id: String,
    listing_id: String,
    section: String,
    /// Assume currency stays same for all listings.
    currency: String,
    bought_raw_price_per_ticket: String,
    bought_raw_price_total: String,
    listing_2_raw_price_per_ticket: String,
    listing_3_raw_price_per_ticket: String,
    listing_4_raw_price_per_ticket: String,
    average_benchmark_per_ticket: String,
    benchmark_total: String,
    overall_profit: String,
}


/// This is the final output of monitor extraction of HTML.
/// This rust struct represents all info required when parsing a page's HTML.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ExtractedMonitorInfo {
    pub listing_id: String,
    pub event_id: String,
    pub section: String,
    pub section_id: String,
    pub available_tickets: String,
    pub raw_price: String,
    pub price: String,
    pub listing_currency_code: String,
    pub buyer_currency_code: String,
    pub face_value: String,
    pub face_value_currency_code: String,
    pub created_date_time: String,
    pub formatted_active_since: String
}

/// The first level of the index-data script JSON.
#[derive(Debug, Deserialize)]
pub struct IndexData {
    #[serde(default)]
    pub grid: Grid,
}

/// The second level of the index-data script JSON.
#[derive(Debug, Default, Deserialize)]
pub struct Grid {
    #[serde(default)]
    pub items: Vec<GridItem>,
}

/// The third level of the index-data script JSON.
#[derive(Debug, Default, Deserialize)]
pub struct GridItem {
    #[serde(rename = "listingId")]
    pub listing_id: Option<u64>,
    #[serde(rename = "eventId")]
    pub event_id: Option<u64>,
    #[serde(rename = "section")]
    pub section: Option<String>,
    #[serde(rename = "sectionId")]
    pub section_id: Option<u64>,
    #[serde(rename = "availableTickets")]
    pub available_tickets: Option<u64>,
    #[serde(rename = "rawPrice")]
    pub raw_price: Option<f64>,
    #[serde(rename = "price")]
    pub price: Option<String>,
    #[serde(rename = "listingCurrencyCode")]
    pub listing_currency_code: Option<String>,
    #[serde(rename = "buyerCurrencyCode")]
    pub buyer_currency_code: Option<String>,
    #[serde(rename = "faceValue")]
    pub face_value: Option<f64>,
    #[serde(rename = "faceValueCurrencyCode")]
    pub face_value_currency_code: Option<String>,
    #[serde(rename = "createdDateTime")]
    pub created_date_time: Option<String>,
    #[serde(rename = "formattedActiveSince")]
    pub formatted_active_since: Option<String>,
}