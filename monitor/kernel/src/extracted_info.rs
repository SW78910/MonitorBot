use serde::{Deserialize, Serialize};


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


/// This is the final output of monitor extraction of HTML.
/// This rust struct represents all info required when parsing a page's HTML.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct ExtractedMonitorInfo {
    pub listing_id: String,
    pub event_id: String,
    pub section: String,
    pub section_id: String,
    pub available_tickets: String,
    // Raw price of ticket (e.g. 420.02)
    pub raw_price: String,
    /// Formatted price per ticket available to user (e.g. £420)
    pub formatted_price_per_ticket: String,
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
    pub listing_id: Option<i64>,
    #[serde(rename = "eventId")]
    pub event_id: Option<i64>,
    #[serde(rename = "section")]
    pub section: Option<String>,
    #[serde(rename = "sectionId")]
    pub section_id: Option<i64>,
    #[serde(rename = "availableTickets")]
    pub available_tickets: Option<i64>,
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