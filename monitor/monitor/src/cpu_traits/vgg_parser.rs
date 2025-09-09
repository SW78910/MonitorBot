use kernel::extracted_info::ExtractedMonitorInfo;
use kernel::utils::errors::NanoServiceError;
use cpu_tx::cpu_transaction;
use crate::html_parser::vgg_monitor_parser::stock_extraction::extract_first_four_from_index_json;
use crate::html_parser::vgg_monitor_parser::html_extraction::extract_index_data_json;
use crate::cpu_traits::trait_definitions::{
    CpuDescriptor,
    ExtractMonitorInfoVgg,
};


/// Our trait impl for extracting monitor info for VGG.
/// Returns the vector of extrated monitor info for our first 4 items of stock.
/// Item at index = 0 is the lowest priced stock - preserves order.
#[cpu_transaction(CpuDescriptor, ExtractMonitorInfoVgg)]
fn extract_monitor_info_vgg(
    html: &str,
) -> Result<Vec<ExtractedMonitorInfo>, NanoServiceError> {
    let json = extract_index_data_json(html)?;
    extract_first_four_from_index_json(&json)
}

