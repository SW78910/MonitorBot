from __future__ import annotations

import re
import datetime as dt
from typing import List, Optional, Literal

from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from pydantic import BaseModel, Field, EmailStr, HttpUrl, SecretStr, ConfigDict, field_validator
from schemas.config.utils import _luhn_ok, _validate_exp_date, _validate_proxy_format
from schemas.config.browser_script_types import BrowserScriptTypes


class BaseModelSchema(BaseModel):
    """
    Base schema from which all other schemas inherit.
    Mirrors structure & behavior of your other repo.
    """

    class Config:
        from_attributes = True
        extra = "forbid"

    def validate_datetime_fields(self) -> "BaseModelSchema":
        """
        Ensure any datetime fields are timezone-aware UTC.
        (Present for parity with your other repo; not used by these models.)
        """
        for name, value in self.__dict__.items():
            if isinstance(value, dt.datetime):
                if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
                    raise SchemaValidationError(f"Field '{name}' must be timezone-aware")
                if value.utcoffset() != dt.timedelta(0):
                    raise SchemaValidationError(f"Field '{name}' must be in UTC")
        return self


# ============================== Schemas ==============================


class CamoufoxConfig(BaseModelSchema):
    """Settings for the Camoufox browser layer."""
    headless: bool | Literal["virtual"] = Field(description="True/False or the string 'virtual' (for XVFB headless mode).")
    humanize: bool
    disable_coop: bool
    block_images: bool
    navigation_timeout_ms: int = Field(30_000, ge=0)

    @field_validator("headless", mode="before")
    @classmethod
    def _coerce_headless(cls, v):
        # Accept bools as-is
        if isinstance(v, bool):
            return v
        # Accept "virtual"
        if isinstance(v, str) and v.strip().lower() == "virtual":
            return "virtual"

        raise SchemaValidationError("headless must be a boolean or 'virtual'")


class Task(BaseModelSchema):
    """Single task entry defining user & payment details."""

    email: EmailStr
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    phone_number: str
    card_number: SecretStr
    exp_date: str
    cvv: SecretStr
    proxy: str
    url: HttpUrl
    ticket_quantity: int = Field(ge=1)

    # -------- Field-level validators (simple, fast) --------

    @field_validator("first_name", "last_name", "phone_number", "exp_date", "proxy")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()

    @field_validator("phone_number")
    @classmethod
    def _phone_uk(cls, v: str) -> str:
        """
        UK phone numbers in E.164 format:
        - Must start with '+44'
        - Must be followed by 9 or 10 digits (so total length 12–13)
        - No spaces or dashes
        """
        if not re.fullmatch(r"\+44\d{9,10}", v):
            raise SchemaValidationError(
                "must be a UK phone number in +44 format, e.g., +447123456789"
            )
        return v

    @field_validator("card_number")
    @classmethod
    def _card_luhn(cls, v: SecretStr) -> SecretStr:
        raw = v.get_secret_value().replace(" ", "")
        if not raw.isdigit():
            raise SchemaValidationError("card number must contain only digits")
        if not _luhn_ok(raw):
            raise SchemaValidationError("failed Luhn check")
        return v

    @field_validator("cvv")
    @classmethod
    def _cvv_uk(cls, v: SecretStr) -> SecretStr:
        """
        UK-issued cards always have a 3-digit CVV.
        """
        raw = v.get_secret_value().strip()
        if not re.fullmatch(r"\d{3}", raw):
            raise SchemaValidationError("must be exactly 3 digits for UK cards")
        return v

    @field_validator("exp_date")
    @classmethod
    def _exp_valid(cls, v: str) -> str:
        _validate_exp_date(v)
        return v

    @field_validator("proxy")
    @classmethod
    def _proxy_valid(cls, v: str) -> str:
        _validate_proxy_format(v)
        return v


class TaskConfig(BaseModelSchema):
    """Collection of tasks to execute."""

    tasks: List[Task] = Field(..., min_length=1) 


class CoreConfig(BaseModelSchema):
    """Core runtime configuration."""

    retries_per_task: int = Field(0, ge=0)
    script_type: BrowserScriptTypes = Field(..., description="Type of browser script to run.")

    @field_validator("script_type", mode="before")
    @classmethod
    def _coerce_script_type(cls, v):
        """
        Convert a string into a BrowserScriptTypes enum before model validation.
        Accepts enum members directly or case-insensitive strings with hyphen/underscore normalization.
        """
        if isinstance(v, BrowserScriptTypes):
            return v
        if isinstance(v, str):
            return BrowserScriptTypes.from_str(v)

        raise ValueError(f"Invalid script_type: {v!r}")


class ConfigSchema(BaseModelSchema):
    """
    Top-level configuration model mirroring the YAML:

    camoufox_config: {...}
    task_config: { tasks: [...] }
    core_config: {...}
    """

    camoufox_config: CamoufoxConfig
    task_config: TaskConfig
    core_config: CoreConfig

