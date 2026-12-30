{
    "name": "PDA WMS Builder TV-03 Business Integration",
    "summary": "Isolated WorldDepot inbound integration experiment",
    "version": "18.0.1.0.10",
    "category": "Inventory/Warehouse",
    "license": "LGPL-3",
    "depends": [
        "worlddepot",
        "pda_wms_builder_tv02_extension",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/action_registry.xml",
        "data/pages.xml",
        "views/menu.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pda_wms_builder_tv03_extension/static/src/js/tv03_plugins.js",
        ],
        "web.assets_unit_tests": [
            "pda_wms_builder_tv03_extension/static/tests/**/*.test.js",
        ],
    },
    "installable": True,
    "application": True,
}
