import unittest
from typing import Dict, Any, Optional
from uuid import UUID

from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.error_handling.logging.response_types.script_status_response import (
    ScriptStatus,
    ScriptStatusResponse,
)


class TestScriptStatusFromStr(unittest.TestCase):
    def test_from_str_accepts_casing_and_whitespace(self):
        cases = {
            "pending": ScriptStatus.PENDING,
            " Pending ": ScriptStatus.PENDING,
            "PENDING": ScriptStatus.PENDING,
            "failure": ScriptStatus.FAILURE,
            " Failure ": ScriptStatus.FAILURE,
            "FAILURE": ScriptStatus.FAILURE,
            "success": ScriptStatus.SUCCESS,
            " Success ": ScriptStatus.SUCCESS,
            "SUCCESS": ScriptStatus.SUCCESS,
        }
        for s, expected in cases.items():
            with self.subTest(s=s):
                self.assertEqual(ScriptStatus.from_str(s), expected)

    def test_from_str_raises_on_non_string(self):
        with self.assertRaises(ValueError) as cm:
            ScriptStatus.from_str(123)  # type: ignore[arg-type]
        self.assertIn("expects str, got int", str(cm.exception))

    def test_from_str_raises_on_unknown_value(self):
        with self.assertRaises(ValueError) as cm:
            ScriptStatus.from_str("totally-unknown")
        self.assertIn("Unknown ScriptStatus value", str(cm.exception))


