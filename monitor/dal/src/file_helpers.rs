use serde::{de::DeserializeOwned, Serialize};
use std::collections::HashMap;
use std::env;
use std::fs::{OpenOptions, File};
use std::io::{Read, Write};
use kernel::utils::errors::{
    NanoServiceError,
    NanoServiceErrorStatus,
};
use kernel::safe_eject;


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
