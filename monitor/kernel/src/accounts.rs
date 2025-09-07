use serde::{Deserialize, Serialize};


/// Struct representing a vgg account
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct VggAccount {
    /// Our internal uuid for this VGG account
    vgg_account_uuid: String,
    /// The kameleo profile to use with this account
    kameleo_profile_uuid: String,
    email: String,
    password: String,
    last_four_digits_cc: u16,
    cvv: u16,
}