import unittest
from enum import Enum
from typing import Dict, Any, Optional
from src.error_handling.custom_errors.browser_client_error import BrowserClientError
from src.error_handling.logging.response_types.client_status_response import ClientState, ClientStatusResponse 


class TestClientStatusResponse(unittest.TestCase):
    def setUp(self):
        self.action = "create_profile"
        self.profile_uuid = "prof-123"
        self.profile_name = "MYPROFILE"
        self.extra = {"foo": "bar"}

    def test_init_sets_attributes_to_none(self):
        csr = ClientStatusResponse()
        self.assertIsNone(csr.current_status)
        self.assertIsNone(csr.action)
        self.assertIsNone(csr.profile_uuid)
        self.assertIsNone(csr.profile_name)
        self.assertIsNone(csr.extra)

    def test_wipe_self_resets_attributes(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.SUCCESS
        csr.action = self.action
        csr.profile_uuid = self.profile_uuid
        csr.profile_name = self.profile_name
        csr.extra = self.extra

        csr.wipe_self()

        self.assertIsNone(csr.current_status)
        self.assertIsNone(csr.action)
        self.assertIsNone(csr.profile_uuid)
        self.assertIsNone(csr.profile_name)
        self.assertIsNone(csr.extra)

    def test_to_json_raises_on_missing_required(self):
        csr = ClientStatusResponse()

        with self.assertRaises(BrowserClientError) as cm:
            csr.to_json()
        self.assertIn("requires current_status, action, profile_uuid, profile_name to be set", str(cm.exception))

        # Missing current_status
        csr.action = self.action
        with self.assertRaises(BrowserClientError) as cm:
            csr.to_json()
        self.assertIn("requires current_status, action, profile_uuid, profile_name to be set", str(cm.exception))

        # Missing action
        csr = ClientStatusResponse()
        csr.current_status = ClientState.PENDING
        with self.assertRaises(BrowserClientError) as cm:
            csr.to_json()
        self.assertIn("requires current_status, action, profile_uuid, profile_name to be set", str(cm.exception))

    def test_to_json_success_full_fields(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.SUCCESS
        csr.action = self.action
        csr.profile_uuid = self.profile_uuid
        csr.profile_name = self.profile_name
        csr.extra = self.extra

        out = csr.to_json()

        self.assertEqual(out["current_status"], ClientState.SUCCESS.value)
        self.assertEqual(out["action"], self.action)
        self.assertEqual(out["profile_uuid"], self.profile_uuid)
        self.assertEqual(out["profile_name"], self.profile_name)
        self.assertEqual(out["extra"], self.extra)

    def test_to_json_handles_missing_optionals(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.PENDING
        csr.action = self.action

        out = csr.to_json()

        self.assertEqual(out["current_status"], ClientState.PENDING.value)
        self.assertEqual(out["action"], self.action)
        self.assertIsNone(out["profile_uuid"])
        self.assertIsNone(out["profile_name"])
        self.assertIsNone(out["extra"])

    def test_to_json_for_each_enum_value(self):
        for status in (ClientState.PENDING, ClientState.FAILURE, ClientState.SUCCESS):
            with self.subTest(status=status):
                csr = ClientStatusResponse()
                csr.current_status = status
                csr.action = self.action

                out = csr.to_json()
                self.assertEqual(out["current_status"], status.value)
                self.assertEqual(out["action"], self.action)

    def test_create_response_merges_extra(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.SUCCESS
        csr.action = self.action
        csr.profile_uuid = self.profile_uuid
        csr.profile_name = self.profile_name

        extra = {"bar": "baz"}
        # _create_response expects a dict containing key "extra"
        ctx = csr._create_response({"extra": extra})

        self.assertEqual(ctx["current_status"], ClientState.SUCCESS.value)
        self.assertEqual(ctx["action"], self.action)
        self.assertEqual(ctx["profile_uuid"], self.profile_uuid)
        self.assertEqual(ctx["profile_name"], self.profile_name)
        self.assertEqual(ctx["extra"], extra)
        self.assertEqual(csr.extra, extra)  

    def test_create_response_with_no_extra(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.SUCCESS
        csr.action = self.action

        ctx = csr._create_response(None)

        self.assertEqual(ctx["current_status"], ClientState.SUCCESS.value)
        self.assertEqual(ctx["action"], self.action)
        self.assertIsNone(ctx["extra"])
        self.assertIsNone(csr.extra)

    def test_log_success(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.SUCCESS
        csr.action = self.action
        csr.profile_uuid = self.profile_uuid
        csr.profile_name = self.profile_name

        message = "Success message"
        additional_extra = {"component": "profiles"}

        with self.assertLogs('browser.client_status_response', level='INFO') as cm:
            # Pass nested "extra" per implementation
            csr.log_success(message, extra=additional_extra)

        self.assertEqual(len(cm.records), 1)
        record = cm.records[0]
        self.assertEqual(record.msg, message)
        self.assertEqual(record.levelname, "INFO")
        self.assertEqual(record.current_status, ClientState.SUCCESS.value)
        self.assertEqual(record.action, self.action)
        self.assertEqual(record.profile_uuid, self.profile_uuid)
        self.assertEqual(record.profile_name, self.profile_name)
        self.assertEqual(record.extra, additional_extra)

    def test_log_failure(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.FAILURE
        csr.action = self.action
        csr.profile_uuid = self.profile_uuid
        csr.profile_name = self.profile_name

        message = "Failure message"
        additional_extra = {"reason": "test failed"}

        with self.assertLogs('browser.client_status_response', level='ERROR') as cm:
            csr.log_failure(message, extra=additional_extra)

        self.assertEqual(len(cm.records), 1)
        record = cm.records[0]
        self.assertEqual(record.msg, message)
        self.assertEqual(record.levelname, "ERROR")
        self.assertIsNone(record.exc_info)
        self.assertEqual(record.current_status, ClientState.FAILURE.value)
        self.assertEqual(record.action, self.action)
        self.assertEqual(record.profile_uuid, self.profile_uuid)
        self.assertEqual(record.profile_name, self.profile_name)
        self.assertEqual(record.extra, additional_extra)

    def test_log_exception(self):
        csr = ClientStatusResponse()
        csr.current_status = ClientState.FAILURE
        csr.action = self.action
        csr.profile_uuid = self.profile_uuid
        csr.profile_name = self.profile_name

        message = "Exception message"
        additional_extra = {"cause": "test error"}

        with self.assertLogs('browser.client_status_response', level='ERROR') as cm:
            try:
                raise ValueError("Test error")
            except:
                csr.log_exception(message, extra=additional_extra)

        self.assertEqual(len(cm.records), 1)
        record = cm.records[0]
        self.assertEqual(record.msg, message)
        self.assertEqual(record.levelname, "ERROR")
        self.assertIsNotNone(record.exc_info)
        self.assertEqual(record.exc_info[0], ValueError)
        self.assertEqual(str(record.exc_info[1]), "Test error")
        self.assertEqual(record.current_status, ClientState.FAILURE.value)
        self.assertEqual(record.action, self.action)
        self.assertEqual(record.profile_uuid, self.profile_uuid)
        self.assertEqual(record.profile_name, self.profile_name)
        self.assertEqual(record.extra, additional_extra)

    def test_log_methods_raise_on_missing_required(self):
        csr = ClientStatusResponse()

        with self.assertRaises(BrowserClientError):
            csr.log_success("msg")

        with self.assertRaises(BrowserClientError):
            csr.log_failure("msg")

        with self.assertRaises(BrowserClientError):
            try:
                raise ValueError("test")
            except:
                csr.log_exception("msg")

        # Set only action
        csr.action = self.action
        with self.assertRaises(BrowserClientError):
            csr.log_success("msg")

        # Set only status
        csr = ClientStatusResponse()
        csr.current_status = ClientState.SUCCESS
        with self.assertRaises(BrowserClientError):
            csr.log_success("msg")


if __name__ == "__main__":
    unittest.main()
