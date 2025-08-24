class EnvVarError(Exception):
    """Raised when a required environment variable is missing or invalid."""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
