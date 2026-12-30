"""Idempotently seed the fictional TV-02 master data into a non-production Odoo DB.

Run from this workspace with:

    PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin shell \
      --shell-interface=python \
      -c "$HOME/Library/Application Support/Odoo/pda_tv01_5555.conf" \
      --no-http < tv/scripts/init_tv02_master_data.py

The shared non-production configuration targets pda_tv01 on PostgreSQL 5555.
This is a historical TV initializer; do not rerun it during CC work unless
the specific data operation has been separately authorized.

The script never creates stock quants or changes inventory. Reserved keys that
already exist with conflicting values stop the run rather than being overwritten.
User accounts are created without passwords; set them through the normal Odoo
password reset flow before browser tests that require separate operators.
"""

import json

from odoo.exceptions import UserError


def fail(message):
    raise UserError("TV-02 master data conflict: %s" % message)


def one_or_none(model, domain, label):
    records = env[model].sudo().search(domain, limit=2)
    if len(records) > 1:
        fail("more than one %s matches %s" % (label, domain))
    return records[:1]


def get_or_create(model, domain, values, label, check_fields):
    record = one_or_none(model, domain, label)
    created = not record
    if created:
        record = env[model].sudo().create(values)
    else:
        for field, expected in check_fields.items():
            actual = record[field]
            if field in {"company_id", "location_id", "product_id", "country_id", "uom_id", "uom_po_id"}:
                actual = actual.id if actual else False
            if actual != expected:
                fail("%s %s has %s=%r, expected %r" % (label, record.display_name, field, actual, expected))
    counts[model]["created" if created else "existing"] += 1
    ids[model].append(record.id)
    return record


counts = {}
ids = {}


def init_bucket(model):
    counts[model] = {"created": 0, "existing": 0}
    ids[model] = []


models_to_seed = ["res.partner", "product.template", "stock.warehouse", "stock.location", "stock.quant.package", "stock.lot", "res.users"]
for model in models_to_seed:
    init_bucket(model)

