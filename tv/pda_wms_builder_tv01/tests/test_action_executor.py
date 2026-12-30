from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPdaRuntimeActionExecutor(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.runtime_group = cls.env.ref("pda_wms_builder_tv01.group_pda_runtime_user")
        cls.admin_group = cls.env.ref("pda_wms_builder_tv01.group_pda_runtime_admin")
        cls.product = cls.env["product.product"].create({
            "name": "TV01 Scan Probe Product",
            "barcode": "TV01-UNIT-PRODUCT-001",
        })
        cls.package = cls.env["stock.quant.package"].create({"name": "TV01-UNIT-PACKAGE-001"})
        cls.runtime_user = cls.env["res.users"].create({
            "name": "TV01 PDA Runtime User",
            "login": "tv01_runtime_user",
            "groups_id": [(6, 0, [cls.runtime_group.id])],
        })
        cls.runtime_admin = cls.env["res.users"].create({
            "name": "TV01 PDA Runtime Admin",
            "login": "tv01_runtime_admin",
            "groups_id": [(6, 0, [cls.admin_group.id])],
        })

    def _execute(self, key, args=None, kwargs=None, record_ids=None, user=None):
        executor = self.env["pda.runtime.executor"]
        if user:
            executor = executor.with_user(user)
        return executor.execute_action(key, args or [], kwargs or {}, record_ids or [])

    def test_existing_orm_search_read_and_result_shape(self):
        response = self._execute(
            "product.lookup",
            kwargs={
                "domain": [["barcode", "=", "TV01-UNIT-PRODUCT-001"]],
                "fields": ["id", "display_name", "barcode"],
                "limit": 10,
            },
            user=self.runtime_user,
        )
        self.assertEqual(response["action_key"], "product.lookup")
        self.assertEqual(response["result"][0]["id"], self.product.id)
        self.assertEqual(response["result"][0]["barcode"], "TV01-UNIT-PRODUCT-001")

    def test_existing_package_orm_method_is_invoked_directly(self):
        response = self._execute(
            "package.lookup",
            kwargs={
                "domain": [["name", "=", "TV01-UNIT-PACKAGE-001"]],
                "fields": ["id", "name", "location_id", "package_type_id"],
                "limit": 10,
            },
            user=self.runtime_user,
        )
        self.assertEqual(response["result"][0]["id"], self.package.id)

    def test_two_configs_share_registered_components_and_runtime_events(self):
        service = self.env["pda.runtime.service"]
        pages = [service.get_page_definition(key) for key in ("package_lookup", "product_lookup")]
        for page in pages:
            types = {node["type"] for node in page["components"]}
            self.assertTrue({"PageHeader", "ScanInput", "RecordCardList", "StatusMessage", "ActionBar"} <= types)
            scan = next(node for node in page["components"] if node["type"] == "ScanInput")
            self.assertIn("scan", scan["events"])
        product_types = {node["type"] for node in pages[1]["components"]}
        self.assertIn("NumberInput", product_types)

    def test_controlled_write_and_record_id_action(self):
        created = self._execute(
            "demo.record_scan",
            args=[self.product.id, "TV01-UNIT-PRODUCT-001", 4.5],
            user=self.runtime_user,
        )["result"]
        self.assertEqual(created["quantity"], 4.5)
        reviewed = self._execute(
            "demo.mark_reviewed",
            record_ids=[created["id"]],
            user=self.runtime_admin,
        )["result"]
        self.assertTrue(reviewed["reviewed"])

    def test_unregistered_action_is_denied(self):
        with self.assertRaises(AccessError):
            self._execute("product.unlink_all", user=self.runtime_user)

    def test_user_without_action_group_is_denied(self):
        basic_user = self.env["res.users"].create({
            "name": "TV01 Unauthorized User",
            "login": "tv01_unauthorized_user",
            "groups_id": [(6, 0, [self.env.ref("base.group_user").id])],
        })
        with self.assertRaises(AccessError):
            self._execute(
                "product.lookup",
                kwargs={"domain": [], "fields": ["id"]},
                user=basic_user,
            )

    def test_unregistered_keyword_and_invalid_type_are_rejected(self):
        with self.assertRaises(ValidationError):
            self._execute(
                "product.lookup",
                kwargs={"domain": [], "fields": ["id"], "context": {"active_test": False}},
                user=self.runtime_user,
            )
        with self.assertRaises(ValidationError):
            self._execute(
                "demo.record_scan",
                args=[self.product.id, "TV01-PRODUCT-001", "four"],
                user=self.runtime_user,
            )

    def test_search_read_limit_is_capped(self):
        response = self._execute(
            "product.lookup",
            kwargs={"domain": [], "fields": ["id"], "limit": 50},
            user=self.runtime_user,
        )
        self.assertLessEqual(len(response["result"]), 20)

    def test_published_page_definitions_are_json(self):
        service = self.env["pda.runtime.service"]
        for page_key in ("package_lookup", "product_lookup"):
            definition = service.get_page_definition(page_key)
            self.assertTrue(definition["components"])
            self.assertEqual(definition["key"], page_key)
        with self.assertRaises(AccessError):
            service.get_page_definition("../../etc/passwd")
