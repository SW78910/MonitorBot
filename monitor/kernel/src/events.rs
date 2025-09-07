use serde::{Deserialize, Serialize};


/// This represents an event to monitor.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct VggEvent {
    pub url: String,
    pub ticket_quantity: u32,
    /// The price at below which you hit on a ticket.
    pub hit_price_threshold: u32,
    /// Any section numbers to not hit on.
    pub sections_to_avoid: Vec<u32>,
}