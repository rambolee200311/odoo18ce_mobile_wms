{
    "name": "PDA WMS Builder TV-02",
    "summary": "Nested, continuous WMS work simulation on the shared PDA runtime",
    "version": "18.0.2.0.5",
    "category": "Inventory/Warehouse",
    "license": "LGPL-3",
    "depends": ["web", "stock", "pda_wms_builder_tv01"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/action_registry.xml",
        "data/views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pda_wms_builder_tv02/static/src/js/wms_plugins.js",
            "pda_wms_builder_tv02/static/src/js/custom_js_sandbox.js",
            "pda_wms_builder_tv02/static/src/js/wms_components.js",
            "pda_wms_builder_tv02/static/src/xml/wms_components.xml",
            "pda_wms_builder_tv02/static/src/scss/wms_components.scss",
        ],
        "web.assets_tests": [
            "pda_wms_builder_tv02/static/tests/**/*.js",
        ],
    },
    "installable": True,
    "application": True,
}
