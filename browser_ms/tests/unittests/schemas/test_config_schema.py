import unittest
from pydantic import SecretStr
from error_handling.custom_errors.schema_validation_error import SchemaValidationError
from schemas.config_schema import (
    CamoufoxConfig,
    Task,
    TaskConfig,
    CoreConfig,
    ConfigSchema,
)


class TestCamoufoxConfig(unittest.TestCase):
    def test_valid_config(self):
        cfg = CamoufoxConfig(
            headless=False,
            humanize=True,
            disable_coop=False,
            block_images=True,
            navigation_timeout_ms=15000,
        )
        self.assertFalse(cfg.headless)
        self.assertEqual(cfg.navigation_timeout_ms, 15000)

    def test_negative_timeout_fails(self):
        with self.assertRaises(ValueError):
            CamoufoxConfig(
                headless=False,
                humanize=True,
                disable_coop=False,
                block_images=True,
                navigation_timeout_ms=-1,
            )

    def test_headless_virtual_allowed(self):
        cfg = CamoufoxConfig(
            headless="virtual",
            humanize=True,
            disable_coop=False,
            block_images=True,
            navigation_timeout_ms=15000,
        )
        self.assertEqual(cfg.headless, "virtual")

    def test_headless_invalid_string_fails(self):
        with self.assertRaises(SchemaValidationError):
            CamoufoxConfig(
                headless="yes",  # not bool or "virtual"
                humanize=True,
                disable_coop=False,
                block_images=True,
                navigation_timeout_ms=15000,
            )


class TestTask(unittest.TestCase):
    def setUp(self):
        self.valid_data = dict(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
            phone_number="+447123456789",
            card_number=SecretStr("4539682995824395"),  # passes Luhn
            exp_date="12/30",
            cvv=SecretStr("123"),
            proxy="127.0.0.1:8080",
            listing_info={
                "url": "https://example.com",
                "listing_id": "10025730781",
                "event_id": "155368481",
                "category_id": "11655",
                "min_price": 870,
                "ticket_quantity": 2,
            },
        )

    def test_valid_task(self):
        task = Task(**self.valid_data)
        self.assertEqual(task.first_name, "John")
        self.assertIsInstance(task.card_number, SecretStr)

    def test_invalid_email(self):
        bad_data = dict(self.valid_data, email="not-an-email")
        with self.assertRaises(ValueError):
            Task(**bad_data)

    def test_empty_first_name_fails(self):
        bad_data = dict(self.valid_data, first_name="")
        with self.assertRaises(ValueError):
            Task(**bad_data)

    def test_invalid_phone_number_fails(self):
        bad_data = dict(self.valid_data, phone_number="12345")
        with self.assertRaises(SchemaValidationError):
            Task(**bad_data)

    def test_invalid_card_number_non_digit(self):
        bad_data = dict(self.valid_data, card_number=SecretStr("abcd1234abcd1234"))
        with self.assertRaises(SchemaValidationError):
            Task(**bad_data)

    def test_invalid_card_number_fails_luhn(self):
        bad_data = dict(self.valid_data, card_number=SecretStr("1234567812345678"))
        with self.assertRaises(SchemaValidationError):
            Task(**bad_data)

    def test_invalid_cvv_length(self):
        bad_data = dict(self.valid_data, cvv=SecretStr("12"))
        with self.assertRaises(SchemaValidationError):
            Task(**bad_data)

    def test_expired_card(self):
        bad_data = dict(self.valid_data, exp_date="01/20")
        with self.assertRaises(SchemaValidationError):
            Task(**bad_data)

    def test_invalid_proxy(self):
        bad_data = dict(self.valid_data, proxy="bad-proxy")
        with self.assertRaises(SchemaValidationError):
            Task(**bad_data)

    def test_invalid_url_fails(self):
        bad_data = dict(
            self.valid_data,
            listing_info=dict(self.valid_data["listing_info"], url="not-a-url"),
        )
        with self.assertRaises(ValueError):
            Task(**bad_data)

    def test_ticket_quantity_too_low(self):
        bad_data = dict(
            self.valid_data,
            listing_info=dict(self.valid_data["listing_info"], ticket_quantity=0),
        )
        with self.assertRaises(ValueError):
            Task(**bad_data)


class TestTaskConfig(unittest.TestCase):
    def test_non_empty_tasks(self):
        task = Task(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
            phone_number="+447123456789",
            card_number=SecretStr("4539682995824395"),
            exp_date="12/30",
            cvv=SecretStr("123"),
            proxy="127.0.0.1:8080",
            listing_info={
                "url": "https://example.com",
                "listing_id": "10025730781",
                "event_id": "155368481",
                "category_id": "11655",
                "min_price": 870,
                "ticket_quantity": 2,
            },
        )
        cfg = TaskConfig(tasks=[task])
        self.assertEqual(len(cfg.tasks), 1)

    def test_empty_list_fails(self):
        with self.assertRaises(ValueError):
            TaskConfig(tasks=[])


class TestCoreConfig(unittest.TestCase):
    def test_valid_config(self):
        cfg = CoreConfig(retries_per_task=1, script_type="guest_checkout")
        self.assertEqual(cfg.retries_per_task, 1)

    def test_negative_retries_fails(self):
        with self.assertRaises(ValueError):
            CoreConfig(retries_per_task=-1, script_type="guest_checkout")

    def test_invalid_script_type_fails(self):
        with self.assertRaises(SchemaValidationError):
            CoreConfig(retries_per_task=0, script_type="not_a_real_type")


class TestConfigSchema(unittest.TestCase):
    def test_valid_top_level_config(self):
        camoufox = CamoufoxConfig(
            headless=False,
            humanize=True,
            disable_coop=False,
            block_images=True,
            navigation_timeout_ms=30000,
        )
        task = Task(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
            phone_number="+447123456789",
            card_number=SecretStr("4539682995824395"),
            exp_date="12/30",
            cvv=SecretStr("123"),
            proxy="127.0.0.1:8080",
            listing_info={
                "url": "https://example.com",
                "listing_id": "10025730781",
                "event_id": "155368481",
                "category_id": "11655",
                "min_price": 870,
                "ticket_quantity": 2,
            },
        )
        task_cfg = TaskConfig(tasks=[task])
        core_cfg = CoreConfig(retries_per_task=1, script_type="guest_checkout")

        cfg = ConfigSchema(
            camoufox_config=camoufox,
            task_config=task_cfg,
            core_config=core_cfg,
        )
        self.assertIsInstance(cfg.camoufox_config, CamoufoxConfig)

    def test_invalid_top_level_config_fails(self):
        with self.assertRaises(ValueError):
            ConfigSchema(
                camoufox_config="bad",
                task_config="bad",
                core_config="bad",
            )


if __name__ == "__main__":
    unittest.main()
