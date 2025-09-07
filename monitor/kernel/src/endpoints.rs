use serde::{Serialize, Deserialize};

/// Listing info for checkout.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ListingInfo {
    pub url: String,
    pub listing_id: String,
    pub event_id: String,
    pub min_price: String,
    pub ticket_quantity: String,
}

/// Login body.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VggLoginBody {
    pub script_uuid: String,
    pub profile_uuid: String,
    pub profile_name: String,
    pub email: String,
    pub password: String,
    pub retries: i32,
}

/// Checkout body.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VggCheckoutBody {
    pub script_uuid: String,
    pub profile_uuid: String,
    pub profile_name: String,
    pub email: String,
    pub password: String,
    pub retries: i32,
    pub last_four_digits: String,
    pub cvv: String,
    pub listing_info: ListingInfo,
}
