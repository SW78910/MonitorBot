use kernel::utils::errors::NanoServiceError;
use kernel::extracted_info::{
    ExtractedMonitorInfo
};

/// Descriptor for CPU interactions.
pub struct CpuDescriptor;

// ===== HTML TRAIT DEFINITIONS =====

/// Extract monitor info from html
pub trait ExtractMonitorInfoVgg {
    fn extract_monitor_info_vgg(
        html: &str,
    ) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError>;
}