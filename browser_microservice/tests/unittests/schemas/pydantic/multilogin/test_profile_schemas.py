import unittest
import uuid
from uuid import UUID
from pydantic import ValidationError

from src.error_handling.custom_errors.schema_validation_error import SchemaValidationError
from src.schemas.pydantic.multilogin.profile_schemas import (
    MLXProxy,
    BaseHelperModel,
    MLXCreateProfileStorage,
    MLXCreateProfileHardConfig,
    MLXCreateProfileDynamicConfig,
    MLXCreateBatchProfilesDynamicConfig,
    MLXCreateProfileBody,
    MLXIdsBody,
    MLXGetFoldersInWorkspace,
    MLXProfileSearch,
)


class TestMLXProxy(unittest.TestCase):
    def test_valid_proxy_direct(self):
        p = MLXProxy(
            host="127.0.0.1",
            type="http",
            port=8080,
            username="user",
            password="pass",
            save_traffic=False,
        )
        self.assertEqual(p.host, "127.0.0.1")
        self.assertEqual(p.type, "http")
        self.assertEqual(p.port, 8080)
        self.assertEqual(p.username, "user")
        self.assertEqual(p.password, "pass")
        self.assertFalse(p.save_traffic)

    def test_port_bounds(self):
        with self.assertRaises(ValidationError):
            MLXProxy(host="h", type="http", port=0, username="u", password="p", save_traffic=True)
        with self.assertRaises(ValidationError):
            MLXProxy(host="h", type="http", port=70000, username="u", password="p", save_traffic=True)

    def test_extra_fields_forbidden(self):
        with self.assertRaises(ValidationError):
            MLXProxy(
                host="127.0.0.1",
                type="http",
                port=8080,
                username="user",
                password="pass",
                save_traffic=False,
                extra_field="nope",  # BaseHelperModel extra="forbid"
            )


class TestMLXCreateProfileStorage(unittest.TestCase):
    def test_defaults(self):
        s = MLXCreateProfileStorage()
        self.assertTrue(s.is_local)
        self.assertTrue(s.save_service_worker)

    def test_override(self):
        s = MLXCreateProfileStorage(is_local=False, save_service_worker=False)
        self.assertFalse(s.is_local)
        self.assertFalse(s.save_service_worker)

    def test_extra_forbidden(self):
        with self.assertRaises(ValidationError):
            MLXCreateProfileStorage(unknown="x")


class TestMLXCreateProfileHardConfig(unittest.TestCase):
    def test_valid_values(self):
        storage = MLXCreateProfileStorage()
        hard = MLXCreateProfileHardConfig(
            browser_type="mimic",
            os_type="macos",
            storage=storage,
        )
        self.assertEqual(hard.browser_type, "mimic")
        self.assertEqual(hard.os_type, "macos")
        # pydantic should keep the same nested model
        self.assertIsInstance(hard.storage, MLXCreateProfileStorage)
        self.assertTrue(hard.storage.is_local)

    def test_invalid_browser_type(self):
        storage = MLXCreateProfileStorage()
        with self.assertRaises(ValidationError):
            MLXCreateProfileHardConfig(browser_type="chrome", os_type="macos", storage=storage)

    def test_invalid_os_type(self):
        storage = MLXCreateProfileStorage()
        with self.assertRaises(ValidationError):
            MLXCreateProfileHardConfig(browser_type="mimic", os_type="solaris", storage=storage)

    def test_extra_forbidden(self):
        storage = MLXCreateProfileStorage()
        with self.assertRaises(ValidationError):
            MLXCreateProfileHardConfig(browser_type="mimic", os_type="linux", storage=storage, x=1)


class TestMLXCreateProfileDynamicConfig(unittest.TestCase):
    def test_valid_with_proxy_string_coercion(self):
        # The validator should parse this into MLXProxy via parse_proxy_to_mlx
        dyn = MLXCreateProfileDynamicConfig(
            customer_name="Acme",
            folder_id="folder-123",
            proxy="http://user:pass@127.0.0.1:8080",
        )
        self.assertEqual(dyn.customer_name, "Acme")
        self.assertEqual(dyn.folder_id, "folder-123")
        self.assertIsInstance(dyn.proxy, MLXProxy)
        self.assertEqual(dyn.proxy.type, "http")
        self.assertEqual(dyn.proxy.host, "127.0.0.1")
        self.assertEqual(dyn.proxy.port, 8080)
        self.assertEqual(dyn.proxy.username, "user")
        self.assertEqual(dyn.proxy.password, "pass")
        # default_save_traffic=False per validator
        self.assertFalse(dyn.proxy.save_traffic)

    def test_invalid_customer_name_min_length(self):
        with self.assertRaises(ValidationError):
            MLXCreateProfileDynamicConfig(customer_name="", folder_id="f", proxy="http://u:p@h:1")

    def test_invalid_proxy_formats_raise_schema_error(self):
        # Assuming parse_proxy_to_mlx raises SchemaValidationError on bad inputs
        with self.assertRaises(SchemaValidationError):
            MLXCreateProfileDynamicConfig(
                customer_name="X",
                folder_id="f",
                proxy="not-a-proxy",
            )
        with self.assertRaises(SchemaValidationError):
            MLXCreateProfileDynamicConfig(
                customer_name="X",
                folder_id="f",
                proxy="http://127.0.0.1:8080",  # no creds
            )

    def test_extra_forbidden(self):
        with self.assertRaises(ValidationError):
            MLXCreateProfileDynamicConfig(
                customer_name="Acme",
                folder_id="folder-123",
                proxy="http://user:pass@127.0.0.1:8080",
                unknown="nope",
            )


