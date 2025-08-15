import unittest
import logging
import io
import sys
import json
from unittest.mock import patch

from error_handling.logging.json_formatter import JsonFormatter
from error_handling.logging.logging_config import setup_logger


class TestLoggingConfig(unittest.TestCase):

    def setUp(self):
        # Ensure fresh logger each time by removing from manager dict
        logging.Logger.manager.loggerDict.pop("test.logger", None)

    def test_returns_logger_instance(self):
        logger = setup_logger("test.logger")
        self.assertIsInstance(logger, logging.Logger)

    def test_sets_level(self):
        logger = setup_logger("test.logger", level="DEBUG")
        self.assertEqual(logger.level, logging.DEBUG)

    def test_attaches_json_formatter(self):
        logger = setup_logger("test.logger")
        self.assertEqual(len(logger.handlers), 1)
        handler = logger.handlers[0]
        self.assertIsInstance(handler.formatter, JsonFormatter)

    def test_idempotent_no_duplicate_handlers(self):
        logger1 = setup_logger("test.logger")
        logger2 = setup_logger("test.logger")
        self.assertIs(logger1, logger2)
        self.assertEqual(len(logger1.handlers), 1)

    def test_propagation_disabled(self):
        logger = setup_logger("test.logger")
        self.assertFalse(logger.propagate)

    def test_emits_valid_json_to_stdout(self):
        # Patch sys.stdout to capture log output
        buffer = io.StringIO()
        with patch.object(sys, "stdout", buffer):
            logger = setup_logger("test.logger")
            logger.info("hello world", extra={"task_id": "abc123"})

        output = buffer.getvalue().strip()
        self.assertTrue(output, "Expected non-empty log output")

        # Validate it's valid JSON
        parsed = json.loads(output)
        self.assertEqual(parsed["msg"], "hello world")
        self.assertEqual(parsed["level"], "INFO")
        self.assertEqual(parsed["context"]["task_id"], "abc123")
        self.assertIn("timestamp", parsed)


if __name__ == "__main__":
    unittest.main()

