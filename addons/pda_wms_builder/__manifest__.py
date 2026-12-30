# -*- coding: utf-8 -*-
{
    'name': 'BeeSmart PDA Builder',
    'summary': 'Application configuration and publication foundation for PDA Builder',
    'version': '18.0.1.0.1',
    'category': 'Operations',
    'author': 'beesmart group',
    'website': 'https://beesmart.group',
    'license': 'LGPL-3',
    'depends': ['base', 'web'],
    'data': [
        'security/pda_wms_builder_security.xml',
        'security/ir.model.access.csv',
        'views/pda_wms_builder_views.xml',
    ],
    'application': True,
    'installable': True,
}
