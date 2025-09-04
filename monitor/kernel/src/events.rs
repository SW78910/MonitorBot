use serde::{Deserialize, Serialize};


/// This represents an event to monitor.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct VggEvent {
    url: String,
    ticket_quantity: u16,
    /// The price at below which you hit on a ticket.
    hit_threshold: u16,
}