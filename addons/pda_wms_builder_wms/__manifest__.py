# -*- coding: utf-8 -*-
{
    'name': 'BeeSmart PDA Builder WMS Components',
    'summary': 'Reusable WMS composite components and trusted runtime plugins',
    'version': '18.0.1.0.2',
    'category': 'Operations',
    'author': 'beesmart group',
    'license': 'LGPL-3',
    'depends': ['pda_wms_builder'],
    'data': [
        'data/wms_component_descriptors.xml',
        'data/wms_plugin_descriptors.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'pda_wms_builder_wms/static/src/js/wms_components.js',
            'pda_wms_builder_wms/static/src/xml/wms_components.xml',
            'pda_wms_builder_wms/static/src/scss/wms_components.scss',
        ],
        'web.assets_unit_tests': [
            'pda_wms_builder_wms/static/src/js/wms_components.js',
            'pda_wms_builder_wms/static/src/xml/wms_components.xml',
            'pda_wms_builder_wms/static/tests/**/*.test.js',
        ],
    },
    'installable': True,
    'application': False,
}
