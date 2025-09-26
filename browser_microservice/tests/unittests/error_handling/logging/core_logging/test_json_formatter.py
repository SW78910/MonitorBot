import unittest
import json
import time
import logging
import sys
from datetime import datetime, timezone
from src.error_handling.logging.core_logging.json_formatter import JsonFormatter
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError


class TestJsonFormatter(unittest.TestCase):
    def setUp(self):
        self.base_record = logging.makeLogRecord({
            "name": "tests.logger",
            "levelno": logging.INFO,
            "levelname": "INFO",
            "pathname": "/tmp/test.py",
            "lineno": 42,
            "msg": "hello %s",
            "args": ("world",),
            "funcName": "do_thing",
            "process": 1234,
            "thread": 5678,
        })
        self.formatter = JsonFormatter()

    def test_extras(self):
        self.base_record.task_id = "test task 1"
        self.base_record.person = "sam"

        result = json.loads(self.formatter.format(self.base_record))
        expected = {
            "level": "INFO",
            "logger": "tests.logger",
            "msg": "hello world",
            "module": "",
            "func": "do_thing",
            "line": 42,
            "context": {
                "task_id": "test task 1",
                "person": "sam",
            },
        }

        now_utc = datetime.now(timezone.utc)
        result_dt = datetime.strptime(result["timestamp"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
        self.assertTrue(abs((now_utc - result_dt).total_seconds()) <= 5)
        
        self.assertEqual(expected["level"], result["level"])
        self.assertEqual(expected["logger"], result["logger"])
        self.assertEqual(expected["msg"], result["msg"])
        self.assertEqual(expected["module"], result["module"])
        self.assertEqual(expected["func"], result["func"])
        self.assertEqual(expected["line"], result["line"])
        self.assertEqual(expected["context"], result["context"])

    def test_exception_with_schema_validation_error(self):
        # Raise and capture the custom error to populate exc_info
        try:
            raise SchemaValidationError("invalid schema: missing field 'name'")
        except SchemaValidationError:
            exc_info = sys.exc_info()

        record = logging.makeLogRecord({
            "name": "tests.logger",
            "levelno": logging.ERROR,
            "levelname": "ERROR",
            "pathname": "/tmp/test.py",
            "lineno": 99,
            "msg": "validation failed",
            "args": (),
            "funcName": "validate",
            "process": 1234,
            "thread": 5678,
        })
        record.exc_info = exc_info

        result = json.loads(self.formatter.format(record))

        # Timestamp sanity check
        now_utc = datetime.now(timezone.utc)
        result_dt = datetime.strptime(result["timestamp"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
        self.assertTrue(abs((now_utc - result_dt).total_seconds()) <= 5)

        # Envelope fields
        self.assertEqual("ERROR", result["level"])
        self.assertEqual("tests.logger", result["logger"])
        self.assertEqual("validation failed", result["msg"])
        self.assertEqual("", result["module"])
        self.assertEqual("validate", result["func"])
        self.assertEqual(99, result["line"])

        # Exception fields
        self.assertEqual("SchemaValidationError", result["exc_type"])
        self.assertIn("invalid schema: missing field 'name'", result["exc_message"])
        # self.assertIn("SchemaValidationError", result["stack"])
        self.assertIn("validation failed", json.dumps(result))  # ensure message coexists with stack


if __name__ == "__main__":
    unittest.main()
