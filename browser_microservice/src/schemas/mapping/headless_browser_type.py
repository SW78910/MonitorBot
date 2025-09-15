class HeadlessBrowserType(Enum):
    """
    Possible states of ScriptStatusResponse.
    """
    KAMELEO = "KAMELEO"
    MULTILOGIN = "MULTILOGIN"

    @classmethod
    def from_str(cls, value: str) -> "HeadlessBrowserType":
        if not isinstance(value, str):
            raise ValueError(f"HeadlessBrowserType expects str, got {type(value).__name__}")
        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError(f"Unknown HeadlessBrowserType value - {value}")
