import yaml
from pathlib import Path
from pydantic import ValidationError
from schemas.config.config_schema import ConfigSchema  
from error_handling.custom_errors.schema_validation_error import SchemaValidationError


def load_config_from_yaml(path: str | Path) -> ConfigSchema:
    """
    Load a YAML config file into a validated Pydantic model.
    """
    path = Path(path)

    if not path.exists():
        raise SchemaValidationError(f"ConfigSchema yaml file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise SchemaValidationError(f"Error parsing YAML file {path}: {e}")

    try:
        return ConfigSchema.model_validate(data)
    except ValidationError as e:
        raise SchemaValidationError(f"ConfigSchema validation failed: {e}") from e
