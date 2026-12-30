"""Idempotently seed isolated TV-03 real-business integration fixtures.

Run from the repository root against the existing pda_tv01 test database:

  PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin shell \
    --shell-interface=python \
    -c "$HOME/Library/Application Support/Odoo/pda_tv01_5555.conf" \
    --no-http < tv/scripts/init_tv03_master_data.py

The shared non-production configuration targets pda_tv01 on PostgreSQL 5555.
This is a historical TV initializer; do not rerun it during CC work unless
the specific data operation has been separately authorized.

The script creates no stock.quant rows and does not write production data.
"""

from datetime import date

from odoo.exceptions import UserError


def required(model_name, domain, description):
    records = env[model_name].sudo().search(domain, limit=2)
    if len(records) != 1:
        raise UserError("Expected one %s; found %s" % (description, len(records)))
    return records


def require_module(name, state):
    module = required("ir.module.module", [("name", "=", name)], "module %s" % name)
    if module.state != state:
        raise UserError("Module %s must be %s, got %s" % (name, state, module.state))
    return module


require_module("worlddepot", "installed")
require_module("pda_wms_builder_tv01", "installed")
require_module("pda_wms_builder_tv02_extension", "installed")
warehouse = required("stock.warehouse", [("code", "=", "PDAW")], "PDA WMS validation warehouse")
category = required("product.category", [("name", "=", "All")], "stockable product category")
country = env["res.country"].sudo().search([("code", "=", "NL")], limit=1)
products = {
    "TV-SN01": required("product.product", [("default_code", "=", "TV-SN01")], "TV-SN01 product"),
    "TV-LOT01": required("product.product", [("default_code", "=", "TV-LOT01")], "TV-LOT01 product"),
    "TV-QTY01": required("product.product", [("default_code", "=", "TV-QTY01")], "TV-QTY01 product"),
}
users = env["res.users"].sudo().search([("login", "in", ["tv.operator.a", "tv.operator.b", "tv.supervisor"])])
if set(users.mapped("login")) != {"tv.operator.a", "tv.operator.b", "tv.supervisor"}:
    raise UserError("TV-02 operator A/B and supervisor test accounts are required")

project_model = env["project.project"].sudo()
partner_model = env["res.partner"].sudo()
order_model = env["world.depot.inbound.order"].sudo()
prepared = []

customers = [
    {
        "code": "TV03-C001",
        "owner_name": "TV03 Customer A · Separate Labels",
        "project_name": "PDA WMS TV03 Customer A",
        "reference": "TV03-REC-A-001",
        "container": "TV03-A-001",
        "serials": ["TV-SNA-01", "TV-SNA-02"],
        "lot": "TV-LA-01",
    },
    {
        "code": "TV03-C002",
        "owner_name": "TV03 Customer B · Composite Labels",
        "project_name": "PDA WMS TV03 Customer B",
        "reference": "TV03-REC-B-001",
        "container": "TV03-B-001",
        "serials": ["TV-SNA-21", "TV-SNA-22"],
        "lot": "TV-LA-03",
    },
    {
        "code": "TV03-C001",
        "owner_name": "TV03 Customer A · Separate Labels",
        "project_name": "PDA WMS TV03 Customer A",
        "reference": "TV03-REC-A-002",
        "container": "TV03-A-002",
        "serials": ["TV-SNA-03", "TV-SNA-04"],
        "lot": "TV-LA-02",
    },
    {
        "code": "TV03-C002",
        "owner_name": "TV03 Customer B · Composite Labels",
        "project_name": "PDA WMS TV03 Customer B",
        "reference": "TV03-REC-B-002",
        "container": "TV03-B-002",
        "serials": ["TV-SNA-05", "TV-SNA-06"],
        "lot": "TV-LA-04",
    },
    {
        "code": "TV03-C001",
        "owner_name": "TV03 Customer A · Separate Labels",
        "project_name": "PDA WMS TV03 Customer A",
        "reference": "TV03-REC-A-003",
        "container": "TV03-A-003",
        "serials": ["TV-SNA-07", "TV-SNA-08"],
        "lot": "TV-LA-05",
    },
    {
        "code": "TV03-C002",
        "owner_name": "TV03 Customer B · Composite Labels",
        "project_name": "PDA WMS TV03 Customer B",
        "reference": "TV03-REC-B-003",
        "container": "TV03-B-003",
        "serials": ["TV-SNA-09", "TV-SNA-10"],
        "lot": "TV-LA-06",
    },
]

