import os
from typing import Optional, Type, Callable
from error_handling.custom_errors.env_var_error import EnvVarError

def get_env(name: str, *, default: Optional[str] = None, required: bool = False, transform: Optional[Callable[[str], str]] = None) -> str:
    """
    Fetch an environment variable or raise EnvVarError if required and missing.
    Optionally transform the value (e.g., int casting or stripping).
    """
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise EnvVarError(f"Missing required environment variable: {name}")
    if value is None:
        return value
    return transform(value) if transform else value

def get_kameleo_endpoint() -> str:
    return get_env("KAMELEO_ENDPOINT", default="http://localhost:5050", required=False)

def get_kameleo_port() -> int:
    val = get_env("KAMELEO_PORT", default="5050")
    try:
        return int(val)
    except Exception as e:
        raise EnvVarError(f"KAMELEO_PORT must be integer, got {val!r}") from e

def get_profile_prefix() -> str:
    return get_env("APP_PROFILE_PREFIX", default="APP", required=False)

def get_node_bin() -> str:
    return get_env("NODE_BIN", default="node", required=False)

def get_scripts_dir() -> str:
    return get_env("SCRIPTS_DIR", default="./scripts", required=False)
