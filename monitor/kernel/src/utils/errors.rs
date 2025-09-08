use serde::{Deserialize, Serialize};
use std::fmt;
use thiserror::Error;


/// The response error status for usually a HTTP request.
/// WreqRequestError allows monitors to rotate profile. 
#[derive(Error, Debug, Serialize, Deserialize, PartialEq)]
pub enum NanoServiceErrorStatus {
    #[error("Requested resource was not found")]
    NotFound,
    #[error("You are forbidden to access requested resource.")]
    Forbidden,
    #[error("Unknown Internal Error")]
    Unknown,
    #[error("Bad Request")]
    BadRequest,
    #[error("Conflict")]
    Conflict,
    #[error("Unauthorized")]
    Unauthorized,
    #[error("Wreq Request Error")]
    WreqRequestError,
}

impl NanoServiceErrorStatus {
    /// Constructs an error status from a numeric code.
    ///
    /// # Arguments
    /// * `code` - The numeric code representing the error status.
    ///
    /// # Returns
    /// * `NanoServiceErrorStatus` - The corresponding error status.
    pub fn from_code(code: u16) -> NanoServiceErrorStatus {
        match code {
            404 => NanoServiceErrorStatus::NotFound,
            403 => NanoServiceErrorStatus::Forbidden,
            400 => NanoServiceErrorStatus::BadRequest,
            409 => NanoServiceErrorStatus::Conflict,
            401 => NanoServiceErrorStatus::Unauthorized,
            429 => NanoServiceErrorStatus::WreqRequestError,
            _ => NanoServiceErrorStatus::Unknown,
        }
    }

    /// Numeric HTTP-ish code for this status.
    pub fn code(&self) -> u16 {
        match self {
            NanoServiceErrorStatus::NotFound => 404,
            NanoServiceErrorStatus::Forbidden => 403,
            NanoServiceErrorStatus::Unknown => 500,
            NanoServiceErrorStatus::BadRequest => 400,
            NanoServiceErrorStatus::Conflict => 409,
            NanoServiceErrorStatus::Unauthorized => 401,
            NanoServiceErrorStatus::WreqRequestError => 429,
        }
    }

    /// Short constant name for structured logs.
    pub fn name(&self) -> &'static str {
        match self {
            NanoServiceErrorStatus::NotFound => "NotFound",
            NanoServiceErrorStatus::Forbidden => "Forbidden",
            NanoServiceErrorStatus::Unknown => "Unknown",
            NanoServiceErrorStatus::BadRequest => "BadRequest",
            NanoServiceErrorStatus::Conflict => "Conflict",
            NanoServiceErrorStatus::Unauthorized => "Unauthorized",
            NanoServiceErrorStatus::WreqRequestError => "WreqRequestError",
        }
    }
}

/// The custom error that Actix web automatically converts to a HTTP response.
///
/// # Fields
/// * `message` - The message of the error.
/// * `status` - The status of the error.
#[derive(Serialize, Deserialize, Debug, Error)]
pub struct NanoServiceError {
    pub message: String,
    pub status: NanoServiceErrorStatus,
}

impl NanoServiceError {
    /// Constructs a new error.
    ///
    /// # Arguments
    /// * `message` - The message of the error.
    /// * `status` - The status of the error.
    ///
    /// # Returns
    /// * `CustomError` - The new error.
    pub fn new(message: impl Into<String>, status: NanoServiceErrorStatus) -> NanoServiceError {
        NanoServiceError {
            message: message.into(),
            status,
        }
    }

    /// Log this error with structured fields and return a reference for easy chaining.
    ///
    /// Fields -
    /// - `error_code`   - numeric (e.g. 404)
    /// - `error_status` - short variant name (e.g. "NotFound")
    /// - `error_text`   - the human message you set when creating the error
    ///
    /// Works only if a `tracing` subscriber is installed - otherwise this is a no-op.
    pub fn log(&self) -> &Self {
        tracing::error!(
            error_code = self.status.code(),
            error_status = self.status.name(),
            error_text = %self.message,
            "NanoServiceError"
        );
        self
    }
}

impl fmt::Display for NanoServiceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.message)
    }
}

impl From<NanoServiceError> for u32 {
    fn from(value: NanoServiceError) -> Self {
        let outcome = match value.status {
            NanoServiceErrorStatus::NotFound => 404,
            NanoServiceErrorStatus::Forbidden => 403,
            NanoServiceErrorStatus::Unknown => 500,
            NanoServiceErrorStatus::BadRequest => 400,
            NanoServiceErrorStatus::Conflict => 409,
            NanoServiceErrorStatus::Unauthorized => 401,
            NanoServiceErrorStatus::WreqRequestError => 429,
        };
        outcome as u32
    }
}

impl From<wreq::Error> for NanoServiceError {
    fn from(e: wreq::Error) -> Self {
        let wreq_status = e.status();
        let safe_wreq  = format!("{}", e.without_url());

        // Do NOT include .url() to avoid leaking secrets; rely on category + display.
        // Prefer status mapping if present; otherwise case on kind.
        if let Some(code) = wreq_status {
            let st = NanoServiceErrorStatus::WreqRequestError;
            return NanoServiceError::new(format!("Wreq error code - {code}, Wreq Error - {safe_wreq}"), st);
        }
        
        NanoServiceError::new(
            format!("Wreq Status - {:?}, Wreq Error - {safe_wreq}", wreq_status), 
            NanoServiceErrorStatus::WreqRequestError
        )
    }
}

#[macro_export]
macro_rules! safe_eject {
    ($e:expr, $err_status:expr) => {
        $e.map_err(|x| NanoServiceError::new(
            x.to_string(), 
            $err_status
        ))
    };
    ($e:expr, $err_status:expr, $message_context:expr) => {
        $e.map_err(|x| NanoServiceError::new(
                format!("{}: {}", $message_context, x.to_string()),
                $err_status
            )
        )
    };
}
