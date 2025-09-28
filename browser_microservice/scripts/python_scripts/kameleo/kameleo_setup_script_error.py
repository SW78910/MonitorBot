class KameleoSetupScriptError(Exception):
    """
    The KameleoSetupScriptError. This encapsulates all errors to do with 
    errors in the kameleo setup script.
    """
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


