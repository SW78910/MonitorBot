from functools import wraps
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.error_handling.logging.core_logging.logging_config import setup_logger
from src.config import LOG_LEVEL


log = setup_logger("api.endpoint_wrapper", LOG_LEVEL)

def handle_server_errors(f):
    """
    Decorator that wraps a function to handle server errors.

    This decorator catches specific exceptions raised during the execution
    of the decorated function and returns a JSON response with an error message.
    It handles ValueError, KeyError, and any general Exception, each with an
    appropriate error message and HTTP status code.

    - If a ValueError occurs, it returns a "Bad Request" error with a 500 status code.
    - If a KeyError occurs, it returns a "KeyError" message with a 500 status code.
    - For any other Exception, it returns an "Internal Server Error" message with a 500 status code.

    This decorator is intended for use with functions that may encounter
    these errors in a server environment.
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        try:
            return f(*args, **kwargs)

        except BrowserClientError as e:
            log.exception(f"BrowserClientError - {str(e)}")
            return {"Error": "BrowserClientError", "Message": str(e)}, 400

        except BrowserScriptError as e:
            log.exception(f"BrowserScriptError - {str(e)}")
            return {"Error": "BrowserScriptError", "Message": str(e)}, 400

        except SchemaValidationError as e:
            log.exception(f"SchemaValidationError - {str(e)}")
            return {"Error": "SchemaValidationError", "Message": str(e)}, 400

        except Exception as e:
            log.exception(f"Error - {str(e)}")
            return {"Error": "Internal Server Error", "Message": str(e)}, 500
            
    return wrapper

