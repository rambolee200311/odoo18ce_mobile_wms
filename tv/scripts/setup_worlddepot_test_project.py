"""Prepare a non-production World Depot project for PDA integration tests.

Run from the repository root:

    PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin shell \
      --shell-interface=python \
      -c "$HOME/Library/Application Support/Odoo/pda_tv01_5555.conf" \
      --no-http < tv/scripts/setup_worlddepot_test_project.py

The shared non-production configuration targets pda_tv01 on PostgreSQL 5555.
This is a historical TV setup script; do not rerun it during CC work unless
the specific data operation has been separately authorized.

This script changes stock feature settings and creates only a dedicated test
warehouse and project. It does not create or validate orders and does not alter
stock quants.
"""

from odoo.exceptions import UserError


def require_module(name, expected_state):
    module = env["ir.module.module"].sudo().search([("name", "=", name)], limit=1)
    if not module or module.state != expected_state:
        state = module.state if module else "not listed"
        raise UserError("Expected module %s to be %s, got %s" % (name, expected_state, state))
    return module


require_module("worlddepot", "installed")
stock_barcode = env["ir.module.module"].sudo().search([("name", "=", "stock_barcode")], limit=1)
if stock_barcode and stock_barcode.state == "installed":
    raise UserError("stock_barcode must remain uninstalled for this test setup")

# These settings are represented by Odoo's standard implied groups. Apply the
# same group implication that the Settings wizard uses, explicitly, so the
# saved state is visible to a fresh registry/session. Do not enable Barcode
# Scanner or install stock_barcode.
settings_model = env["res.config.settings"].sudo()
inventory_options = [
    "group_stock_multi_locations",
    "group_stock_adv_location",
    "group_stock_tracking_lot",
    "group_stock_production_lot",
    "group_stock_packaging",
    "group_uom",
]
for field_name in inventory_options:
    field = settings_model._fields[field_name]
    implied_group = env.ref(field.implied_group).sudo()
    group_xmlids = (getattr(field, "group", None) or "base.group_user").split(",")
    for group_xmlid in group_xmlids:
        env.ref(group_xmlid).sudo()._apply_group(implied_group)

company = env.company
warehouse_model = env["stock.warehouse"].sudo()
warehouse = warehouse_model.search([("code", "=", "PDAW"), ("company_id", "=", company.id)], limit=2)
if len(warehouse) > 1:
    raise UserError("More than one warehouse uses reserved test code PDAW")
warehouse_values = {
    "name": "PDA WMS Validation Warehouse",
    "code": "PDAW",
    "company_id": company.id,
    "reception_steps": "three_steps",
    "delivery_steps": "pick_pack_ship",
}
if warehouse:
    warehouse.write(warehouse_values)
else:
    warehouse = warehouse_model.create(warehouse_values)

owner = env["res.partner"].sudo().search([("ref", "=", "TV-C001")], limit=1)
product = env["product.product"].sudo().search([("default_code", "=", "TV-LOT01")], limit=1)
if not owner or not product:
    raise UserError("TV test owner or TV-LOT01 product is missing; seed the TV-02 master data first")

project_name = "PDA WMS Business Integration Test"
project_model = env["project.project"].sudo()
project = project_model.search([("name", "=", project_name)], limit=2)
if len(project) > 1:
    raise UserError("More than one project uses reserved test name %s" % project_name)

test_users = env["res.users"].sudo().search([("login", "in", ["tv.operator.a", "tv.operator.b", "tv.supervisor"])])
project_values = {
    "name": project_name,
    "company_id": company.id,
    "category": product.product_tmpl_id.categ_id.id,
    "owner": owner.id,
    "warehouse": warehouse.id,
    "inbound_pick_type": warehouse.in_type_id.id,
    # World Depot's outbound order starts from the first internal pick step.
    "outbound_pick_type": warehouse.pick_type_id.id,
    "allowed_user_ids": [(6, 0, test_users.ids)],
    "charge_of_pallet": True,
    "is_check_origin_doc": True,
    "package_generation_mode": "inbound",
    "pallet_structure_mode": "known",
    "stock_report_date_mode": "business",
    "barcode_scan_mode": "custom",
}
if project:
    project.write(project_values)
else:
    project = project_model.create(project_values)

# Re-read settings after implied-group changes to record their effective state.
effective = settings_model.create({})
for field in inventory_options:
    if not effective[field]:
        raise UserError("Inventory option %s did not become enabled" % field)

print("WORLDEPOT", env["ir.module.module"].sudo().search([("name", "=", "worlddepot")], limit=1).state)
print("STOCK_BARCODE", stock_barcode.state if stock_barcode else "not listed", "(not installed)")
print("INVENTORY_OPTIONS", {field: effective[field] for field in [
    "group_stock_multi_locations",
    "group_stock_adv_location",
    "group_stock_tracking_lot",
    "group_stock_production_lot",
    "group_stock_packaging",
    "group_uom",
]})
print("WAREHOUSE", warehouse.id, warehouse.name, warehouse.code, warehouse.reception_steps, warehouse.delivery_steps)
print("PICKING_TYPES", warehouse.in_type_id.display_name, warehouse.qc_type_id.display_name, warehouse.int_type_id.display_name,
      warehouse.pick_type_id.display_name, warehouse.pack_type_id.display_name, warehouse.out_type_id.display_name)
print("PROJECT", project.id, project.name, "owner=", project.owner.display_name,
      "warehouse=", project.warehouse.display_name, "inbound=", project.inbound_pick_type.display_name,
      "outbound=", project.outbound_pick_type.display_name, "scanner=", project.barcode_scan_mode,
      "allowed_test_users=", test_users.mapped("login"))
print("TEST_ORDERS", "not created; no stock quant changes")

# Odoo's shell does not implicitly commit scripts piped through stdin.
env.cr.commit()