class TestMLXCreateBatchProfilesDynamicConfig(unittest.TestCase):
    def test_valid_batch(self):
        dyn = MLXCreateProfileDynamicConfig(
            customer_name="Acme",
            folder_id="folder-1",
            proxy="http://user:pass@127.0.0.1:8080",
        )
        batch = MLXCreateBatchProfilesDynamicConfig(profiles_to_create=[dyn])
        self.assertEqual(len(batch.profiles_to_create), 1)
        self.assertEqual(batch.profiles_to_create[0].customer_name, "Acme")

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            MLXCreateBatchProfilesDynamicConfig(profiles_to_create=[])

    def test_invalid_item_type(self):
        with self.assertRaises(ValidationError):
            MLXCreateBatchProfilesDynamicConfig(profiles_to_create=["not a dyn config"])


class TestMLXCreateProfileBody(unittest.TestCase):
    def test_combines_hard_and_dynamic(self):
        storage = MLXCreateProfileStorage(is_local=False, save_service_worker=True)
        body = MLXCreateProfileBody(
            # hard
            browser_type="stealthfox",
            os_type="windows",
            storage=storage,
            # dynamic
            customer_name="Acme",
            folder_id="folder-xyz",
            proxy="socks5://user:pass@10.0.0.5:1080",
        )
        self.assertEqual(body.browser_type, "stealthfox")
        self.assertEqual(body.os_type, "windows")
        self.assertIs(body.storage, storage)
        self.assertEqual(body.customer_name, "Acme")
        self.assertEqual(body.folder_id, "folder-xyz")
        self.assertIsInstance(body.proxy, MLXProxy)
        self.assertEqual(body.proxy.type, "socks5")
        self.assertEqual(body.proxy.host, "10.0.0.5")
        self.assertEqual(body.proxy.port, 1080)
        self.assertEqual(body.proxy.username, "user")
        self.assertEqual(body.proxy.password, "pass")

    def test_extra_forbidden(self):
        storage = MLXCreateProfileStorage()
        with self.assertRaises(ValidationError):
            MLXCreateProfileBody(
                browser_type="mimic",
                os_type="linux",
                storage=storage,
                customer_name="Acme",
                folder_id="f",
                proxy="http://u:p@h:1",
                unexpected="nope",
            )


class TestMLXIdsBody(unittest.TestCase):
    def test_valid(self):
        ids = [uuid.uuid4(), uuid.uuid4()]
        body = MLXIdsBody(profile_uuids=ids)
        self.assertEqual(len(body.profile_uuids), 2)
        self.assertIsInstance(body.profile_uuids[0], UUID)

    def test_empty_list(self):
        with self.assertRaises(ValidationError):
            MLXIdsBody(profile_uuids=[])

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            MLXIdsBody(profile_uuids=["not-a-uuid"])


class TestMLXGetFoldersInWorkspace(unittest.TestCase):
    def test_valid(self):
        m = MLXGetFoldersInWorkspace(workspace_uuid="ws-123")
        self.assertEqual(m.workspace_uuid, "ws-123")

    def test_min_length(self):
        with self.assertRaises(ValidationError):
            MLXGetFoldersInWorkspace(workspace_uuid="")

class TestMLXProfileSearch(unittest.TestCase):
    def test_defaults(self):
        s = MLXProfileSearch()
        self.assertFalse(s.is_removed)
        self.assertEqual(s.storage_type, "all")
        self.assertEqual(s.search_text, "")
        self.assertEqual(s.limit, 100)
        self.assertEqual(s.offset, 0)
        self.assertEqual(s.order_by, "name")
        self.assertEqual(s.sort, "asc")
        self.assertIsNone(s.folder_id)
        self.assertIsNone(s.tags)

    def test_valid_literals(self):
        s = MLXProfileSearch(
            is_removed=True,
            storage_type="cloud",
            search_text="abc",
            limit=50,
            offset=10,
            order_by="created_at",
            sort="desc",
            folder_id="folder-1",
            tags=["vip", "test"],
        )
        self.assertTrue(s.is_removed)
        self.assertEqual(s.storage_type, "cloud")
        self.assertEqual(s.search_text, "abc")
        self.assertEqual(s.limit, 50)
        self.assertEqual(s.offset, 10)
        self.assertEqual(s.order_by, "created_at")
        self.assertEqual(s.sort, "desc")
        self.assertEqual(s.folder_id, "folder-1")
        self.assertEqual(s.tags, ["vip", "test"])

    def test_invalid_literals(self):
        with self.assertRaises(ValidationError):
            MLXProfileSearch(order_by="foo")  # not in allowed set
        with self.assertRaises(ValidationError):
            MLXProfileSearch(sort="zzz")      # not "asc" | "desc"
        with self.assertRaises(ValidationError):
            MLXProfileSearch(storage_type="remote")  # not allowed


if __name__ == "__main__":
    unittest.main()
