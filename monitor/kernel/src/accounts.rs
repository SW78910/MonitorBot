use serde::{Deserialize, Serialize};
use chrono::NaiveDateTime;


/// Struct representing a vgg account
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct VggAccount {
    /// Our internal uuid for this VGG account
    pub vgg_account_uuid: String,
    /// The kameleo profile to use with this account
    pub kameleo_profile_uuid: String,
    /// Date this account was last logged into vgg
    pub last_logged_in_vgg: NaiveDateTime,
    pub email: String,
    pub password: String,
    pub last_four_digits_cc: u16,
    pub cvv: u16,
}