import unittest
from unittest.mock import patch
import uuid
from pydantic import SecretStr

from src.error_handling.custom_errors.browser_script_error import BrowserScriptError
from src.error_handling.logging.response_types.script_status_response import ScriptStatus
from src.schemas.mapping.browser_script_types import BrowserScriptTypes
from src.schemas.mapping.headless_browser_type import HeadlessBrowserType
from src.schemas.mapping.script_model_mapper import ScriptModelMapper
from src.schemas.pydantic.kameleo.script_schemas import KameleoVGGLoginBody
from src.schemas.pydantic.multilogin.script_schemas import MLXVGGLoginBody
from src.core.script_task_manager import ScriptTaskManager


class TestScriptTaskManagerKameleo(unittest.TestCase):
    def setUp(self):
        self.script_uuid = uuid.uuid4()
        self.profile_uuid = uuid.uuid4()
        self.email = "test@example.com"
        self.password = SecretStr("password123")

        # Kameleo login model (retries=3 for retry tests)
        self.k_model = KameleoVGGLoginBody(
            script_uuid=self.script_uuid,
            profile_uuid=self.profile_uuid,
            email=self.email,
            password=self.password,
            retries=3,
        )

        # Mapper requires script type + headless browser type
        self.k_mapper = ScriptModelMapper(
            script_type=BrowserScriptTypes.KAMELEO_VGG_LOGIN,
            headless_browser_type=HeadlessBrowserType.KAMELEO,
            model=self.k_model,
        )

    @patch("src.core.script_task_manager.KameleoPlaywrightScriptRunner")
    def test_successful_run_first_attempt(self, MockRunner):
        mock_runner = MockRunner.return_value
        mock_runner.run_script.return_value = {"success": True, "success_message": "OK"}

        manager = ScriptTaskManager()
        result = manager.run_script_task(self.k_mapper)

        # result is a dict with status JSON and success message
        self.assertIn("status_object", result)
        self.assertIn("script_success_message", result)
        status_json = result["status_object"]

        self.assertEqual(status_json["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(status_json["retry_number"], 1)
        self.assertEqual(status_json["script_type"], BrowserScriptTypes.KAMELEO_VGG_LOGIN.value)
        self.assertEqual(status_json["headless_browser_type"], HeadlessBrowserType.KAMELEO.value)
        self.assertEqual(status_json["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(status_json["email"], self.email)

        mock_runner.run_script.assert_called_once_with(
            script_type=self.k_mapper.script_type,
            headless=False,
            extra_preval_args=self.k_mapper.return_script_args(),
        )

    @patch("src.core.script_task_manager.KameleoPlaywrightScriptRunner")
    def test_retry_success_on_second_attempt(self, MockRunner):
        mock_runner = MockRunner.return_value
        # First call raises (simulating a script failure), second call returns success
        mock_runner.run_script.side_effect = [
            Exception("First failure"),
            {"success": True, "success_message": "OK"},
        ]

        manager = ScriptTaskManager()
        result = manager.run_script_task(self.k_mapper)

        status_json = result["status_object"]
        self.assertEqual(status_json["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(status_json["retry_number"], 2)
        self.assertEqual(mock_runner.run_script.call_count, 2)

    @patch("src.core.script_task_manager.KameleoPlaywrightScriptRunner")
    def test_exhaust_retries_and_fail(self, MockRunner):
        mock_runner = MockRunner.return_value
        mock_runner.run_script.side_effect = Exception("Failure")

        manager = ScriptTaskManager()
        with self.assertRaises(BrowserScriptError) as cm:
            manager.run_script_task(self.k_mapper)

        self.assertIn("Retry loop exhausted and no task succeeded", str(cm.exception))
        self.assertEqual(mock_runner.run_script.call_count, 3)  # retries=3 => attempts 1,2,3


class TestScriptTaskManagerMLX(unittest.TestCase):
    def setUp(self):
        self.script_uuid = uuid.uuid4()
        self.folder_uuid = uuid.uuid4()
        self.profile_uuid = uuid.uuid4()
        self.email = "test@example.com"
        self.password = SecretStr("password123")

        # MLX login model
        self.m_model = MLXVGGLoginBody(
            script_uuid=self.script_uuid,
            folder_uuid=self.folder_uuid,
            profile_uuid=self.profile_uuid,
            email=self.email,
            password=self.password,
            retries=2,
        )

        self.m_mapper = ScriptModelMapper(
            script_type=BrowserScriptTypes.MULTILOGIN_VGG_LOGIN,
            headless_browser_type=HeadlessBrowserType.MULTILOGIN,
            model=self.m_model,
        )

    @patch("src.core.script_task_manager.MLXPlaywrightScriptRunner")
    def test_mlx_runner_selected_and_called(self, MockRunner):
        mock_runner = MockRunner.return_value
        mock_runner.run_script.return_value = {"success": True, "success_message": "OK"}

        manager = ScriptTaskManager()
        result = manager.run_script_task(self.m_mapper)

        status_json = result["status_object"]
        self.assertEqual(status_json["current_status"], ScriptStatus.SUCCESS.value)
        self.assertEqual(status_json["retry_number"], 1)
        self.assertEqual(status_json["script_type"], BrowserScriptTypes.MULTILOGIN_VGG_LOGIN.value)
        self.assertEqual(status_json["headless_browser_type"], HeadlessBrowserType.MULTILOGIN.value)
        self.assertEqual(status_json["profile_uuid"], str(self.profile_uuid))
        self.assertEqual(status_json["email"], self.email)

        mock_runner.run_script.assert_called_once_with(
            script_type=self.m_mapper.script_type,
            headless=False,
            extra_preval_args=self.m_mapper.return_script_args(),
        )


if __name__ == "__main__":
    unittest.main()
