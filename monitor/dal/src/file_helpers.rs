use serde::{de::DeserializeOwned};
use std::collections::HashMap;
use std::fs::OpenOptions;
use std::io::Read;
use kernel::utils::errors::{
    NanoServiceError,
    NanoServiceErrorStatus,
};
use kernel::safe_eject;


/// This is a helper method which loads from a JSON file.
/// We don't unittest it directly, we just test it through the unittests on our snapshot file.
pub fn load_json<T: DeserializeOwned>(file_path: String) -> Result<HashMap<String, T>, NanoServiceError> {
    let mut contents = String::new();
    let path_for_err = file_path.clone();

    let mut file_handle = safe_eject!(OpenOptions::new()
        .read(true)
        .write(true)
        .create(true)
        .open(file_path),
        NanoServiceErrorStatus::Unknown,
        format!("Error fetching handle for {}", path_for_err)
    )?;

    safe_eject!(
        file_handle.read_to_string(&mut contents), 
        NanoServiceErrorStatus::Unknown,
        format!("Error loading JSON file with handle - {}", path_for_err)
    )?;

    let result: HashMap<String, T> = safe_eject!(
        serde_json::from_str(&contents), 
        NanoServiceErrorStatus::Unknown,
        format!("Error parsing JSON file with handle - {}", path_for_err)
    )?;

    Ok(result)
}
