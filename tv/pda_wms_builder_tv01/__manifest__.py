{
    "name": "PDA WMS Builder TV-01",
    "summary": "Configuration-driven PDA runtime feasibility experiment",
    "version": "18.0.1.0.2",
    "category": "Inventory/Warehouse",
    "license": "LGPL-3",
    "depends": ["web", "stock"],
    "data": [
        "security/pda_runtime_security.xml",
        "security/ir.model.access.csv",
        "data/action_registry.xml",
        "data/pages.xml",
        "views/pda_runtime_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pda_wms_builder_tv01/static/src/js/barcode_runtime_base.js",
            "pda_wms_builder_tv01/static/src/js/components.js",
            "pda_wms_builder_tv01/static/src/js/runtime.js",
            "pda_wms_builder_tv01/static/src/js/main.js",
            "pda_wms_builder_tv01/static/src/js/actions.js",
            "pda_wms_builder_tv01/static/src/xml/runtime.xml",
            "pda_wms_builder_tv01/static/src/scss/runtime.scss",
        ],
        "web.assets_tests": [
            "pda_wms_builder_tv01/static/tests/**/*.js",
        ],
    },
    "installable": True,
    "application": True,
}
