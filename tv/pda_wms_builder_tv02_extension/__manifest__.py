{
    "name": "PDA WMS Builder TV-02 Independent Extension",
    "summary": "Independent cycle-count components, plugins and simulated ORM work",
    "version": "18.0.1.0.2",
    "category": "Inventory/Warehouse",
    "license": "LGPL-3",
    "depends": ["web", "stock", "pda_wms_builder_tv01", "pda_wms_builder_tv02"],
    "data": [
        "security/ir.model.access.csv",
        "data/action_registry.xml",
        "data/views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pda_wms_builder_tv02_extension/static/src/js/cycle_count_plugins.js",
            "pda_wms_builder_tv02_extension/static/src/js/cycle_count_components.js",
            "pda_wms_builder_tv02_extension/static/src/js/custom_script_sandbox.js",
            "pda_wms_builder_tv02_extension/static/src/xml/cycle_count_components.xml",
            "pda_wms_builder_tv02_extension/static/src/scss/cycle_count.scss",
        ],
        "web.assets_unit_tests": [
            "pda_wms_builder_tv01/static/src/js/barcode_runtime_base.js",
            "pda_wms_builder_tv01/static/src/js/runtime.js",
            "pda_wms_builder_tv02_extension/static/src/xml/cycle_count_components.xml",
            "pda_wms_builder_tv02_extension/static/tests/**/*.test.js",
        ],
    },
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": True,
}
