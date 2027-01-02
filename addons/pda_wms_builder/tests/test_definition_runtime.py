import json
import re
from pathlib import Path

from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestPdaDefinitionRuntime(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = cls.env.ref('base.user_admin')
        cls.manager.sudo().write({
            'groups_id': [(4, cls.env.ref('pda_wms_builder.group_pda_builder_admin').id)],
        })
        cls.manager_env = cls.env(user=cls.manager.id)

    def _definition(self, **overrides):
        page = {
            'page': {
                'key': 'home',
                'title': {'en_US': 'Home'},
                'template': 'home',
                'regions': {
                    'header': [{
                        'id': 'page_header', 'type': 'PageHeader', 'componentVersion': '1.0',
                        'props': {'title': 'Home'}, 'bindings': {}, 'events': {},
                    }],
                    'content': [{
                        'id': 'scanner', 'type': 'ScanInput', 'componentVersion': '1.0',
                        'props': {'label': 'Scan'}, 'bindings': {},
                        'events': {'scan': {'calls': [{
                            'type': 'local', 'key': 'set',
                            'params': {'path': 'scanned', 'value': {'$event': 'value'}},
                        }]}},
                    }, {
                        'id': 'message', 'type': 'StatusMessage', 'componentVersion': '1.0',
                        'props': {'text': 'Ready', 'tone': 'info'}, 'bindings': {}, 'events': {},
                    }],
                    'actionBar': [],
                },
            },
            'variables': {'initial': {'state': {'scanned': ''}}},
            'events': {},
            'navigation': {},
            'references': {
                'components': ['PageHeader', 'ScanInput', 'StatusMessage'],
                'plugins': [], 'actions': [], 'scripts': [],
            },
        }
        app = {
            'protocolVersion': '1.0',
            'menus': [{
                'key': 'home_menu', 'title': {'en_US': 'Home'}, 'sequence': 10,
                'parentKey': None, 'targetPageKey': 'home',
            }],
            'pages': [page],
        }
        app.update(overrides)
        return app

    def _application(self, definition=None, publish=True):
        app = self.manager_env['pda.wms.builder.application'].create({'name': 'CC-02 Runtime Test'})
        app.action_save_draft(definition or self._definition(), expected_revision=0)
        if publish:
            app.action_publish()
        return app

    def test_trusted_descriptor_contract_is_used_by_validator(self):
        descriptors = self.manager_env['pda.wms.builder.component.descriptor'].search([
            ('active', '=', True), ('key', '=', 'ScanInput'), ('version', '=', '1.0'),
        ])
        self.assertEqual(len(descriptors), 1)
        contract = descriptors.export_contract()
        self.assertEqual(contract['registry_key'], 'beesmart_pda_builder.ScanInput')
        result = self.manager_env['pda.wms.builder.definition.validator'].validate_for_publish(
            self.manager_env['pda.wms.builder.application'], self._definition())
        self.assertTrue(result['valid'], result['issues'])
        self.assertIn({'kind': 'component', 'key': 'ScanInput', 'revision': '1.0',
                       'path': '$.pages[0].page.regions.content[0]'}, result['references'])

    def test_scan_input_event_metadata_is_available_to_builder_and_resolver(self):
        """事件契约必须从受信描述符目录流到 Builder 和 OWL Resolver。"""
        descriptor = self.manager_env['pda.wms.builder.component.descriptor'].search([
            ('active', '=', True), ('key', '=', 'ScanInput'), ('version', '=', '1.0'),
        ], limit=1)
        event = next((item for item in descriptor.descriptor_json.get('events', [])
                      if item.get('name') == 'scan'), None)
        self.assertEqual(event, {'name': 'scan', 'parameters': {'value': 'string', 'parsed': 'object'}})
        self.assertEqual(descriptor.descriptor_json.get('outputs'), ['scan.value', 'scan.parsed'])
        resolver_contract = next(item for item in self.manager_env[
            'pda.wms.builder.runtime.service'].get_component_descriptors()
            if item['key'] == 'ScanInput' and item['version'] == '1.0')
        self.assertEqual(resolver_contract['descriptor']['events'], descriptor.descriptor_json['events'])

    def test_descriptor_service_contract_matches_registered_owl_components(self):
        descriptors = self.manager_env['pda.wms.builder.runtime.service'].get_component_descriptors()
        source_path = Path(__file__).resolve().parents[1] / 'static' / 'src' / 'js' / 'runtime_components.js'
        source = source_path.read_text(encoding='utf-8')
        component_map = re.search(r'Object\.entries\(\{([\s\S]*?)\n\}\)', source)
        self.assertTrue(component_map, 'The trusted OWL component registration map must exist.')
        component_names = {
            name for part in component_map.group(1).split(',')
            if (name := part.strip()) and re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', name)
        }
        registered_keys = {'beesmart_pda_builder.' + name for name in component_names}
        # WMS addon 注册的组件同样属于受信总目录；核心实现集合只核对核心命名空间。
        core_descriptors = {item['registry_key'] for item in descriptors
                           if item['registry_key'].startswith('beesmart_pda_builder.')}
        self.assertEqual(core_descriptors, registered_keys)
        self.assertEqual(
            {(item['key'], item['version']) for item in descriptors},
            {(record.key, record.version) for record in self.manager_env[
                'pda.wms.builder.component.descriptor'].search([('active', '=', True)])},
        )

    def test_shipped_sample_matches_the_shared_schema_and_component_catalog(self):
        sample_path = Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'basic_application.json'
        with sample_path.open(encoding='utf-8') as sample_file:
            sample = json.load(sample_file)
        result = self.manager_env['pda.wms.builder.definition.validator'].validate_application(
            None, sample, mode='publish')
        self.assertTrue(result['valid'], result['issues'])
        self.assertEqual(len(result['references']), 5)

    def test_validator_rejects_unknown_or_mismatched_component_descriptor(self):
        definition = self._definition()
        definition['pages'][0]['page']['regions']['content'][0]['componentVersion'] = '9.0'
        result = self.manager_env['pda.wms.builder.definition.validator'].validate_application(
            None, definition, mode='publish')
        self.assertFalse(result['valid'])
        self.assertIn('UNKNOWN_COMPONENT', {item['code'] for item in result['issues']})

    def test_application_validation_checks_menu_and_cross_page_targets(self):
        definition = self._definition()
        definition['menus'][0]['targetPageKey'] = 'missing'
        definition['pages'][0]['navigation'] = {'targets': ['missing_too']}
        result = self.manager_env['pda.wms.builder.definition.validator'].validate_application(
            None, definition, mode='publish')
        codes = {item['code'] for item in result['issues']}
        self.assertIn('UNKNOWN_PAGE_TARGET', codes)

    def test_page_only_validation_warns_that_cross_page_checks_are_not_done(self):
        page = self._definition()['pages'][0]
        result = self.manager_env['pda.wms.builder.definition.validator'].validate_page(
            None, page, application_definition=None, mode='draft')
        self.assertTrue(result['valid'], result['issues'])
        self.assertIn('CROSS_PAGE_NOT_CHECKED', {item['code'] for item in result['warnings']})

    def test_runtime_loads_only_authorized_published_page_and_shared_descriptors(self):
        sample_path = Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'basic_application.json'
        sample = json.loads(sample_path.read_text(encoding='utf-8'))
        app = self._application(definition=sample)
        action = app.action_open_runtime()
        self.assertEqual(action['tag'], 'pda_wms_builder.runtime')
        self.assertEqual(action['params']['page_key'], 'home')
        result = self.manager_env['pda.wms.builder.runtime.service'].get_published_page(
            app.stable_key, 'home')
        self.assertEqual(result['application']['key'], app.stable_key)
        self.assertEqual(result['page']['page']['key'], 'home')
        self.assertEqual(
            {(item['key'], item['version'], item['registry_key']) for item in result['component_descriptors']},
            {(item.key, item.version, item.registry_key) for item in self.manager_env[
                'pda.wms.builder.component.descriptor'].search([('active', '=', True)])},
        )

    def test_runtime_refuses_unpublished_and_unassigned_applications(self):
        app = self._application(publish=False)
        with self.assertRaises(AccessError):
            self.manager_env['pda.wms.builder.runtime.service'].get_published_page(app.stable_key, 'home')

        operator = self.env['res.users'].search([
            ('id', '!=', self.env.ref('base.user_admin').id), ('share', '=', False),
        ], limit=1)
        if not operator:
            partner = self.env['res.partner'].create({
                'name': 'CC-02 Runtime Operator', 'autopost_bills': 'ask',
            })
            operator = self.env['res.users'].create({
                'name': 'CC-02 Runtime Operator', 'login': 'cc02-runtime-operator',
                'partner_id': partner.id,
                'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
            })
        published = self._application()
        with self.assertRaises(AccessError):
            self.env(user=operator.id)['pda.wms.builder.runtime.service'].get_published_page(
                published.stable_key, 'home')