class TestScriptStatusResponse(unittest.TestCase):
    def setUp(self):
        # Use the new enum members
        self.script_type = BrowserScriptTypes.KAMELEO_VGG_CHECKOUT.value  # string
        self.headless = HeadlessBrowserType.KAMELEO                       # enum
        self.script_uuid = "script-123"
        self.retry_number = 2
        self.profile_uuid = "prof-123"
        self.profile_name = "MYPROFILE"
        self.email = "user@example.com"
        self.extra = {"foo": "bar"}

    def test_init_sets_attributes_to_none(self):
        ssr = ScriptStatusResponse()
        self.assertIsNone(ssr.current_status)
        self.assertIsNone(ssr.script_type)
        self.assertIsNone(ssr.headless_browser_type)
        self.assertIsNone(ssr.script_uuid)
        self.assertIsNone(ssr.retry_number)
        self.assertIsNone(ssr.profile_uuid)
        self.assertIsNone(ssr.profile_name)
        self.assertIsNone(ssr.email)
        self.assertIsNone(ssr.extra)

    def test_wipe_self_resets_attributes(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.SUCCESS
        ssr.script_type = self.script_type                      # string
        ssr.headless_browser_type = self.headless               # enum
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email
        ssr.extra = self.extra

        ssr.wipe_self()

        self.assertIsNone(ssr.current_status)
        self.assertIsNone(ssr.script_type)
        self.assertIsNone(ssr.headless_browser_type)
        self.assertIsNone(ssr.script_uuid)
        self.assertIsNone(ssr.retry_number)
        self.assertIsNone(ssr.profile_uuid)
        self.assertIsNone(ssr.profile_name)
        self.assertIsNone(ssr.email)
        self.assertIsNone(ssr.extra)

    def test_to_json_raises_on_missing_required(self):
        ssr = ScriptStatusResponse()

        with self.assertRaises(BrowserScriptError) as cm:
            ssr.to_json()
        self.assertIn("requires required fields to be set", str(cm.exception))

        # Missing email
        ssr.current_status = ScriptStatus.PENDING
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        with self.assertRaises(BrowserScriptError):
            ssr.to_json()

        # Missing current_status
        ssr = ScriptStatusResponse()
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email
        with self.assertRaises(BrowserScriptError):
            ssr.to_json()

        # Missing headless_browser_type
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.PENDING
        ssr.script_type = self.script_type
        ssr.script_uuid = self.script_uuid
        ssr.profile_uuid = self.profile_uuid
        ssr.email = self.email
        with self.assertRaises(BrowserScriptError):
            ssr.to_json()

        # Missing script_type
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.PENDING
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.profile_uuid = self.profile_uuid
        ssr.email = self.email
        with self.assertRaises(BrowserScriptError):
            ssr.to_json()

    def test_to_json_success_full_fields(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.SUCCESS
        ssr.script_type = self.script_type                    # string
        ssr.headless_browser_type = self.headless             # enum
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email
        ssr.extra = self.extra

        out = ssr.to_json()

        self.assertEqual(out["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(out["script_type"], self.script_type)                     # string passthrough
        self.assertEqual(out["headless_browser_type"], self.headless.value)        # serialized to .value
        self.assertEqual(out["script_uuid"], self.script_uuid)
        self.assertEqual(out["retry_number"], self.retry_number)
        self.assertEqual(out["profile_uuid"], self.profile_uuid)
        self.assertEqual(out["profile_name"], self.profile_name)
        self.assertEqual(out["email"], self.email)
        self.assertEqual(out["extra"], self.extra)

    def test_to_json_handles_missing_optionals(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.PENDING
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        # retry_number omitted on purpose
        ssr.profile_uuid = self.profile_uuid
        # profile_name omitted on purpose
        ssr.email = self.email

        out = ssr.to_json()

        self.assertEqual(out["current_status"], ScriptStatus.PENDING.value)
        self.assertEqual(out["script_type"], self.script_type)
        self.assertEqual(out["headless_browser_type"], self.headless.value)
        self.assertEqual(out["script_uuid"], self.script_uuid)
        self.assertIsNone(out["retry_number"])
        self.assertEqual(out["profile_uuid"], self.profile_uuid)
        self.assertIsNone(out["profile_name"])
        self.assertEqual(out["email"], self.email)
        self.assertIsNone(out["extra"])

    def test_to_json_for_each_enum_value(self):
        for status in (ScriptStatus.PENDING, ScriptStatus.FAILURE, ScriptStatus.SUCCESS):
            with self.subTest(status=status):
                ssr = ScriptStatusResponse()
                ssr.current_status = status
                ssr.script_type = self.script_type
                ssr.headless_browser_type = self.headless
                ssr.script_uuid = self.script_uuid
                ssr.profile_uuid = self.profile_uuid
                ssr.email = self.email

                out = ssr.to_json()
                self.assertEqual(out["current_status"], status.value)
                self.assertEqual(out["script_type"], self.script_type)
                self.assertEqual(out["headless_browser_type"], self.headless.value)

    def test_create_response_merges_extra(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.SUCCESS
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email

        extra = {"bar": "baz"}
        ctx = ssr._create_response(extra)

        self.assertEqual(ctx["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(ctx["script_type"], self.script_type)
        self.assertEqual(ctx["headless_browser_type"], self.headless.value)
        self.assertEqual(ctx["script_uuid"], self.script_uuid)
        self.assertEqual(ctx["retry_number"], self.retry_number)
        self.assertEqual(ctx["profile_uuid"], self.profile_uuid)
        self.assertEqual(ctx["profile_name"], self.profile_name)
        self.assertEqual(ctx["email"], self.email)
        self.assertEqual(ctx["extra"], extra)
        self.assertEqual(ssr.extra, extra)

    def test_create_response_with_no_extra(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.SUCCESS
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email

        ctx = ssr._create_response(None)

        self.assertEqual(ctx["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(ctx["script_type"], self.script_type)
        self.assertEqual(ctx["headless_browser_type"], self.headless.value)
        self.assertEqual(ctx["script_uuid"], self.script_uuid)
        self.assertEqual(ctx["retry_number"], self.retry_number)
        self.assertEqual(ctx["profile_uuid"], self.profile_uuid)
        self.assertEqual(ctx["profile_name"], self.profile_name)
        self.assertEqual(ctx["email"], self.email)
        self.assertIsNone(ctx["extra"])
        self.assertIsNone(ssr.extra)

    def test_log_success(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.SUCCESS
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email

        message = "Success message"
        additional_extra = {"component": "scripts"}  # arbitrary, becomes payload["extra"]

        with self.assertLogs("browser.script_status_response", level="INFO") as cm:
            ssr.log_success(message, **additional_extra)

        self.assertEqual(len(cm.records), 1)
        record = cm.records[0]
        self.assertEqual(record.msg, message)
        self.assertEqual(record.levelname, "INFO")
        self.assertEqual(record.current_status, ScriptStatus.SUCCESS.value)
        self.assertEqual(record.script_type, self.script_type)
        self.assertEqual(record.headless_browser_type, self.headless.value)  # string in log payload
        self.assertEqual(record.script_uuid, self.script_uuid)
        self.assertEqual(record.retry_number, self.retry_number)
        self.assertEqual(record.profile_uuid, self.profile_uuid)
        self.assertEqual(record.profile_name, self.profile_name)
        self.assertEqual(record.email, self.email)
        self.assertEqual(record.extra, additional_extra)

    def test_log_failure(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.FAILURE
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email

        message = "Failure message"
        additional_extra = {"reason": "test failed"}

        with self.assertLogs("browser.script_status_response", level="ERROR") as cm:
            ssr.log_failure(message, **additional_extra)

        self.assertEqual(len(cm.records), 1)
        record = cm.records[0]
        self.assertEqual(record.msg, message)
        self.assertEqual(record.levelname, "ERROR")
        self.assertIsNone(record.exc_info)
        self.assertEqual(record.current_status, ScriptStatus.FAILURE.value)
        self.assertEqual(record.script_type, self.script_type)
        self.assertEqual(record.headless_browser_type, self.headless.value)
        self.assertEqual(record.script_uuid, self.script_uuid)
        self.assertEqual(record.retry_number, self.retry_number)
        self.assertEqual(record.profile_uuid, self.profile_uuid)
        self.assertEqual(record.profile_name, self.profile_name)
        self.assertEqual(record.email, self.email)
        self.assertEqual(record.extra, additional_extra)

    def test_log_exception(self):
        ssr = ScriptStatusResponse()
        ssr.current_status = ScriptStatus.FAILURE
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        ssr.email = self.email

        message = "Exception message"
        additional_extra = {"cause": "test error"}

        with self.assertLogs("browser.script_status_response", level="ERROR") as cm:
            try:
                raise ValueError("Test error")
            except Exception:
                ssr.log_exception(message, **additional_extra)

        self.assertEqual(len(cm.records), 1)
        record = cm.records[0]
        self.assertEqual(record.msg, message)
        self.assertEqual(record.levelname, "ERROR")
        self.assertIsNotNone(record.exc_info)
        self.assertEqual(record.exc_info[0], ValueError)
        self.assertEqual(str(record.exc_info[1]), "Test error")
        self.assertEqual(record.current_status, ScriptStatus.FAILURE.value)
        self.assertEqual(record.script_type, self.script_type)
        self.assertEqual(record.headless_browser_type, self.headless.value)
        self.assertEqual(record.script_uuid, self.script_uuid)
        self.assertEqual(record.retry_number, self.retry_number)
        self.assertEqual(record.profile_uuid, self.profile_uuid)
        self.assertEqual(record.profile_name, self.profile_name)
        self.assertEqual(record.email, self.email)
        self.assertEqual(record.extra, additional_extra)

    def test_log_methods_raise_on_missing_required(self):
        ssr = ScriptStatusResponse()

        with self.assertRaises(BrowserScriptError):
            ssr.log_success("msg")
        with self.assertRaises(BrowserScriptError):
            ssr.log_failure("msg")
        with self.assertRaises(BrowserScriptError):
            try:
                raise ValueError("test")
            except Exception:
                ssr.log_exception("msg")

        # Set some but miss email
        ssr.current_status = ScriptStatus.SUCCESS
        ssr.script_type = self.script_type
        ssr.headless_browser_type = self.headless
        ssr.script_uuid = self.script_uuid
        ssr.retry_number = self.retry_number
        ssr.profile_uuid = self.profile_uuid
        ssr.profile_name = self.profile_name
        with self.assertRaises(BrowserScriptError):
            ssr.log_success("msg")


if __name__ == "__main__":
    unittest.main()
