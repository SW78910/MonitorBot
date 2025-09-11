use serde::{Deserialize, Serialize};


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