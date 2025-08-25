import unittest
from error_handling.logging.task_status import TaskStatus, BrowserTaskStatus
from schemas.browser_script_types import BrowserScriptTypes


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
        with self.assertRaises(ValueError) as cm:
            TaskStatus.from_str(123)  # type: ignore[arg-type]
        self.assertIn("TaskStatus expects str, got int", str(cm.exception))

    def test_from_str_raises_on_unknown_value(self):
        with self.assertRaises(ValueError) as cm:
            TaskStatus.from_str("totally-unknown")
        self.assertIn("Unknown TaskStatus value", str(cm.exception))


class TestBrowserTaskStatus(unittest.TestCase):
    def setUp(self):
        self.email = "user@example.com"
        self.proxy = "http://u:p@10.0.0.1:8000"
        self.url = "https://tickets.example.com"
        self.ticket_quantity = 3
        self.retry_number = 2
        self.task_number = 5
        self.profile_id = "prof-123"
        self.profile_tag = "MYTAG"
        self.script_type = BrowserScriptTypes.VGG_CHECKOUT
        self.last_four = "4242"
        self.listing_info = {
            "url": "https://example.com/listing/10025730781",
            "listing_id": "10025730781",
            "event_id": "155368481",
            "category_id": "11655",
            "min_price": 870,
            "ticket_quantity": 2,
        }

    def test_init_sets_attributes(self):
        bts = BrowserTaskStatus(
            current_status=TaskStatus.SUCCESS,
            script_type=self.script_type,
            retry_number=self.retry_number,
            task_number=self.task_number,
            profile_id=self.profile_id,
            profile_tag=self.profile_tag,
            proxy=self.proxy,
            email=self.email,
            url=self.url,
            ticket_quantity=self.ticket_quantity,
            last_four_digits=self.last_four,
            listing_info=self.listing_info,
            extra={"foo": "bar"},
        )
        self.assertEqual(bts.current_status, TaskStatus.SUCCESS)
        self.assertIs(bts.script_type, self.script_type)
        self.assertEqual(bts.retry_number, self.retry_number)
        self.assertEqual(bts.task_number, self.task_number)
        self.assertEqual(bts.profile_id, self.profile_id)
        self.assertEqual(bts.profile_tag, self.profile_tag)
        self.assertEqual(bts.proxy, self.proxy)
        self.assertEqual(bts.email, self.email)
        self.assertEqual(bts.url, self.url)
        self.assertEqual(bts.ticket_quantity, self.ticket_quantity)
        self.assertEqual(bts.last_four_digits, self.last_four)
        self.assertEqual(bts.listing_info, self.listing_info)
        self.assertEqual(bts.extra, {"foo": "bar"})

    def test_to_json_success_full_fields(self):
        bts = BrowserTaskStatus(
            current_status=TaskStatus.SUCCESS,
            script_type=self.script_type,
            retry_number=self.retry_number,
            task_number=self.task_number,
            profile_id=self.profile_id,
            profile_tag=self.profile_tag,
            proxy=self.proxy,
            email=self.email,
            url=self.url,
            ticket_quantity=self.ticket_quantity,
            last_four_digits=self.last_four,
            listing_info=self.listing_info,
            extra={"foo": "bar"},
        )
        out = bts.to_json()

        self.assertEqual(out["status"], TaskStatus.SUCCESS.value)
        self.assertEqual(out["script_type"], self.script_type.value)
        self.assertEqual(out["retry_number"], self.retry_number)
        self.assertEqual(out["task_number"], self.task_number)
        self.assertEqual(out["profile_id"], self.profile_id)
        self.assertEqual(out["profile_tag"], self.profile_tag)
        self.assertEqual(out["proxy"], self.proxy)
        self.assertEqual(out["task_email"], self.email)
        self.assertEqual(out["url"], self.url)
        self.assertEqual(out["ticket_quantity"], self.ticket_quantity)
        self.assertEqual(out["last_four_digits"], self.last_four)
        self.assertEqual(out["listing_info"], self.listing_info)
        # extra merged into top-level
        self.assertEqual(out["foo"], "bar")

    def test_to_json_handles_missing_optionals(self):
        # Only required args; everything else should serialize as None or be omitted by value None
        bts = BrowserTaskStatus(
            current_status=TaskStatus.PENDING,
            script_type=BrowserScriptTypes.VGG_LOGIN,
            retry_number=0,
            task_number=1,
        )
        out = bts.to_json()
        self.assertEqual(out["status"], TaskStatus.PENDING.value)
        self.assertEqual(out["script_type"], BrowserScriptTypes.VGG_LOGIN.value)
        self.assertEqual(out["retry_number"], 0)
        self.assertEqual(out["task_number"], 1)
        self.assertIsNone(out["profile_id"])
        self.assertIsNone(out["profile_tag"])
        self.assertIsNone(out["proxy"])
        self.assertIsNone(out["task_email"])
        self.assertIsNone(out["url"])
        self.assertIsNone(out["ticket_quantity"])
        self.assertIsNone(out["last_four_digits"])
        self.assertIsNone(out["listing_info"])

    def test_to_json_status_for_each_enum_value(self):
        for status in (TaskStatus.PENDING, TaskStatus.FAILURE, TaskStatus.SUCCESS):
            with self.subTest(status=status):
                bts = BrowserTaskStatus(
                    current_status=status,
                    script_type=self.script_type,
                    retry_number=7,
                    task_number=42,
                )
                out = bts.to_json()
                self.assertEqual(out["status"], status.value)
                self.assertEqual(out["task_number"], 42)


if __name__ == "__main__":
    unittest.main()