for customer in customers:
    owner = partner_model.search([("ref", "=", customer["code"])], limit=2)
    if len(owner) > 1:
        raise UserError("Duplicate reserved owner key %s" % customer["code"])
    if not owner:
        owner = partner_model.create({
            "name": customer["owner_name"],
            "ref": customer["code"],
            "company_type": "company",
            "country_id": country.id if country else False,
            "city": "Rotterdam",
            "zip": "3089 TV",
        })

    project = project_model.search([("name", "=", customer["project_name"])], limit=2)
    if len(project) > 1:
        raise UserError("Duplicate reserved project name %s" % customer["project_name"])
    project_values = {
        "name": customer["project_name"],
        "company_id": env.company.id,
        "category": category.id,
        "owner": owner.id,
        "warehouse": warehouse.id,
        "inbound_pick_type": warehouse.in_type_id.id,
        "outbound_pick_type": warehouse.pick_type_id.id,
        "allowed_user_ids": [(6, 0, users.ids)],
        "charge_of_pallet": True,
        "is_check_origin_doc": False,
        "package_generation_mode": "inbound",
        "pallet_structure_mode": "known",
        "stock_report_date_mode": "business",
        "barcode_scan_mode": "custom",
    }
    if project:
        project.write(project_values)
    else:
        project = project_model.create(project_values)

    order = order_model.search([
        ("project", "=", project.id),
        ("reference", "=", customer["reference"]),
        ("state", "!=", "cancel"),
    ], limit=2)
    if len(order) > 1:
        raise UserError("Duplicate reserved inbound reference %s" % customer["reference"])
    if not order:
        order_lines = []
        serial_product = products["TV-SN01"]
        order_lines.append((0, 0, {
            "pallets": 1,
            "pallet_no": "TV03-P-%s" % customer["reference"][-3:],
            "product_id": serial_product.id,
            "product_serial_number_ids": [(0, 0, {"serial_number": serial}) for serial in customer["serials"]],
            "inbound_order_product_pallet_ids": [(0, 0, {
                "product_id": serial_product.id,
                "quantity": len(customer["serials"]),
            })],
        }))
        order_lines.append((0, 0, {
            "pallets": 1,
            "pallet_no": "TV03-P-LOT-%s" % customer["reference"][-3:],
            "inbound_order_product_pallet_ids": [(0, 0, {
                "product_id": products["TV-LOT01"].id,
                "quantity": 5,
            })],
        }))
        order_lines.append((0, 0, {
            "pallets": 1,
            "pallet_no": "TV03-P-QTY-%s" % customer["reference"][-3:],
            "inbound_order_product_pallet_ids": [(0, 0, {
                "product_id": products["TV-QTY01"].id,
                "quantity": 3,
            })],
        }))
        order = order_model.create({
            "type": "inbound",
            "date": date.today(),
            "a_date": date.today(),
            "project": project.id,
            "pick_type": warehouse.in_type_id.id,
            "warehouse": warehouse.id,
            "reference": customer["reference"],
            "cntr_no": customer["container"],
            "is_scan_sn": True,
            "inbound_order_product_ids": order_lines,
        })
    lot = env["stock.lot"].sudo().search([
        ("name", "=", customer["lot"]), ("product_id", "=", products["TV-LOT01"].id),
    ], limit=2)
    if len(lot) > 1:
        raise UserError("Duplicate reserved TV-03 LOT master %s" % customer["lot"])
    if not lot:
        env["stock.lot"].sudo().create({
            "name": customer["lot"], "product_id": products["TV-LOT01"].id,
        })
    prepared.append({
        "owner_id": owner.id,
        "project_id": project.id,
        "order_id": order.id,
        "state": order.state,
        "reference": order.reference,
        "serials": customer["serials"],
        "lot": customer["lot"],
    })

# Assert the serial labels refer to existing stock.lot master data for the
# actual serial-tracked product; do not create stock or duplicate serials here.
for row in prepared:
    missing = env["stock.lot"].sudo().search_count([
        ("product_id", "=", products["TV-SN01"].id),
        ("name", "in", row["serials"]),
    ])
    if missing != len(row["serials"]):
        raise UserError("One or more TV-03 serial master records are missing")
    lot_count = env["stock.lot"].sudo().search_count([
        ("product_id", "=", products["TV-LOT01"].id), ("name", "=", row["lot"]),
    ])
    if lot_count != 1:
        raise UserError("TV-03 LOT master is missing or duplicated: %s" % row["lot"])

print("TV03_TEST_FIXTURES", prepared)
print("TV03_STOCK_QUANTS", env["stock.quant"].sudo().search_count([]))
env.cr.commit()

