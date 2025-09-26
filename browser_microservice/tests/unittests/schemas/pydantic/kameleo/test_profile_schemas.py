import unittest
from pathlib import Path
import uuid

from pydantic import ValidationError

from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.kameleo.profile_schemas import (
    KameleoCreateProfileSchema,
    KameleoCreateBatchProfilesSchema,
    KameleoDeleteBatchProfilesSchema,
    KameleoUpdateProfileProxySchema,
    KameleoUpdateBatchProxiesSchema,
)
from kameleo.local_api_client.models import ProxyChoice


class TestKameleoCreateProfileSchema(unittest.TestCase):
    def test_minimal_valid(self):
        schema = KameleoCreateProfileSchema(
            customer_name="testname",
            profile_email="test@example.com",
            proxy="http://user:pass@127.0.0.1:8080",  # string to be parsed -> ProxyChoice
            export_path_dir=Path("/tmp"),
        )
        self.assertEqual(schema.customer_name, "testname")
        self.assertEqual(schema.profile_email, "test@example.com")
        # proxy should be parsed into ProxyChoice with http + creds + host/port
        self.assertIsInstance(schema.proxy, ProxyChoice)
        self.assertEqual(schema.proxy.value, "http")
        self.assertEqual(schema.proxy.extra.host, "127.0.0.1")
        self.assertEqual(schema.proxy.extra.port, 8080)
        self.assertEqual(schema.proxy.extra.id, "user")
        self.assertEqual(schema.proxy.extra.secret, "pass")
        self.assertEqual(schema.export_path_dir, Path("/tmp"))

    def test_invalid_customer_name_empty(self):
        with self.assertRaises(ValidationError):
            KameleoCreateProfileSchema(
                customer_name="",
                profile_email="test@example.com",
                proxy="http://user:pass@127.0.0.1:8080",
                export_path_dir=Path("/tmp"),
            )

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            KameleoCreateProfileSchema(
                customer_name="testname",
                profile_email="invalid",
                proxy="http://user:pass@127.0.0.1:8080",
                export_path_dir=Path("/tmp"),
            )

    def test_invalid_proxy_no_creds(self):
        # parse_proxy_to_choice should reject missing user:pass
        with self.assertRaises(SchemaValidationError):
            KameleoCreateProfileSchema(
                customer_name="testname",
                profile_email="test@example.com",
                proxy="http://127.0.0.1:8080",
                export_path_dir=Path("/tmp"),
            )

    def test_invalid_proxy_format(self):
        with self.assertRaises(SchemaValidationError):
            KameleoCreateProfileSchema(
                customer_name="testname",
                profile_email="test@example.com",
                proxy="not-a-proxy",
                export_path_dir=Path("/tmp"),
            )


class TestKameleoCreateBatchProfilesSchema(unittest.TestCase):
    def test_valid_batch(self):
        profile = KameleoCreateProfileSchema(
            customer_name="testname",
            profile_email="test@example.com",
            proxy="http://user:pass@127.0.0.1:8080",
            export_path_dir=Path("/tmp"),
        )
        batch = KameleoCreateBatchProfilesSchema(profiles_to_create=[profile])
        self.assertEqual(len(batch.profiles_to_create), 1)
        self.assertEqual(batch.profiles_to_create[0].customer_name, "testname")

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            KameleoCreateBatchProfilesSchema(profiles_to_create=[])

    def test_invalid_item_type(self):
        with self.assertRaises(ValidationError):
            KameleoCreateBatchProfilesSchema(profiles_to_create=["not a profile"])


class TestKameleoDeleteBatchProfilesSchema(unittest.TestCase):
    def test_valid(self):
        profile_id = uuid.uuid4()
        schema = KameleoDeleteBatchProfilesSchema(profiles_to_delete=[profile_id])
        self.assertEqual(len(schema.profiles_to_delete), 1)
        self.assertEqual(schema.profiles_to_delete[0], profile_id)

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            KameleoDeleteBatchProfilesSchema(profiles_to_delete=[])

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            KameleoDeleteBatchProfilesSchema(profiles_to_delete=["not-uuid"])


class TestKameleoUpdateProfileProxySchema(unittest.TestCase):
    def test_valid(self):
        profile_id = uuid.uuid4()
        schema = KameleoUpdateProfileProxySchema(
            profile_uuid=profile_id,
            new_proxy="http://user:pass@127.0.0.1:8080",
        )
        self.assertEqual(schema.profile_uuid, profile_id)
        self.assertIsInstance(schema.new_proxy, ProxyChoice)
        self.assertEqual(schema.new_proxy.value, "http")
        self.assertEqual(schema.new_proxy.extra.host, "127.0.0.1")
        self.assertEqual(schema.new_proxy.extra.port, 8080)
        self.assertEqual(schema.new_proxy.extra.id, "user")
        self.assertEqual(schema.new_proxy.extra.secret, "pass")

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            KameleoUpdateProfileProxySchema(
                profile_uuid="not-uuid",
                new_proxy="http://user:pass@127.0.0.1:8080",
            )

    def test_invalid_proxy_no_creds(self):
        profile_id = uuid.uuid4()
        with self.assertRaises(SchemaValidationError):
            KameleoUpdateProfileProxySchema(
                profile_uuid=profile_id,
                new_proxy="http://127.0.0.1:8080",
            )

    def test_invalid_proxy_format(self):
        profile_id = uuid.uuid4()
        with self.assertRaises(SchemaValidationError):
            KameleoUpdateProfileProxySchema(
                profile_uuid=profile_id,
                new_proxy="not-a-proxy",
            )


class TestKameleoUpdateBatchProxiesSchema(unittest.TestCase):
    def test_valid(self):
        profile_id = uuid.uuid4()
        update = KameleoUpdateProfileProxySchema(
            profile_uuid=profile_id,
            new_proxy="http://user:pass@127.0.0.1:8080",
        )
        batch = KameleoUpdateBatchProxiesSchema(updates=[update])
        self.assertEqual(len(batch.updates), 1)
        self.assertEqual(batch.updates[0].profile_uuid, profile_id)

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            KameleoUpdateBatchProxiesSchema(updates=[])

    def test_invalid_item_type(self):
        with self.assertRaises(ValidationError):
            KameleoUpdateBatchProxiesSchema(updates=["not update"])


if __name__ == "__main__":
    unittest.main()
