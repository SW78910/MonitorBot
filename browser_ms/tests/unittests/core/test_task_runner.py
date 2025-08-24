import unittest
from unittest.mock import patch, MagicMock
from types import SimpleNamespace

from core.task_runner import orchestrate_tasks
from error_handling.logging.task_status import TaskStatus


# ---- Lightweight dummies (avoid pydantic deps) ----
class DummyTask:
    def __init__(
        self,
        email="user@example.com",
        first_name="Ada",
        last_name="Lovelace",
        proxy="http://user:pass@1.2.3.4:8080",
        url="https://example.com",
        ticket_quantity=2,
    ):
        self.email = email
        self.first_name = first_name
        self.last_name = last_name
        self.proxy = proxy
        self.url = url
        self.ticket_quantity = ticket_quantity


class DummyTaskConfig:
    def __init__(self, tasks):
        self.tasks = tasks


class DummyCoreConfig:
    def __init__(self, retries_per_task: int):
        self.retries_per_task = retries_per_task


class DummyConfigSchema:
    def __init__(self, tasks, retries_per_task=3, camoufox_config="CAMOUFOX"):
        self.camoufox_config = camoufox_config
        self.task_config = DummyTaskConfig(tasks)
        self.core_config = DummyCoreConfig(retries_per_task)


class TestOrchestrateTasks(unittest.TestCase):
    def setUp(self):
        # Patch the module's logger where orchestrate_tasks is defined
        self.log_patcher = patch("core.task_runner.log")
        self.log_mock = self.log_patcher.start()

    def tearDown(self):
        self.log_patcher.stop()

    @patch("core.task_runner.run_browser_instance")
    def test_returns_early_on_first_success(self, mock_run):
        # First attempt succeeds -> early return
        mock_run.return_value = SimpleNamespace(current_status=TaskStatus.SUCCESS)
        tasks = [DummyTask(), DummyTask()]
        config = DummyConfigSchema(tasks=tasks, retries_per_task=3)  # retry loop: 1, 2
        script_type = "guest_checkout"

        orchestrate_tasks(config, script_type)

        # Only 1 call; check args (task_number should be index+1)
        self.assertEqual(mock_run.call_count, 1)
        _, kwargs = mock_run.call_args
        self.assertEqual(kwargs["camoufox_config"], config.camoufox_config)
        self.assertIs(kwargs["task_config"], tasks[0])
        self.assertEqual(kwargs["retry_number"], 1)
        self.assertEqual(kwargs["task_number"], 1)
        self.assertEqual(kwargs["script_type"], script_type)

        # Completion log should mention retry=1 and task number 0 in the message (as per your code)
        info_msgs = [c.args[0] for c in self.log_mock.info.call_args_list if c.args]
        self.assertTrue(
            any("Camoufox runner complete on - retry number 1 - task number 0" in m for m in info_msgs),
            "Expected completion log with retry=1, task index 0"
        )

    @patch("core.task_runner.run_browser_instance")
    def test_never_completes_logs_summary(self, mock_run):
        # All attempts fail
        mock_run.return_value = SimpleNamespace(current_status=TaskStatus.FAILURE)
        tasks = [DummyTask(), DummyTask(), DummyTask()]
        retries_per_task = 4  # inner loop attempts: 1,2,3 (i.e., retries_per_task-1)
        config = DummyConfigSchema(tasks=tasks, retries_per_task=retries_per_task)
        script_type = "guest_checkout"

        orchestrate_tasks(config, script_type)

        expected_calls = len(tasks) * (retries_per_task - 1)
        self.assertEqual(mock_run.call_count, expected_calls)

        # Summary log with task count
        info_msgs = [c.args[0] for c in self.log_mock.info.call_args_list if c.args]
        self.assertTrue(
            any(f"Camoufox runner never completed - tried {len(tasks)} tasks" in m for m in info_msgs),
            "Expected 'never completed' summary log"
        )

    @patch("core.task_runner.run_browser_instance")
    def test_exception_path_logs_exception(self, mock_run):
        # First attempt raises -> caught and logged
        mock_run.side_effect = RuntimeError("kaboom")
        tasks = [DummyTask()]
        config = DummyConfigSchema(tasks=tasks, retries_per_task=2)  # inner loop: 1
        script_type = "guest_checkout"

        orchestrate_tasks(config, script_type)

        self.assertTrue(self.log_mock.exception.called)
        exc_msg = self.log_mock.exception.call_args[0][0]
        self.assertIn(
            "Failure during camoufox runner - Unknown browser instance error when spawning browser",
            exc_msg,
        )
        self.assertIn("kaboom", exc_msg)

    @patch("core.task_runner.run_browser_instance")
    def test_no_retries_means_never_completed(self, mock_run):
        # retries_per_task == 1 -> range(1,1) => 0 attempts
        tasks = [DummyTask(), DummyTask()]
        config = DummyConfigSchema(tasks=tasks, retries_per_task=1)
        script_type = "guest_checkout"

        orchestrate_tasks(config, script_type)

        self.assertEqual(mock_run.call_count, 0)
        info_msgs = [c.args[0] for c in self.log_mock.info.call_args_list if c.args]
        self.assertTrue(
            any(f"Camoufox runner never completed - tried {len(tasks)} tasks" in m for m in info_msgs),
            "Expected 'never completed' log when no attempts were made"
        )


if __name__ == "__main__":
    unittest.main()
