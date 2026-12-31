import json
from pathlib import Path

from odoo.tests.common import TransactionCase


class TestPdaBuilderWmsExtension(TransactionCase):
    def test_formal_addon_component_and_plugin_catalogs_are_discoverable(self):
        components = self.env['pda.wms.builder.component.descriptor'].search([
            ('active', '=', True), ('key', 'in', [
                'ProductTrackingInput', 'OperationSummary', 'RecordEditor', 'PlanFactBoard',
                'SourceTargetContext', 'PalletContent', 'ProductQuantityInput',
            ]),
        ])
        self.assertEqual(set(components.mapped('key')), {
            'ProductTrackingInput', 'OperationSummary', 'RecordEditor', 'PlanFactBoard',
            'SourceTargetContext', 'PalletContent', 'ProductQuantityInput',
        })
        exported = self.env['pda.wms.builder.runtime.service'].get_plugin_descriptors()
        self.assertTrue(exported)
        self.assertTrue(all(item['descriptor'].get('apiVersion') == '1' for item in exported))
        self.assertEqual({item['kind'] for item in exported}, {
            'validator', 'condition', 'local_action', 'parser', 'merge_strategy',
            'compare_strategy', 'orm_action',
        })

    def test_two_json_pages_reuse_one_component_and_validate_plugin_contracts(self):
        config_path = Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'wms_tracking_pages.json'
        definition = json.loads(config_path.read_text(encoding='utf-8'))
        pages = definition['pages']
        self.assertEqual(len(pages), 3)
        serial = pages[0]['page']['regions']['content'][0]
        lot = pages[1]['page']['regions']['content'][0]
        self.assertEqual(serial['type'], 'ProductTrackingInput')
        self.assertEqual(lot['type'], 'ProductTrackingInput')
        self.assertNotEqual(serial['props'], lot['props'])

        validator = self.env['pda.wms.builder.definition.validator']
        result = validator.validate_application(None, definition, mode='publish')
        self.assertTrue(result['valid'], result['issues'])
        self.assertIn('ProductTrackingInput', result['dependencies']['components'])
        self.assertIn('ProductQuantityInput', result['dependencies']['components'])
        self.assertIn('beesmart_wms.compare_quantity', result['dependencies']['plugins'])
        quantity_nodes = pages[2]['page']['regions']['content']
        self.assertEqual([node['props']['product']['tracking'] for node in quantity_nodes],
                         ['serial', 'lot', 'none'])
        self.assertEqual({node['type'] for node in quantity_nodes}, {'ProductQuantityInput'})

    def test_plugin_parameter_schema_rejects_unknown_and_invalid_values(self):
        config_path = Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'wms_tracking_pages.json'
        definition = json.loads(config_path.read_text(encoding='utf-8'))
        validator = self.env['pda.wms.builder.definition.validator']
        unknown_parameter = json.loads(json.dumps(definition))
        unknown_parameter['pages'][2]['page']['regions']['content'][0]['events']['confirm']['validators'][0]['params']['maxQty'] = 50
        result = validator.validate_application(None, unknown_parameter, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('UNKNOWN_PLUGIN_PARAMETER', {item['code'] for item in result['issues']})

        invalid_type = json.loads(json.dumps(definition))
        invalid_type['pages'][2]['page']['regions']['content'][0]['events']['confirm']['validators'][0]['params']['min'] = '1'
        result = validator.validate_application(None, invalid_type, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('INVALID_PLUGIN_PARAMETER_TYPE', {item['code'] for item in result['issues']})

        missing_required = json.loads(json.dumps(definition))
        condition = missing_required['pages'][1]['page']['regions']['content'][2]['visibleWhen']
        condition['params'] = {}
        result = validator.validate_application(None, missing_required, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('MISSING_PLUGIN_PARAMETER', {item['code'] for item in result['issues']})

    def test_page_definition_rejects_missing_and_incompatible_plugins(self):
        config_path = Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'wms_tracking_pages.json'
        definition = json.loads(config_path.read_text(encoding='utf-8'))
        validator = self.env['pda.wms.builder.definition.validator']

        missing = json.loads(json.dumps(definition))
        missing['pages'][1]['page']['regions']['content'][1]['props']['parsers'][0]['key'] = 'not.installed'
        result = validator.validate_application(None, missing, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('UNKNOWN_PLUGIN', {item['code'] for item in result['issues']})

        incompatible = json.loads(json.dumps(definition))
        incompatible['pages'][1]['page']['regions']['content'][1]['props']['parsers'][0]['version'] = '99.0'
        result = validator.validate_application(None, incompatible, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('INCOMPATIBLE_PLUGIN_VERSION', {item['code'] for item in result['issues']})

    def test_component_child_contract_rejects_undeclared_children(self):
        config_path = Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'wms_tracking_pages.json'
        definition = json.loads(config_path.read_text(encoding='utf-8'))
        definition['pages'][0]['page']['regions']['content'][0]['children'] = [{
            'id': 'illegal', 'type': 'PlanFactBoard', 'componentVersion': '1.0',
            'props': {}, 'bindings': {}, 'events': {},
        }]
        result = self.env['pda.wms.builder.definition.validator'].validate_application(None, definition, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('CHILDREN_NOT_ALLOWED', {item['code'] for item in result['issues']})
