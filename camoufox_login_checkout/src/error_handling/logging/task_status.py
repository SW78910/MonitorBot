from enum import Enum
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError
from schemas.config_schema import Task, CamoufoxConfig
from schemas.browser_script_types import BrowserScriptTypes
from typing import Dict, Any


class TaskStatus(Enum):
    """
    These are the different status's for a given browser task.
    """
    PENDING = "pending"
    FAILURE = "failure"
    SUCCESS = "success"

    @classmethod
    def from_str(cls, value: str) -> "TaskStatus":
        """
        Convert a string to a TaskStatus enum member.
        """
        if not isinstance(value, str):
            raise BrowserInstanceError(
                f"When creating TaskStatus enum expected string, got {type(value).__name__}"
            )

        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member

        raise BrowserInstanceError(f"Unknown TaskStatus value - {value}")


class BrowserTaskStatus:
    """
    This class is responsible for indicating the status of a finished browser task.
    """
    def __init__(
        self, 
        current_status: TaskStatus,
        camoufox_config: CamoufoxConfig,
        task_config: Task,
        retry_number: int,
        task_number: int,
        script_type: BrowserScriptTypes
    ) -> None:
        """
        Constructor method for the class.
        """
        self.current_status = current_status
        self.camoufox_config = camoufox_config
        self.task_config = task_config
        self.retry_number = retry_number
        self.task_number = task_number
        self.script_type = script_type
    
    def to_json(self) -> Dict[str, Any]:
        """
        Builds the correct json for this task for a given status, to be used in logging.
        """
        # build name safely (handles None)
        first = self.task_config.first_name or ""
        last = self.task_config.last_name or ""
        task_name = f"{first} {last}".strip() or None

        # enum to string
        script_type_str = self.script_type.value  

        return {
            "status": self.current_status.value,
            "task_email": self.task_config.email,
            "task_name": task_name,
            "proxy": self.task_config.proxy,
            "url": self.task_config.url,
            "ticket_quantity": self.task_config.ticket_quantity,
            "retry_number": self.retry_number,
            "task_number": self.task_number,
            "camoufox_config": str(self.camoufox_config),  
            "script_type": script_type_str,
        }


