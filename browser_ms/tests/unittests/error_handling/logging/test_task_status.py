import unittest
from enum import Enum
from error_handling.logging.task_status import TaskStatus, BrowserTaskStatus
from error_handling.custom_errors.browser_instance_error import BrowserInstanceError


class DummyCamoufoxConfig:
    def __init__(self, repr_str: str = "CamoufoxConfig(headless=True,humanize=False)"):
        self._repr = repr_str

    def __str__(self) -> str:
        return self._repr


class DummyTaskConfig:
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


class DummyScriptTypes(Enum):
    TYPE_A = "purchase"
    TYPE_B = "check"


class TestTaskStatusFromStr(unittest.TestCase):
    def test_from_str_accepts_casing_and_whitespace(self):
        cases = {
            "pending": TaskStatus.PENDING,
            " Pending ": TaskStatus.PENDING,
            "PENDING": TaskStatus.PENDING,
            "failure": TaskStatus.FAILURE,
            " Failure ": TaskStatus.FAILURE,
            "FAILURE": TaskStatus.FAILURE,
            "success": TaskStatus.SUCCESS,
            " Success ": TaskStatus.SUCCESS,
            "SUCCESS": TaskStatus.SUCCESS,
        }
        for s, expected in cases.items():
            with self.subTest(s=s):
                self.assertEqual(TaskStatus.from_str(s), expected)

    def test_from_str_raises_on_non_string(self):
        with self.assertRaises(BrowserInstanceError) as cm:
            TaskStatus.from_str(123)  # type: ignore[arg-type]
        self.assertIn("expected string, got int", str(cm.exception))

    def test_from_str_raises_on_unknown_value(self):
        with self.assertRaises(BrowserInstanceError) as cm:
            TaskStatus.from_str("totally-unknown")
        self.assertIn("Unknown TaskStatus value", str(cm.exception))


class TestBrowserTaskStatus(unittest.TestCase):
    def setUp(self):
        self.camoufox = DummyCamoufoxConfig("CamoufoxConfig(headless=False)")
        self.task_cfg = DummyTaskConfig(
            email="user@example.com",
            first_name="Ada",
            last_name="Lovelace",
            proxy="http://u:p@10.0.0.1:8000",
            url="https://tickets.example.com",
            ticket_quantity=3,
        )
        self.retry_number = 2
        self.task_number = 5
        self.script_type = DummyScriptTypes.TYPE_A  # .value == "purchase"

    def test_init_sets_attributes(self):
        bts = BrowserTaskStatus(
            current_status=TaskStatus.SUCCESS,
            camoufox_config=self.camoufox,
            task_config=self.task_cfg,
            retry_number=self.retry_number,
            task_number=self.task_number,
            script_type=self.script_type,
        )
        self.assertEqual(bts.current_status, TaskStatus.SUCCESS)
        self.assertIs(bts.camoufox_config, self.camoufox)
        self.assertIs(bts.task_config, self.task_cfg)
        self.assertEqual(bts.retry_number, self.retry_number)
        self.assertEqual(bts.task_number, self.task_number)
        self.assertIs(bts.script_type, self.script_type)

    def test_to_json_success_full_fields(self):
        bts = BrowserTaskStatus(
            current_status=TaskStatus.SUCCESS,
            camoufox_config=self.camoufox,
            task_config=self.task_cfg,
            retry_number=self.retry_number,
            task_number=self.task_number,
            script_type=self.script_type,
        )
        out = bts.to_json()

        # status should be the enum's value (string per your implementation)
        self.assertEqual(out["status"], TaskStatus.SUCCESS.value)

        # name built from first + last
        self.assertEqual(out["task_name"], "Ada Lovelace")

        # passthrough fields
        self.assertEqual(out["task_email"], "user@example.com")
        self.assertEqual(out["proxy"], "http://u:p@10.0.0.1:8000")
        self.assertEqual(out["url"], "https://tickets.example.com")
        self.assertEqual(out["ticket_quantity"], 3)
        self.assertEqual(out["retry_number"], 2)
        self.assertEqual(out["task_number"], 5)

        # camoufox string and script_type value
        self.assertEqual(out["camoufox_config"], str(self.camoufox))
        self.assertEqual(out["script_type"], "purchase")

    def test_to_json_handles_missing_names(self):
        # Missing/blank names -> task_name should become None after strip/empty check
        tc = DummyTaskConfig(
            email="x@y.com",
            first_name=None,   # type: ignore[assignment]
            last_name=" ",     # blank/whitespace
            proxy="p",
            url="u",
            ticket_quantity=1,
        )
        bts = BrowserTaskStatus(
            current_status=TaskStatus.PENDING,
            camoufox_config=self.camoufox,
            task_config=tc,
            retry_number=0,
            task_number=0,
            script_type=DummyScriptTypes.TYPE_B,
        )
        out = bts.to_json()
        self.assertEqual(out["status"], TaskStatus.PENDING.value)
        self.assertIsNone(out["task_name"])  # collapsed to None when empty/blank
        self.assertEqual(out["script_type"], "check")
        self.assertEqual(out["task_number"], 0)

    def test_to_json_status_for_each_enum_value(self):
        for status in (TaskStatus.PENDING, TaskStatus.FAILURE, TaskStatus.SUCCESS):
            with self.subTest(status=status):
                bts = BrowserTaskStatus(
                    current_status=status,
                    camoufox_config=self.camoufox,
                    task_config=self.task_cfg,
                    retry_number=7,
                    task_number=42,
                    script_type=self.script_type,
                )
                out = bts.to_json()
                self.assertEqual(out["status"], status.value)
                self.assertEqual(out["task_number"], 42)


if __name__ == "__main__":
    unittest.main()
