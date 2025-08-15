class SchemaValidationError(Exception):
    """
    The SchemaValidationError. This error just encompasses all validation or other errors which 
    occur when 
    """
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


