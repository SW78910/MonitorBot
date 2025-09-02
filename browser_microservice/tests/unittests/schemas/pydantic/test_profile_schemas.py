import unittest
from pydantic import ValidationError
from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from pathlib import Path
import uuid
from src.schemas.pydantic.profile_schemas import CreateProfileSchema, CreateBatchProfilesSchema, DeleteBatchProfilesSchema, UpdateProfileProxySchema, UpdateBatchProxiesSchema 
from kameleo.local_api_client.models import ProxyChoice, Server


class TestCreateProfileSchema(unittest.TestCase):
    def test_minimal_valid(self):
        schema = CreateProfileSchema(
            customer_name="testname",
            profile_email="test@example.com",
            proxy="http://user:pass@127.0.0.1:8080",
            export_path_dir=Path("/tmp")
        )
        self.assertEqual(schema.customer_name, "testname")
        self.assertEqual(schema.profile_email, "test@example.com")
        self.assertEqual(schema.proxy.value, "http")
        self.assertEqual(schema.proxy.extra.host, "127.0.0.1")
        self.assertEqual(schema.proxy.extra.port, 8080)
        self.assertEqual(schema.proxy.extra.id, "user")
        self.assertEqual(schema.proxy.extra.secret, "pass")
        self.assertEqual(schema.export_path_dir, Path("/tmp"))

    def test_invalid_customer_name_empty(self):
        with self.assertRaises(ValidationError):
            CreateProfileSchema(
                customer_name="",
                profile_email="test@example.com",
                proxy="http://user:pass@127.0.0.1:8080",
                export_path_dir=Path("/tmp")
            )

    def test_invalid_email(self):
        with self.assertRaises(ValidationError):
            CreateProfileSchema(
                customer_name="testname",
                profile_email="invalid",
                proxy="http://user:pass@127.0.0.1:8080",
                export_path_dir=Path("/tmp")
            )

    def test_invalid_proxy_no_creds(self):
        with self.assertRaises(SchemaValidationError):
            CreateProfileSchema(
                customer_name="testname",
                profile_email="test@example.com",
                proxy="http://127.0.0.1:8080",
                export_path_dir=Path("/tmp")
            )

    def test_invalid_proxy_format(self):
        with self.assertRaises(SchemaValidationError):
            CreateProfileSchema(
                customer_name="testname",
                profile_email="test@example.com",
                proxy="not-a-proxy",
                export_path_dir=Path("/tmp")
            )


class TestCreateBatchProfilesSchema(unittest.TestCase):
    def test_valid_batch(self):
        profile = CreateProfileSchema(
            customer_name="testname",
            profile_email="test@example.com",
            proxy="http://user:pass@127.0.0.1:8080",
            export_path_dir=Path("/tmp")
        )
        batch = CreateBatchProfilesSchema(profiles_to_create=[profile])
        self.assertEqual(len(batch.profiles_to_create), 1)
        self.assertEqual(batch.profiles_to_create[0].customer_name, "testname")

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            CreateBatchProfilesSchema(profiles_to_create=[])

    def test_invalid_item_type(self):
        with self.assertRaises(ValidationError):
            CreateBatchProfilesSchema(profiles_to_create=["not a profile"])


class TestDeleteBatchProfilesSchema(unittest.TestCase):
    def test_valid(self):
        profile_id = uuid.uuid4()
        schema = DeleteBatchProfilesSchema(profiles_to_delete=[profile_id])
        self.assertEqual(len(schema.profiles_to_delete), 1)
        self.assertEqual(schema.profiles_to_delete[0], profile_id)

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            DeleteBatchProfilesSchema(profiles_to_delete=[])

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            DeleteBatchProfilesSchema(profiles_to_delete=["not-uuid"])


class TestUpdateProfileProxySchema(unittest.TestCase):
    def test_valid(self):
        profile_id = uuid.uuid4()
        schema = UpdateProfileProxySchema(
            profile_uuid=profile_id,
            new_proxy="http://user:pass@127.0.0.1:8080"
        )
        self.assertEqual(schema.profile_uuid, profile_id)
        self.assertEqual(schema.new_proxy.value, "http")
        self.assertEqual(schema.new_proxy.extra.host, "127.0.0.1")
        self.assertEqual(schema.new_proxy.extra.port, 8080)
        self.assertEqual(schema.new_proxy.extra.id, "user")
        self.assertEqual(schema.new_proxy.extra.secret, "pass")

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            UpdateProfileProxySchema(
                profile_uuid="not-uuid",
                new_proxy="http://user:pass@127.0.0.1:8080"
            )

    def test_invalid_proxy_no_creds(self):
        profile_id = uuid.uuid4()
        with self.assertRaises(SchemaValidationError):
            UpdateProfileProxySchema(
                profile_uuid=profile_id,
                new_proxy="http://127.0.0.1:8080"
            )

    def test_invalid_proxy_format(self):
        profile_id = uuid.uuid4()
        with self.assertRaises(SchemaValidationError):
            UpdateProfileProxySchema(
                profile_uuid=profile_id,
                new_proxy="not-a-proxy"
            )


class TestUpdateBatchProxiesSchema(unittest.TestCase):
    def test_valid(self):
        profile_id = uuid.uuid4()
        update = UpdateProfileProxySchema(
            profile_uuid=profile_id,
            new_proxy="http://user:pass@127.0.0.1:8080"
        )
        batch = UpdateBatchProxiesSchema(updates=[update])
        self.assertEqual(len(batch.updates), 1)
        self.assertEqual(batch.updates[0].profile_uuid, profile_id)

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            UpdateBatchProxiesSchema(updates=[])

    def test_invalid_item_type(self):
        with self.assertRaises(ValidationError):
            UpdateBatchProxiesSchema(updates=["not update"])


if __name__ == "__main__":
    unittest.main()