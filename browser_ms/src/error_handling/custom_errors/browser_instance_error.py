class BrowserInstanceError(Exception):
    """
    The BrowserInstanceError. This encapsulates all errors to do with 
    camoufox browser instances running.
    """
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