try:
    company = env.company
    country = env["res.country"].sudo().search([("code", "=", "NL")], limit=1)
    if not country:
        fail("country code NL is missing")
    unit = env.ref("uom.product_uom_unit", raise_if_not_found=False)
    if not unit:
        fail("standard Units of Measure record uom.product_uom_unit is missing")

    partner_rows = [
        ("TV-C001", "TV Pallet Customer", "Rotterdam", "3089 AA"),
        ("TV-C002", "TV Non-Pallet Customer", "Rotterdam", "3089 AB"),
        ("TV-S001", "TV Supplier", "Rotterdam", "3089 AC"),
        ("TV-D001", "TV Delivery Customer", "Utrecht", "3542 AA"),
    ]
    partners = {}
    for ref, name, city, zip_code in partner_rows:
        partners[ref] = get_or_create(
            "res.partner",
            [("ref", "=", ref)],
            {
                "name": name,
                "ref": ref,
                "company_type": "company",
                "country_id": country.id,
                "city": city,
                "zip": zip_code,
                "company_id": company.id,
            },
            "contact %s" % ref,
            {"name": name, "company_type": "company", "country_id": country.id, "city": city, "zip": zip_code, "company_id": company.id},
        )

    product_rows = [
        ("TV-SN01", "TV Serial Product A", "TV-BC-SN01", "serial"),
        ("TV-SN02", "TV Serial Product B", "TV-BC-SN02", "serial"),
        ("TV-LOT01", "TV Lot Product A", "TV-BC-LOT01", "lot"),
        ("TV-LOT02", "TV Lot Product B", "TV-BC-LOT02", "lot"),
        ("TV-QTY01", "TV Quantity Product A", "TV-BC-QTY01", "none"),
        ("TV-QTY02", "TV Quantity Product B", "TV-BC-QTY02", "none"),
    ]
    products = {}
    for default_code, name, barcode, tracking in product_rows:
        barcode_owner = env["product.product"].sudo().search([("barcode", "=", barcode)], limit=1)
        if barcode_owner and barcode_owner.default_code != default_code:
            fail("product barcode %s is already assigned to %s" % (barcode, barcode_owner.display_name))
        products[default_code] = get_or_create(
            "product.template",
            [("default_code", "=", default_code)],
            {
                "name": name,
                "default_code": default_code,
                "barcode": barcode,
                "is_storable": True,
                "tracking": tracking,
                "uom_id": unit.id,
                "uom_po_id": unit.id,
                "company_id": company.id,
            },
            "product %s" % default_code,
            {
                "name": name,
                "barcode": barcode,
                "is_storable": True,
                "tracking": tracking,
                "uom_id": unit.id,
                "uom_po_id": unit.id,
                "company_id": company.id,
            },
        )

    warehouse_rows = [
        ("TV Rotterdam Warehouse", "TVRT"),
        ("TV Backup Warehouse", "TVBK"),
    ]
    warehouses = {}
    for name, code in warehouse_rows:
        warehouses[code] = get_or_create(
            "stock.warehouse",
            [("code", "=", code), ("company_id", "=", company.id)],
            {"name": name, "code": code, "company_id": company.id},
            "warehouse %s" % code,
            {"name": name, "company_id": company.id},
        )

    location_rows = [
        ("PAL-A01", "TV-LOC-A01", "TVRT"),
        ("PAL-A02", "TV-LOC-A02", "TVRT"),
        ("NON-B01", "TV-LOC-B01", "TVRT"),
        ("NON-B02", "TV-LOC-B02", "TVRT"),
        ("EX-C01", "TV-LOC-C01", "TVBK"),
    ]
    locations = {}
    for name, barcode, warehouse_code in location_rows:
        warehouse = warehouses[warehouse_code]
        locations[barcode] = get_or_create(
            "stock.location",
            [("barcode", "=", barcode)],
            {
                "name": name,
                "barcode": barcode,
                "usage": "internal",
                "location_id": warehouse.lot_stock_id.id,
                "company_id": company.id,
            },
            "location %s" % barcode,
            {"name": name, "usage": "internal", "location_id": warehouse.lot_stock_id.id, "company_id": company.id},
        )

    package_codes = ["TV-P001", "TV-P002", "TV-P003", "TV-P004", "TV-P005"]
    for code in package_codes:
        package = get_or_create(
            "stock.quant.package",
            [("name", "=", code)],
            {"name": code},
            "package %s" % code,
            {"name": code},
        )
        if package.quant_ids:
            fail("package %s already contains inventory; TV-02 seed data must be empty" % code)

    lot_rows = []
    serial_ranges = {
        "TV-SN01": [("TV-SNA-", 1, 12), ("TV-SNA-", 21, 28)],
        "TV-SN02": [("TV-SNB-", 1, 8), ("TV-SNB-", 21, 24)],
    }
    for default_code, ranges in serial_ranges.items():
        for prefix, start, end in ranges:
            lot_rows.extend((default_code, "%s%02d" % (prefix, serial)) for serial in range(start, end + 1))
    lot_rows.extend([
        ("TV-LOT01", "TV-LA-01"),
        ("TV-LOT01", "TV-LA-02"),
        ("TV-LOT01", "TV-LA-03"),
        ("TV-LOT01", "TV-LA-04"),
        ("TV-LOT02", "TV-LB-01"),
        ("TV-LOT02", "TV-LB-02"),
        ("TV-LOT02", "TV-LB-03"),
    ])
    for default_code, lot_name in lot_rows:
        product = products[default_code].product_variant_id
        same_name = env["stock.lot"].sudo().search([("name", "=", lot_name), ("product_id", "!=", product.id)], limit=1)
        if same_name:
            fail("lot/serial %s is already assigned to another product" % lot_name)
        get_or_create(
            "stock.lot",
            [("name", "=", lot_name), ("product_id", "=", product.id)],
            {"name": lot_name, "product_id": product.id, "company_id": company.id},
            "lot/serial %s" % lot_name,
            {"product_id": product.id, "company_id": company.id},
        )

    runtime_user_group = env.ref("pda_wms_builder_tv01.group_pda_runtime_user")
    runtime_admin_group = env.ref("pda_wms_builder_tv01.group_pda_runtime_admin")
    internal_group = env.ref("base.group_user")
    stock_user_group = env.ref("stock.group_stock_user")
    stock_manager_group = env.ref("stock.group_stock_manager")
    operator_groups = [internal_group, stock_user_group, runtime_user_group]
    supervisor_groups = [internal_group, stock_manager_group, runtime_admin_group]
    tv02_operator = env.ref("pda_wms_builder_tv02.group_tv02_operator", raise_if_not_found=False)
    tv02_supervisor = env.ref("pda_wms_builder_tv02.group_tv02_supervisor", raise_if_not_found=False)
    if tv02_operator:
        operator_groups.append(tv02_operator)
    if tv02_supervisor:
        supervisor_groups.append(tv02_supervisor)
    account_rows = [
        ("TV-OPERATOR-A", "tv.operator.a", operator_groups),
        ("TV-OPERATOR-B", "tv.operator.b", operator_groups),
        ("TV-SUPERVISOR", "tv.supervisor", supervisor_groups),
    ]
    for name, login, groups in account_rows:
        account = one_or_none("res.users", [("login", "=", login)], "test account %s" % login)
        if account:
            if account.name != name or account.company_id != company:
                fail("test account login %s is already used by a different user" % login)
            account.sudo().write({"groups_id": [(6, 0, [group.id for group in groups])]})
            counts["res.users"]["existing"] += 1
        else:
            values = {
                "name": name,
                "login": login,
                "email": "%s@example.invalid" % login,
                "company_id": company.id,
                "company_ids": [(6, 0, [company.id])],
                "groups_id": [(6, 0, [group.id for group in groups])],
            }
            account = env["res.users"].sudo().with_context(no_reset_password=True).create(values)
            counts["res.users"]["created"] += 1
        ids["res.users"].append(account.id)

    if "pda.tv02.operation" in env.registry.models:
        for model in ["pda.tv02.operation", "pda.tv02.plan.line", "pda.tv02.barcode.map", "pda.tv02.js.plugin", "pda.tv02.page"]:
            init_bucket(model)

        page_rows = env["pda.tv02.page"].sudo()._load_default_json_pages()
        counts["pda.tv02.page"]["created"] = sum(1 for row in page_rows.values() if row["created"])
        counts["pda.tv02.page"]["existing"] = len(page_rows) - counts["pda.tv02.page"]["created"]
        ids["pda.tv02.page"].extend(row["id"] for row in page_rows.values())

        plugin_specs = [
            ("tv02_positive_quantity", "Positive quantity check", "validator",
             "return { valid: Number(value) > 0 && Number.isFinite(Number(value)), message: 'Enter a quantity greater than zero.' };"),
            ("tv02_clean_lot", "Lot identifier check", "validator",
             "const text = String(value || '').trim(); return { valid: text.length > 0 && text.length <= 128, message: 'Enter a valid Lot/SN.' };"),
        ]
        for key, name, category, code in plugin_specs:
            plugin = get_or_create(
                "pda.tv02.js.plugin", [("key", "=", key)],
                {"key": key, "name": name, "category": category, "code": code,
                 "metadata": {"contract": "value, params, context -> {valid, message}"}, "timeout_ms": 150},
                "JavaScript plugin %s" % key,
                {"name": name, "category": category, "code": code, "timeout_ms": 150},
            )

        gtin = "09506000134352"
        gtin_map = get_or_create(
            "pda.tv02.barcode.map", [("gtin", "=", gtin)],
            {"name": "TV-LOT01 GS1 test identifier", "gtin": gtin,
             "product_id": products["TV-LOT01"].product_variant_id.id},
            "GS1 mapping %s" % gtin,
            {"name": "TV-LOT01 GS1 test identifier", "product_id": products["TV-LOT01"].product_variant_id.id},
        )

        operations = env["pda.tv02.operation"].sudo()
        locations_by_barcode = {code: locations[code] for code in locations}
        packages_by_code = {code: env["stock.quant.package"].sudo().search([("name", "=", code)], limit=1) for code in package_codes}
        products_by_code = {code: template.product_variant_id for code, template in products.items()}
        lots_by_name = {(lot.product_id.default_code, lot.name): lot for lot in env["stock.lot"].sudo().search([("product_id", "in", [product.id for product in products_by_code.values()])])}

        def serial_plan(rows, location_code, package_code, product_code, prefix, first, last):
            for serial in range(first, last + 1):
                rows.append((location_code, package_code, product_code, "%s%02d" % (prefix, serial), 1))

        pallet_rows = []
        serial_plan(pallet_rows, "TV-LOC-A01", "TV-P001", "TV-SN01", "TV-SNA-", 1, 5)
        pallet_rows += [
            ("TV-LOC-A01", "TV-P001", "TV-LOT01", "TV-LA-01", 15),
            ("TV-LOC-A01", "TV-P001", "TV-LOT01", "TV-LA-02", 20),
            ("TV-LOC-A01", "TV-P001", "TV-QTY01", None, 30),
        ]
        serial_plan(pallet_rows, "TV-LOC-A01", "TV-P002", "TV-SN01", "TV-SNA-", 6, 8)
        pallet_rows.append(("TV-LOC-A01", "TV-P002", "TV-LOT02", "TV-LB-01", 12))
        serial_plan(pallet_rows, "TV-LOC-A02", "TV-P003", "TV-SN02", "TV-SNB-", 1, 4)
        pallet_rows.append(("TV-LOC-A02", "TV-P003", "TV-QTY02", None, 25))
        serial_plan(pallet_rows, "TV-LOC-A02", "TV-P004", "TV-SN01", "TV-SNA-", 9, 12)
        pallet_rows.append(("TV-LOC-A02", "TV-P004", "TV-LOT02", "TV-LB-02", 18))

        nonpallet_rows = []
        serial_plan(nonpallet_rows, "TV-LOC-B01", None, "TV-SN01", "TV-SNA-", 21, 24)
        nonpallet_rows += [
            ("TV-LOC-B01", None, "TV-LOT01", "TV-LA-03", 15),
            ("TV-LOC-B01", None, "TV-LOT01", "TV-LA-04", 10),
            ("TV-LOC-B01", None, "TV-QTY01", None, 20),
        ]
        serial_plan(nonpallet_rows, "TV-LOC-B02", None, "TV-SN01", "TV-SNA-", 25, 28)
        serial_plan(nonpallet_rows, "TV-LOC-B02", None, "TV-SN02", "TV-SNB-", 21, 24)
        nonpallet_rows += [
            ("TV-LOC-B02", None, "TV-LOT02", "TV-LB-03", 12),
            ("TV-LOC-B02", None, "TV-QTY02", None, 25),
        ]

        def seed_operation(code, name, specs, expected_total):
            operation = get_or_create(
                "pda.tv02.operation", [("code", "=", code)],
                {"name": name, "code": code, "company_id": company.id},
                "operation %s" % code, {"name": name, "company_id": company.id},
            )
            expected = {}
            for location_code, package_code, product_code, lot_name, quantity in specs:
                location = locations_by_barcode[location_code]
                package = packages_by_code[package_code] if package_code else False
                product = products_by_code[product_code]
                lot = lots_by_name.get((product_code, lot_name)) if lot_name else False
                if lot_name and not lot:
                    fail("missing planned Lot/SN %s for %s" % (lot_name, product_code))
                key = "%s|%s|%s|%s" % (location.id, package.id if package else 0, product.id, lot.id if lot else 0)
                expected[key] = {"operation_id": operation.id, "location_id": location.id,
                                 "package_id": package.id if package else False, "product_id": product.id,
                                 "lot_id": lot.id if lot else False, "quantity": quantity}
            if sum(row["quantity"] for row in expected.values()) != expected_total:
                fail("operation %s plan total does not match %s" % (code, expected_total))
            existing = env["pda.tv02.plan.line"].sudo().search([("operation_id", "=", operation.id)])
            existing_by_key = {line.scope_key: line for line in existing}
            if existing:
                if set(existing_by_key) != set(expected):
                    fail("operation %s has a different existing plan; no plan rows were changed" % code)
                for key, values in expected.items():
                    line = existing_by_key[key]
                    if abs(line.quantity - values["quantity"]) > 1e-6:
                        fail("operation %s plan line %s has an unexpected quantity" % (code, key))
                counts["pda.tv02.plan.line"]["existing"] += len(existing)
                ids["pda.tv02.plan.line"].extend(existing.ids)
            else:
                created = env["pda.tv02.plan.line"].sudo().create(list(expected.values()))
                counts["pda.tv02.plan.line"]["created"] += len(created)
                ids["pda.tv02.plan.line"].extend(created.ids)
            return operation

        seed_operation("TV-OP-P01", "TV-02 Pallet Simulation", pallet_rows, 136)
        seed_operation("TV-OP-N01", "TV-02 Non-Pallet Simulation", nonpallet_rows, 94)

    # A final assertion prevents this initializer from being mistaken for stock setup.
    if env["stock.quant"].sudo().search_count([("product_id", "in", [p.product_variant_id.id for p in products.values()])]):
        fail("TV products unexpectedly have stock quants; initializer does not touch inventory")

    env.cr.commit()
    print("TV02_MASTER_DATA_OK %s" % json.dumps({"company_id": company.id, "counts": counts, "ids": ids}, sort_keys=True))
except Exception:
    env.cr.rollback()
    raise
