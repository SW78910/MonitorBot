import unittest
from unittest.mock import MagicMock, patch
import uuid
from pydantic import SecretStr
from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.response_types.script_status_response import ScriptStatusResponse, ScriptStatus
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.script_model_mapper import ScriptModelMapper
from src.schemas.pydantic.script_schemas import VGGLoginBody
from src.core.kameleo_core.script_task_manager import ScriptTaskManager  


class TestScriptTaskManager(unittest.TestCase):
    def setUp(self):
        self.script_uuid = uuid.uuid4()
        self.profile_uuid = uuid.uuid4()
        self.profile_name = "test_profile"
        self.email = "test@example.com"
        self.password = SecretStr("password123")
        self.model = VGGLoginBody(
            script_uuid=self.script_uuid,
            profile_uuid=self.profile_uuid,
            profile_name=self.profile_name,
            email=self.email,
            password=self.password,
            retries=3  # Set to 3 for retry testing
        )
        self.mapper = ScriptModelMapper(
            script_type=BrowserScriptTypes.VGG_LOGIN,
            model=self.model
        )

    @patch('src.core.kameleo_core.script_task_manager.PRODUCTION', False)
    @patch('src.core.kameleo_core.script_task_manager.PlaywrightScriptRunner')
    def test_successful_run_first_attempt(self, MockRunner):
        mock_instance = MockRunner.return_value
        mock_instance.run_script.return_value = {"success": True, "success_message": "OK"}

        manager = ScriptTaskManager()
        result = manager.run_script_task(self.mapper)

        # result is a dict with status JSON and success message
        self.assertIn("status_object", result)
        self.assertIn("script_success_message", result)
        status_json = result["status_object"]

        self.assertEqual(status_json["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(status_json["retry_number"], 1)
        self.assertEqual(status_json["script_type"], BrowserScriptTypes.VGG_LOGIN.value)
        self.assertEqual(status_json["profile_uuid"], str(self.profile_uuid))
        mock_instance.run_script.assert_called_once_with(
            script_type=self.mapper.script_type,
            headless=False, 
            extra_preval_args=self.mapper.return_script_args()
        )

    @patch('src.core.kameleo_core.script_task_manager.PRODUCTION', False)
    @patch('src.core.kameleo_core.script_task_manager.PlaywrightScriptRunner')
    def test_retry_success_on_second_attempt(self, MockRunner):
        mock_instance = MockRunner.return_value
        mock_instance.run_script.side_effect = [Exception("First failure"), {"success": True, "success_message": "OK"}]

        manager = ScriptTaskManager()
        result = manager.run_script_task(self.mapper)

        status_json = result["status_object"]
        self.assertEqual(status_json["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(status_json["retry_number"], 2)
        self.assertEqual(mock_instance.run_script.call_count, 2)

    @patch('src.core.kameleo_core.script_task_manager.PRODUCTION', False)
    @patch('src.core.kameleo_core.script_task_manager.PlaywrightScriptRunner')
    def test_exhaust_retries_and_fail(self, MockRunner):
        mock_instance = MockRunner.return_value
        mock_instance.run_script.side_effect = Exception("Failure")

        manager = ScriptTaskManager()
        with self.assertRaises(BrowserScriptError) as cm:
            manager.run_script_task(self.mapper)
        # New manager wraps the final error with this message
        self.assertIn("Retry loop exhausted and no task succeeded", str(cm.exception))
        self.assertEqual(mock_instance.run_script.call_count, 3)  # retries=3 => attempts 1,2,3


if __name__ == "__main__":
    unittest.main()
