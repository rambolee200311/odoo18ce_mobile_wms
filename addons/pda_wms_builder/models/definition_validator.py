from collections import Counter
import json
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from odoo import api, models, _


class PdaBuilderDefinitionValidator(models.AbstractModel):
    _inherit = 'pda.wms.builder.definition.validator'

    _supported_protocols = {'1.0'}
    _supported_regions = {'header', 'content', 'actionBar'}
    _local_actions = {'set', 'message', 'focus', 'navigate'}

    @api.model
    def validate_for_publish(self, application, definition_json):
        return self.validate_application(application, definition_json, mode='publish')

    @api.model
    def validate_for_import(self, application, definition_json):
        return self.validate_application(application, definition_json, mode='publish')

    @api.model
    def validate_application(self, application, application_definition, mode='draft'):
        """Validate the full app envelope; never execute configured behavior here."""
        issues = []
        warnings = []
        references = []
        descriptors = self._descriptor_map()
        plugins = self._plugin_map()

        def issue(code, message, path, severity='error'):
            (issues if severity == 'error' else warnings).append({
                'code': code, 'message': message, 'path': path, 'severity': severity,
            })

        if mode not in ('draft', 'publish'):
            issue('INVALID_MODE', _('Validation mode is not supported.'), '$.mode')
        if not isinstance(application_definition, dict):
            issue('INVALID_ROOT', _('Application Definition must be a JSON object.'), '$')
            return self._result(None, [], issues, warnings)

        try:
            schema_path = Path(__file__).resolve().parents[1] / 'data' / 'application_definition.schema.json'
            with schema_path.open(encoding='utf-8') as schema_file:
                schema = json.load(schema_file)
            Draft202012Validator.check_schema(schema)
            schema_errors = sorted(
                Draft202012Validator(schema).iter_errors(application_definition),
                key=lambda error: tuple(str(part) for part in error.absolute_path),
            )
            for error in schema_errors:
                error_path = '$' + ''.join(
                    ('[%s]' % part) if isinstance(part, int) else ('.' + str(part))
                    for part in error.absolute_path
                )
                issue('SCHEMA_INVALID', _('Definition does not match the Application JSON Schema.'), error_path)
        except (OSError, ValueError, SchemaError):
            issue('SCHEMA_UNAVAILABLE', _('The shared Application JSON Schema is unavailable.'), '$')

        protocol = application_definition.get('protocolVersion')
        if not isinstance(protocol, str) or protocol not in self._supported_protocols:
            issue('UNSUPPORTED_PROTOCOL', _('Application protocol version is missing or unsupported.'), '$.protocolVersion')

        pages = application_definition.get('pages')
        menus = application_definition.get('menus')
        if not isinstance(pages, list):
            issue('INVALID_PAGES', _('Application pages must be an array.'), '$.pages')
            pages = []
        elif not pages:
            issue('EMPTY_APPLICATION', _('An Application must contain at least one Page Definition.'), '$.pages')
        if not isinstance(menus, list):
            issue('INVALID_MENUS', _('Application menus must be an array.'), '$.menus')
            menus = []

        page_keys = []
        navigation_targets = []
        menu_keys = []
        for index, page in enumerate(pages):
            path = '$.pages[%d]' % index
            if not isinstance(page, dict):
                issue('INVALID_PAGE', _('Page Definition must be an object.'), path)
                continue
            page_info = page.get('page')
            key = page_info.get('key') if isinstance(page_info, dict) else None
            if isinstance(key, str) and key:
                page_keys.append(key)
            else:
                issue('MISSING_PAGE_KEY', _('Page key is required.'), path + '.page.key')
            self._validate_page_shape(page, path, descriptors, plugins, references, navigation_targets, issue)

        self._report_duplicates(page_keys, 'DUPLICATE_PAGE_KEY', _('Page keys must be unique.'), '$.pages', issue)
        for index, menu in enumerate(menus):
            path = '$.menus[%d]' % index
            if not isinstance(menu, dict):
                issue('INVALID_MENU', _('Menu definition must be an object.'), path)
                continue
            key = menu.get('key')
            target = menu.get('targetPageKey')
            if not isinstance(key, str) or not key:
                issue('MISSING_MENU_KEY', _('Menu key is required.'), path + '.key')
            else:
                menu_keys.append(key)
            if not isinstance(target, str) or not target:
                issue('MISSING_MENU_TARGET', _('Menu target page is required.'), path + '.targetPageKey')
            else:
                navigation_targets.append((target, path + '.targetPageKey'))
            parent = menu.get('parentKey')
            if parent is not None and not isinstance(parent, str):
                issue('INVALID_MENU_PARENT', _('Menu parent key must be text or null.'), path + '.parentKey')
        self._report_duplicates(menu_keys, 'DUPLICATE_MENU_KEY', _('Menu keys must be unique.'), '$.menus', issue)
        menu_key_set = set(menu_keys)
        for index, menu in enumerate(menus):
            if not isinstance(menu, dict) or not isinstance(menu.get('parentKey'), str):
                continue
            if menu['parentKey'] not in menu_key_set:
                issue('UNKNOWN_MENU_PARENT', _('Menu parent does not exist.'), '$.menus[%d].parentKey' % index)
        self._check_menu_cycles(menus, issue)

        page_key_set = set(page_keys)
        for target, path in navigation_targets:
            if target not in page_key_set:
                issue('UNKNOWN_PAGE_TARGET', _('Navigation target page does not exist in this Application.'), path)

        # Application-level dependencies and Reference Index data are derived from actual nodes.
        self._validate_declared_references(pages, references, issue)
        return self._result(protocol, references, issues, warnings, descriptors)

    @api.model
    def validate_page(self, application, page_definition, application_definition=None, mode='draft'):
        """Validate one page locally; cross-page references need full app context."""
        issues, warnings, references, targets = [], [], [], []
        descriptors = self._descriptor_map()
        plugins = self._plugin_map()
        if not isinstance(page_definition, dict):
            issues.append(self._diagnostic('INVALID_PAGE', _('Page Definition must be an object.'), '$'))
        else:
            self._validate_page_shape(page_definition, '$.pages[0]', descriptors, plugins, references, targets,
                                      lambda c, m, p, severity='error':
                                      (issues if severity == 'error' else warnings).append(
                                          self._diagnostic(c, m, p, severity)))
        if application_definition is None:
            warnings.append(self._diagnostic(
                'CROSS_PAGE_NOT_CHECKED', _('Cross-page references require the complete Application Definition.'),
                '$.pages[0]', 'warning'))
            return self._result(None, references, issues, warnings, descriptors)
        app = dict(application_definition)
        pages = app.get('pages') if isinstance(app.get('pages'), list) else []
        target_key = (page_definition.get('page') or {}).get('key') if isinstance(page_definition, dict) else None
        if target_key and not any(
            isinstance(item, dict) and (item.get('page') or {}).get('key') == target_key for item in pages
        ):
            app['pages'] = pages + [page_definition]
        return self.validate_application(application, app, mode=mode)

    @api.model
    def validate_for_editor(self, application, application_definition, page_key=None):
        result = self.validate_application(application, application_definition, mode='draft')
        if page_key:
            result['selected_page_key'] = page_key
        return result

    @api.model
    def _validate_page_shape(self, page, path, descriptors, plugins, references, navigation_targets, issue):
        page_info = page.get('page')
        if not isinstance(page_info, dict):
            issue('INVALID_PAGE_INFO', _('Page metadata must be an object.'), path + '.page')
            return
        for field in ('key', 'template'):
            if not isinstance(page_info.get(field), str) or not page_info[field]:
                issue('MISSING_PAGE_FIELD', _('Page field is required.'), path + '.page.' + field)
        regions = page_info.get('regions')
        if not isinstance(regions, dict):
            issue('INVALID_REGIONS', _('Page regions must be an object.'), path + '.page.regions')
            return
        unknown_regions = set(regions) - self._supported_regions
        for region in sorted(unknown_regions):
            issue('UNKNOWN_REGION', _('Page region is not supported.'), path + '.page.regions.' + region)
        node_ids = []
        for region, nodes in regions.items():
            region_path = path + '.page.regions.' + region
            if not isinstance(nodes, list):
                issue('INVALID_REGION_NODES', _('Region content must be an array.'), region_path)
                continue
            for index, node in enumerate(nodes):
                self._validate_node(node, '%s[%d]' % (region_path, index), descriptors, plugins,
                                    references, navigation_targets, node_ids, issue)
        self._report_duplicates(node_ids, 'DUPLICATE_NODE_ID', _('Component node IDs must be unique within a page.'), path, issue)
        if not isinstance(page.get('variables', {}), dict):
            issue('INVALID_VARIABLES', _('Page variables must be an object.'), path + '.variables')
        if not isinstance(page.get('events', {}), dict):
            issue('INVALID_EVENTS', _('Page events must be an object.'), path + '.events')
        if not isinstance(page.get('navigation', {}), dict):
            issue('INVALID_NAVIGATION', _('Page navigation must be an object.'), path + '.navigation')
        navigation = page.get('navigation') or {}
        for target in navigation.get('targets', []) if isinstance(navigation, dict) else []:
            if isinstance(target, str):
                navigation_targets.append((target, path + '.navigation.targets'))
        declared = page.get('references', {})
        if not isinstance(declared, dict):
            issue('INVALID_REFERENCES', _('Page references must be an object.'), path + '.references')

    @api.model
    def _validate_node(self, node, path, descriptors, plugins, references, navigation_targets, node_ids, issue):
        if not isinstance(node, dict):
            issue('INVALID_NODE', _('Component node must be an object.'), path)
            return
        node_id, key, version = node.get('id'), node.get('type'), node.get('componentVersion')
        if not isinstance(node_id, str) or not node_id:
            issue('MISSING_NODE_ID', _('Component node ID is required.'), path + '.id')
        else:
            node_ids.append(node_id)
        if not isinstance(key, str) or not key:
            issue('MISSING_COMPONENT_KEY', _('Component type is required.'), path + '.type')
        elif not isinstance(version, str) or not version:
            issue('MISSING_COMPONENT_VERSION', _('Component version is required.'), path + '.componentVersion')
        else:
            descriptor = descriptors.get((key, version))
            if not descriptor:
                issue('UNKNOWN_COMPONENT', _('Component or version is not registered by a trusted addon.'), path + '.type')
            else:
                references.append({'kind': 'component', 'key': key, 'revision': version, 'path': path})
                self._validate_props(node.get('props', {}), descriptor.get('descriptor', {}).get('props', {}), path + '.props', issue)
        if not isinstance(node.get('props', {}), dict):
            issue('INVALID_PROPS', _('Component props must be an object.'), path + '.props')
        if not isinstance(node.get('bindings', {}), dict):
            issue('INVALID_BINDINGS', _('Component bindings must be an object.'), path + '.bindings')
        else:
            self._validate_bindings(node.get('bindings', {}), path + '.bindings', plugins, references, issue)
        if 'visibleWhen' in node:
            self._validate_condition(node['visibleWhen'], path + '.visibleWhen', plugins, references, issue)
        component_descriptor = descriptors.get((key, version)) if isinstance(key, str) and isinstance(version, str) else None
        component_meta = component_descriptor.get('descriptor', {}) if component_descriptor else {}
        self._validate_strategy_reference(node.get('props', {}).get('mergeStrategy'), 'merge_strategy',
                                          component_meta, plugins, path + '.props.mergeStrategy', references, issue)
        self._validate_strategy_reference(node.get('props', {}).get('compareStrategy'), 'compare_strategy',
                                          component_meta, plugins, path + '.props.compareStrategy', references, issue)
        parser_refs = node.get('props', {}).get('parsers', [])
        if isinstance(parser_refs, list):
            for index, parser_ref in enumerate(parser_refs):
                self._validate_plugin_reference('parser', parser_ref, plugins,
                                                '%s.props.parsers[%d]' % (path, index), references, issue)
        events = node.get('events', {})
        if not isinstance(events, dict):
            issue('INVALID_NODE_EVENTS', _('Component events must be an object.'), path + '.events')
        else:
            for event_name, event in events.items():
                event_path = path + '.events.' + event_name
                if not isinstance(event, dict):
                    issue('INVALID_EVENT', _('Event definition must be an object.'), event_path)
                    continue
                if 'guard' in event:
                    self._validate_condition(event['guard'], event_path + '.guard', plugins, references, issue)
                validators = event.get('validators', [])
                if not isinstance(validators, list):
                    issue('INVALID_VALIDATORS', _('Event validators must be an array.'), event_path + '.validators')
                else:
                    for index, validator_ref in enumerate(validators):
                        self._validate_plugin_reference('validator', validator_ref, plugins,
                                                        '%s.validators[%d]' % (event_path, index), references, issue)
                calls = event.get('calls', [])
                if not isinstance(calls, list):
                    issue('INVALID_EVENT_CALLS', _('Event calls must be an array.'), event_path + '.calls')
                    continue
                for index, call in enumerate(calls):
                    self._validate_call(call, '%s.calls[%d]' % (event_path, index), plugins, references, navigation_targets, issue)
                for index, route in enumerate(event.get('routes', [])):
                    if isinstance(route, dict):
                        if 'when' in route:
                            self._validate_condition(route['when'], '%s.routes[%d].when' % (event_path, index), plugins, references, issue)
                        for call_index, call in enumerate(route.get('calls', [])):
                            self._validate_call(call, '%s.routes[%d].calls[%d]' % (event_path, index, call_index),
                                                plugins, references, navigation_targets, issue)
                if isinstance(event.get('navigate'), str):
                    navigation_targets.append((event['navigate'], event_path + '.navigate'))
        children = node.get('children', [])
        if not isinstance(children, list):
            issue('INVALID_CHILDREN', _('Component children must be an array.'), path + '.children')
        else:
            if children and isinstance(key, str) and isinstance(version, str):
                descriptor = descriptors.get((key, version))
                if descriptor and not descriptor.get('descriptor', {}).get('children', False):
                    issue('CHILDREN_NOT_ALLOWED', _('This component descriptor does not accept child components.'), path + '.children')
                elif descriptor:
                    allowed_children = descriptor.get('descriptor', {}).get('childTypes')
                    if isinstance(allowed_children, list):
                        for index, child in enumerate(children):
                            if isinstance(child, dict) and child.get('type') not in allowed_children:
                                issue('CHILD_TYPE_NOT_ALLOWED', _('Child component type is not allowed in this container.'),
                                      '%s.children[%d].type' % (path, index))
            for index, child in enumerate(children):
                self._validate_node(child, '%s.children[%d]' % (path, index), descriptors, plugins,
                                    references, navigation_targets, node_ids, issue)

    @api.model
    def _validate_call(self, call, path, plugins, references, navigation_targets, issue):
        if not isinstance(call, dict):
            issue('INVALID_ACTION', _('Event action must be an object.'), path)
            return
        action_type = call.get('type', 'local')
        key = call.get('key')
        if not isinstance(key, str) or not key:
            issue('MISSING_ACTION_KEY', _('Action key is required.'), path + '.key')
            return
        if action_type == 'local':
            if key not in self._local_actions:
                self._validate_plugin_reference('local_action', call, plugins, path, references, issue)
            if key == 'navigate' and isinstance(call.get('params'), dict) and isinstance(call['params'].get('page'), str):
                navigation_targets.append((call['params']['page'], path + '.params.page'))
        elif action_type == 'orm':
            action = self.env['pda.wms.builder.action.definition'].sudo().search(
                [('stable_key', '=', key)], limit=1,
            )
            if not action:
                issue('UNKNOWN_ACTION', _('Referenced ORM Action is not registered.'), path + '.key')
                return
            revision = call.get('version')
            if not isinstance(revision, str) or not revision:
                issue('ACTION_VERSION_REQUIRED', _('An ORM Action reference must pin its call contract revision.'), path + '.version')
            elif revision != str(action.contract_revision):
                issue('ACTION_VERSION_MISMATCH', _('The ORM Action contract revision is stale.'), path + '.version')
            trust = action.trusted_method_id
            if not action.active:
                issue('INACTIVE_ACTION', _('An inactive ORM Action cannot be published.'), path + '.key')
            if not trust or not trust.active:
                issue('UNTRUSTED_ACTION_METHOD', _('The ORM Action does not reference an active trusted business Method.'), path + '.key')
            else:
                if (action.model_id != trust.model_id or action.method_name != trust.method_name
                        or action.invocation_style != trust.invocation_style):
                    issue('ACTION_TRUST_MISMATCH', _('The Action target differs from its trusted business Method.'), path)
                try:
                    if trust._implementation_details(trust.model_id.model, trust.method_name) != trust.implementation_module:
                        issue('ACTION_METHOD_IMPLEMENTATION_CHANGED', _('The trusted method implementation changed.'), path)
                    action._validate_contract_schemas()
                except Exception:
                    issue('INVALID_ACTION_CONTRACT', _('The ORM Action contract or trusted method is not valid.'), path)
            references.append({
                'kind': 'action', 'key': key,
                'revision': str(action.contract_revision), 'path': path,
            })
        elif action_type == 'script':
            script = self.env['pda.wms.builder.script.asset'].search([
                ('stable_key', '=', key), ('review_state', '=', 'approved')
            ], limit=1)
            if not script:
                issue('UNKNOWN_SCRIPT', _('Referenced approved script is not registered.'), path + '.key')
            references.append({'kind': 'script', 'key': key, 'path': path})
        else:
            issue('UNKNOWN_ACTION_TYPE', _('Action type is not supported.'), path + '.type')

    @api.model
    def _validate_props(self, values, schema, path, issue):
        if not isinstance(values, dict) or not isinstance(schema, dict):
            return
        properties = schema.get('properties', {})
        required = schema.get('required', [])
        if schema.get('additionalProperties') is False:
            for name in set(values) - set(properties):
                issue('UNKNOWN_COMPONENT_PROP', _('Component property is not declared by its trusted descriptor.'), path + '.' + name)
        for name in required:
            if name not in values:
                issue('MISSING_COMPONENT_PROP', _('Required component property is missing.'), path + '.' + name)
        for name, value in values.items():
            description = properties.get(name)
            if not isinstance(description, dict):
                continue
            if isinstance(value, dict) and any(operator in value for operator in ('$bind', '$event', '$result', '$condition')):
                continue
            expected = description.get('type')
            expected_types = expected if isinstance(expected, list) else [expected]
            validators = {
                'string': lambda x: isinstance(x, str),
                'boolean': lambda x: isinstance(x, bool),
                'number': lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
                'integer': lambda x: isinstance(x, int) and not isinstance(x, bool),
                'array': lambda x: isinstance(x, list),
                'object': lambda x: isinstance(x, dict),
            }
            checks = [validators[item] for item in expected_types if item in validators]
            if checks and not any(check(value) for check in checks):
                issue('INVALID_COMPONENT_PROP_TYPE', _('Component property has an invalid value type.'), path + '.' + name)

    @api.model
    def _validate_bindings(self, value, path, plugins, references, issue):
        if isinstance(value, dict):
            for operator in ('$bind', '$event', '$result', '$condition'):
                if operator in value:
                    target = value[operator]
                    if operator == '$condition':
                        self._validate_condition(target, path + '.$condition', plugins, references, issue)
                    elif not isinstance(target, str) or not target or any(
                        part in ('', '__proto__', 'constructor', 'prototype') for part in target.split('.')
                    ):
                        issue('INVALID_BINDING', _('Binding reference must be a safe string path.'), path + '.' + operator)
                    elif operator == '$bind' and target.split('.', 1)[0] not in {
                        'app', 'page', 'context', 'state', 'event', 'result'
                    }:
                        issue('INVALID_BINDING_ROOT', _('Binding root is not part of the Runtime variable contract.'), path + '.' + operator)
                    continue
            for key, child in value.items():
                if key not in ('$bind', '$event', '$result', '$condition'):
                    self._validate_bindings(child, path + '.' + key, plugins, references, issue)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self._validate_bindings(child, '%s[%d]' % (path, index), plugins, references, issue)

    @api.model
    def _validate_condition(self, condition, path, plugins, references, issue):
        if isinstance(condition, bool):
            return
        if not isinstance(condition, dict):
            issue('INVALID_CONDITION', _('Condition must be a boolean or object.'), path)
            return
        for logical in ('all', 'any'):
            if logical in condition:
                if not isinstance(condition[logical], list):
                    issue('INVALID_CONDITION_GROUP', _('Combined condition must contain an array.'), path + '.' + logical)
                else:
                    for index, child in enumerate(condition[logical]):
                        self._validate_condition(child, '%s.%s[%d]' % (path, logical, index), plugins, references, issue)
                return
        if 'not' in condition:
            self._validate_condition(condition['not'], path + '.not', plugins, references, issue)
            return
        if condition.get('plugin'):
            self._validate_plugin_reference('condition', condition, plugins, path, references, issue)
            return
        ref_path = condition.get('path')
        if not isinstance(ref_path, str) or not ref_path or ref_path.split('.', 1)[0] not in {
            'app', 'page', 'context', 'state', 'event', 'result'
        }:
            issue('INVALID_CONDITION_PATH', _('Condition path must reference a Runtime variable.'), path + '.path')

    @api.model
    def _validate_declared_references(self, pages, references, issue):
        actual_by_page = {}
        for ref in references:
            path = ref.get('path', '')
            page_index = int(path.split('$.pages[', 1)[1].split(']', 1)[0]) if '$.pages[' in path else 0
            actual_by_page.setdefault(page_index, set()).add((ref['kind'], ref['key']))
        for index, page in enumerate(pages):
            if not isinstance(page, dict):
                continue
            declared = page.get('references')
            if not isinstance(declared, dict):
                continue
            actual = actual_by_page.get(index, set())
            for category, kind in (('components', 'component'), ('plugins', 'plugin'), ('actions', 'action'), ('scripts', 'script')):
                values = declared.get(category, [])
                if not isinstance(values, list):
                    issue('INVALID_REFERENCE_LIST', _('Reference category must be an array.'), '$.pages[%d].references.%s' % (index, category))
                    continue
                normalized = set(value if isinstance(value, str) else value.get('key')
                                 for value in values if isinstance(value, (str, dict)))
                actual_keys = {key for ref_kind, key in actual if ref_kind == kind}
                if normalized != actual_keys:
                    issue('REFERENCE_MISMATCH', _('Declared references do not match references extracted from the page.'),
                          '$.pages[%d].references.%s' % (index, category))

    @api.model
    def _descriptor_map(self):
        descriptors = self.env['pda.wms.builder.component.descriptor'].search([('active', '=', True)])
        return {(item.key, item.version): item.export_contract() for item in descriptors}

    @api.model
    def _plugin_map(self):
        plugins = self.env['pda.wms.builder.plugin.descriptor'].search([('active', '=', True)])
        return {(item.kind, item.key, item.version): item.export_contract() for item in plugins}

    @api.model
    def _validate_plugin_reference(self, kind, reference, plugins, path, references, issue):
        key = reference if isinstance(reference, str) else (
            reference.get('key') or reference.get('plugin') if isinstance(reference, dict) else None
        )
        version = reference.get('version') if isinstance(reference, dict) else None
        if not isinstance(key, str) or not key:
            issue('INVALID_PLUGIN_REFERENCE', _('Plugin key is required.'), path)
            return
        candidates = [item for (item_kind, item_key, _version), item in plugins.items()
                      if item_kind == kind and item_key == key]
        descriptor = plugins.get((kind, key, version)) if version else (candidates[0] if len(candidates) == 1 else None)
        if not descriptor:
            code = 'INCOMPATIBLE_PLUGIN_VERSION' if candidates and version else 'UNKNOWN_PLUGIN'
            issue(code, _('Plugin or compatible version is not registered by a trusted addon.'), path)
            return
        if isinstance(reference, dict):
            self._validate_plugin_parameters(descriptor, reference, path, issue)
        references.append({'kind': 'plugin', 'key': key, 'revision': descriptor['version'], 'path': path})

    @api.model
    def _validate_plugin_parameters(self, descriptor, reference, path, issue):
        """Validate configured plugin arguments against trusted descriptor metadata."""
        metadata = descriptor.get('descriptor') or {}
        parameter_schema = metadata.get('parameters') or {}
        params = reference.get('params', {})
        if not isinstance(params, dict):
            issue('INVALID_PLUGIN_PARAMS', _('Plugin parameters must be an object.'), path + '.params')
            return
        for name in set(params) - set(parameter_schema):
            issue('UNKNOWN_PLUGIN_PARAMETER', _('Plugin parameter is not declared by its trusted descriptor.'),
                  path + '.params.' + name)
        type_checks = {
            'string': lambda value: isinstance(value, str),
            'boolean': lambda value: isinstance(value, bool),
            'number': lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
            'integer': lambda value: isinstance(value, int) and not isinstance(value, bool),
            'array': lambda value: isinstance(value, list),
            'object': lambda value: isinstance(value, dict),
        }
        for name, description in parameter_schema.items():
            if not isinstance(description, dict):
                continue
            parameter_path = path + '.params.' + name
            if description.get('required') and name not in params:
                issue('MISSING_PLUGIN_PARAMETER', _('Required plugin parameter is missing.'), parameter_path)
                continue
            if name not in params:
                continue
            value = params[name]
            expected = description.get('type')
            expected_types = expected if isinstance(expected, list) else [expected]
            checks = [type_checks[item] for item in expected_types if item in type_checks]
            if checks and not any(check(value) for check in checks):
                issue('INVALID_PLUGIN_PARAMETER_TYPE', _('Plugin parameter has an invalid value type.'), parameter_path)
                continue
            if 'enum' in description and value not in description['enum']:
                issue('INVALID_PLUGIN_PARAMETER_VALUE', _('Plugin parameter value is not allowed.'), parameter_path)
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if 'minimum' in description and value < description['minimum']:
                    issue('INVALID_PLUGIN_PARAMETER_VALUE', _('Plugin parameter is below its allowed minimum.'), parameter_path)
                if 'maximum' in description and value > description['maximum']:
                    issue('INVALID_PLUGIN_PARAMETER_VALUE', _('Plugin parameter exceeds its allowed maximum.'), parameter_path)

    @api.model
    def _validate_strategy_reference(self, reference, kind, component_meta, plugins, path, references, issue):
        if reference in (None, False, ''):
            return
        if not component_meta.get('pluginSlots', {}).get(kind):
            issue('PLUGIN_SLOT_NOT_SUPPORTED', _('This component does not declare the requested plugin slot.'), path)
            return
        self._validate_plugin_reference(kind, reference, plugins, path, references, issue)

    @api.model
    def _report_duplicates(self, values, code, message, path, issue):
        duplicates = [value for value, count in Counter(values).items() if count > 1]
        for duplicate in duplicates:
            issue(code, message, path, 'error')

    @api.model
    def _check_menu_cycles(self, menus, issue):
        parents = {item.get('key'): item.get('parentKey') for item in menus if isinstance(item, dict) and isinstance(item.get('key'), str)}
        for key in parents:
            seen = set()
            current = key
            while current in parents and parents[current] is not None:
                if current in seen:
                    issue('MENU_CYCLE', _('Menu parent hierarchy must not contain a cycle.'), '$.menus')
                    break
                seen.add(current)
                current = parents[current]

    @api.model
    def _result(self, protocol, references, issues, warnings, descriptors=None):
        # 去重但保留第一次出现的 JSON path，确保一个组件实例在每个位置都有引用。
        dependencies = {'components': [], 'plugins': [], 'actions': [], 'scripts': []}
        for ref in references:
            category = ref['kind'] + 's'
            if category in dependencies and ref['key'] not in dependencies[category]:
                dependencies[category].append(ref['key'])
        return {
            'valid': not any(item['severity'] == 'error' for item in issues),
            'protocol_version': protocol if isinstance(protocol, str) and protocol else '1.0',
            'dependencies': dependencies,
            'references': references,
            'issues': issues,
            'warnings': warnings,
        }

    @api.model
    def _diagnostic(self, code, message, path, severity='error'):
        return {'code': code, 'message': message, 'path': path, 'severity': severity}
