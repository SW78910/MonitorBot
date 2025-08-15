import unittest
from pathlib import Path
from pydantic import HttpUrl

from schemas.config.config_schema import ConfigSchema
from schemas.config.config_loader import load_config_from_yaml  


class TestLoadConfigFromYamlWithSample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample_path = Path(__file__).parent / "sample_config.yml"
        if not cls.sample_path.exists():
            raise RuntimeError(f"Sample config file missing: {cls.sample_path}")

    def test_load_valid_sample(self):
        config = load_config_from_yaml(self.sample_path)
        self.assertIsInstance(config, ConfigSchema)

        # --- Verify top-level structure ---
        self.assertTrue(config.camoufox_config.headless)
        self.assertEqual(config.camoufox_config.navigation_timeout_ms, 30000)

        # --- Task config ---
        self.assertEqual(len(config.task_config.tasks), 1)
        task = config.task_config.tasks[0]
        self.assertEqual(task.first_name, "Sam")
        self.assertEqual(task.last_name, "Hillman")
        self.assertEqual(task.phone_number, "+447871781315")
        self.assertEqual(task.exp_date, "12/26")

        # Card number is SecretStr, so we check via get_secret_value()
        self.assertEqual(task.card_number.get_secret_value(), "4165490063342162")

        # Proxy should be parsed/validated fine
        self.assertEqual(task.proxy, "89.33.69.152:60099:6tM1rY5jCn:3bQ9kZ7vEx")

        # --- Core config ---
        self.assertIsInstance(config.core_config.url, HttpUrl)
        self.assertEqual(str(config.core_config.url), "https://example.com/")
        self.assertEqual(config.core_config.ticket_quantity, 2)
        self.assertEqual(config.core_config.retries_per_task, 2)


if __name__ == "__main__":
    unittest.main()
