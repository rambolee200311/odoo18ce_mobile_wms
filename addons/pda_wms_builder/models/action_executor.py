from datetime import date, datetime, time
from decimal import Decimal
import json
import math

from jsonschema import Draft202012Validator
from odoo import api, models, _
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.models import BaseModel


class _RollbackActionTest(Exception):
    """Private control flow used to return a test result after rolling back writes."""

    def __init__(self, result):
        self.result = result


class PdaWmsBuilderActionExecutor(models.AbstractModel):
    _inherit = 'pda.wms.builder.runtime.service'

    _MAX_ACTION_JSON_BYTES = 65536
    _MAX_ACTION_JSON_DEPTH = 12
    _MAX_ACTION_LIST_ITEMS = 1000

    @api.model
    def get_action_catalog(self):
        """Return configuration metadata only to users allowed to manage Actions."""
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_admin'):
            raise AccessError(_('Only a PDA Builder Administrator may view ORM Action metadata.'))
        actions = self.env['pda.wms.builder.action.definition'].search([
            ('active', '=', True),
        ])
        result = []
        for action in actions:
            trust = action.trusted_method_id
            if not trust or not trust.active:
                continue
            result.append({
                'key': action.stable_key,
                'version': str(action.contract_revision),
                'name': action.name,
                'description': action.description or '',
                'model': action.model_id.model,
                'method': action.method_name,
                'invocation_style': action.invocation_style,
                'access_mode': trust.access_mode,
                'args_schema': action.args_schema,
                'kwargs_schema': action.kwargs_schema,
                'record_ids_schema': action.record_ids_schema,
                'result_description': action.result_description or '',
                'result_schema': action.result_schema,
            })
        return result

    @api.model
    def execute_orm_action(self, application_key, page_key, application_version,
                           action_key, action_revision, record_ids=None,
                           args=None, kwargs=None, request_key=None):
        """Execute only the Action explicitly referenced by this published Page."""
        application = False
        action = False
        try:
            if not isinstance(application_key, str) or not isinstance(page_key, str) or not page_key:
                raise AccessError(_('The requested Action is unavailable.'))
            application = self.env['pda.wms.builder.application'].search([
                ('stable_key', '=', application_key),
            ], limit=1)
            if not application:
                raise AccessError(_('The requested Action is unavailable.'))
            application._check_application_scope_access()
            version = application.published_version_id
            if (not version or isinstance(application_version, bool)
                    or not isinstance(application_version, int)
                    or version.version_number != application_version):
                raise AccessError(_('The published Application version changed. Reload the PDA page.'))
            page = self._find_published_page(version.published_config_json, page_key)
            if not page or not self._page_references_action(page, action_key, action_revision):
                raise AccessError(_('The Action is not referenced by this published Page.'))
            action = self._get_authorized_action(action_key, action_revision)
            result = self._execute_registered_action(action, record_ids, args, kwargs)
        except Exception as error:
            code, message = self._safe_action_error(error)
            self._append_execution_audit(
                action, application, 'orm_action_execute', 'failure', code,
            )
            return {'ok': False, 'error': {'code': code, 'message': message}}

        self._append_execution_audit(action, application, 'orm_action_execute', 'success', 'ok')
        return {'ok': True, 'result': result}

    @api.model
    def execute_action_test(self, action_key, action_revision, record_ids=None,
                            args=None, kwargs=None):
        """Dedicated administrator test path; no Application/Page is accepted."""
        action = False
        try:
            if not self.env.user.has_group('pda_wms_builder.group_pda_builder_admin'):
                raise AccessError(_('Only a PDA Builder Administrator may test an Action.'))
            if self._environment_profile() != 'test':
                raise AccessError(_('Action tests are enabled only in an administrator-designated test environment.'))
            # Action Test is a separate Builder Admin path; it does not impersonate a PDA user.
            action = self._get_authorized_action(action_key, action_revision)
            trust = action.trusted_method_id
            if not trust.test_safe:
                raise AccessError(_('This business method is not approved for rollback-only Action tests.'))
            try:
                # The Action Method and result contract are evaluated before this savepoint exits.
                # Raising the private sentinel rolls back every ORM write from a successful test.
                with self.env.cr.savepoint():
                    result = self._execute_registered_action(action, record_ids, args, kwargs)
                    raise _RollbackActionTest(result)
            except _RollbackActionTest as rollback:
                result = rollback.result
        except Exception as error:
            code, message = self._safe_action_error(error)
            self._append_execution_audit(action, False, 'orm_action_test', 'failure', code)
            return {'ok': False, 'error': {'code': code, 'message': message},
                    'environment': self._environment_profile(), 'rolled_back': True}

        self._append_execution_audit(action, False, 'orm_action_test', 'success', 'rolled_back')
        return {'ok': True, 'result': result, 'environment': 'test', 'rolled_back': True}

    @api.model
    def _environment_profile(self):
        """This server-owned profile is never accepted from browser parameters."""
        value = self.env['ir.config_parameter'].sudo().get_param(
            'pda_wms_builder.environment_profile', 'unknown',
        )
        return value if value in ('test', 'production') else 'unknown'

    @api.model
    def _get_authorized_action(self, action_key, action_revision):
        if not isinstance(action_key, str) or not action_key:
            raise AccessError(_('The requested Action is unavailable.'))
        if not isinstance(action_revision, str) or not action_revision.isdigit():
            raise AccessError(_('The Action contract revision is invalid.'))
        # Runtime users cannot read Action configuration records; this narrow lookup only
        # resolves server-owned policy and is never passed into the business Method.
        action = self.env['pda.wms.builder.action.definition'].sudo().search([
            ('stable_key', '=', action_key),
        ], limit=1)
        if (not action or not action.active
                or str(action.contract_revision) != action_revision):
            raise AccessError(_('The requested Action is unavailable or its contract changed.'))
        trust = action.trusted_method_id
        if not trust or not trust.active or not trust.transactional_only:
            raise AccessError(_('The registered business Method is not trusted for PDA execution.'))
        if (action.model_id != trust.model_id or action.method_name != trust.method_name
                or action.invocation_style != trust.invocation_style):
            raise AccessError(_('The Action target no longer matches its trusted business Method.'))
        trust_module = trust._implementation_details(trust.model_id.model, trust.method_name)
        if trust_module != trust.implementation_module:
            raise AccessError(_('The trusted business Method implementation changed.'))
        action._validate_contract_schemas()
        return action

    @api.model
    def _find_published_page(self, definition, page_key):
        if not isinstance(definition, dict) or not isinstance(definition.get('pages'), list):
            return False
        for item in definition['pages']:
            page = item.get('page') if isinstance(item, dict) else None
            if isinstance(page, dict) and page.get('key') == page_key:
                return item
        return False

    @api.model
    def _page_references_action(self, page_definition, action_key, action_revision):
        """Walk actual event calls; declared reference summaries are not authorization."""
        if not isinstance(action_key, str) or not isinstance(action_revision, str):
            return False

        def references(calls):
            if not isinstance(calls, list):
                return False
            for call in calls:
                if (isinstance(call, dict) and call.get('type') == 'orm'
                        and call.get('key') == action_key
                        and call.get('version') == action_revision):
                    return True
            return False

        def event_references(event):
            if not isinstance(event, dict):
                return False
            if references(event.get('calls')):
                return True
            for route in event.get('routes', []):
                if isinstance(route, dict) and references(route.get('calls')):
                    return True
            return False

        def node_references(nodes):
            if not isinstance(nodes, list):
                return False
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                events = node.get('events', {})
                if isinstance(events, dict) and any(event_references(event) for event in events.values()):
                    return True
                if node_references(node.get('children')):
                    return True
            return False

        page = page_definition.get('page', {})
        regions = page.get('regions', {}) if isinstance(page, dict) else {}
        if isinstance(regions, dict) and any(node_references(nodes) for nodes in regions.values()):
            return True
        events = page_definition.get('events', {})
        return isinstance(events, dict) and any(event_references(event) for event in events.values())

    @api.model
    def _execute_registered_action(self, action, record_ids, args, kwargs):
        record_ids = [] if record_ids is None else record_ids
        args = [] if args is None else args
        kwargs = {} if kwargs is None else kwargs
        input_payload = {'record_ids': record_ids, 'args': args, 'kwargs': kwargs}
        self._check_json_payload(input_payload)
        action._validate_payload(action.record_ids_schema, record_ids, 'record_ids')
        action._validate_payload(action.args_schema, args, 'args')
        action._validate_payload(action.kwargs_schema, kwargs, 'kwargs')

        # Method execution, JSON-safe conversion, size checks and result schema validation
        # share one savepoint. Any failure rolls back this invocation's ORM writes.
        with self.env.cr.savepoint():
            result = self._call_trusted_method(action, record_ids, args, kwargs)
            json_result = self._to_json_safe(result)
            self._check_json_payload(json_result)
            action._validate_payload(action.result_schema, json_result, 'result')
            return json_result

    @api.model
    def _call_trusted_method(self, action, record_ids, args, kwargs):
        trust = action.trusted_method_id
        model_name = trust.model_id.model
        if model_name not in self.env:
            raise AccessError(_('The Action model is no longer available.'))
        model = self.env[model_name]
        model.check_access(trust.access_mode)
        if trust.invocation_style == 'model':
            if record_ids:
                raise ValidationError(_('Model-method Actions cannot receive a recordset ID list.'))
            target = model
        elif trust.invocation_style == 'recordset':
            if not record_ids or any(isinstance(item, bool) or not isinstance(item, int) for item in record_ids):
                raise ValidationError(_('Recordset Actions require a non-empty array of integer IDs.'))
            target = model.browse(record_ids).exists()
            if len(target) != len(set(record_ids)):
                raise AccessError(_('One or more Action records do not exist or cannot be accessed.'))
            target.check_access(trust.access_mode)
        else:
            raise AccessError(_('The Action invocation style is not supported.'))
        method = getattr(target, trust.method_name, None)
        if not callable(method):
            raise AccessError(_('The registered business Method is no longer callable.'))
        return method(*args, **kwargs)

    @api.model
    def _to_json_safe(self, value, depth=0, active=None):
        if depth > self._MAX_ACTION_JSON_DEPTH:
            raise ValidationError(_('The Action result is nested too deeply.'))
        if active is None:
            active = set()
        if value is None or isinstance(value, (bool, str, int)):
            return value
        if isinstance(value, float):
            if not math.isfinite(value):
                raise ValidationError(_('The Action returned a non-finite number.'))
            return value
        if isinstance(value, Decimal):
            if not value.is_finite():
                raise ValidationError(_('The Action returned a non-finite number.'))
            return float(value)
        if isinstance(value, (datetime, date, time)):
            return value.isoformat()
        if isinstance(value, BaseModel):
            value.check_access('read')
            ids = value.ids
            if len(ids) > self._MAX_ACTION_LIST_ITEMS:
                raise ValidationError(_('The Action returned too many records.'))
            return {'model': value._name, 'ids': ids}
        if isinstance(value, dict):
            identity = id(value)
            if identity in active:
                raise ValidationError(_('The Action returned a cyclic value.'))
            active.add(identity)
            try:
                if len(value) > self._MAX_ACTION_LIST_ITEMS or any(not isinstance(key, str) for key in value):
                    raise ValidationError(_('The Action returned an invalid object.'))
                return {key: self._to_json_safe(item, depth + 1, active)
                        for key, item in value.items()}
            finally:
                active.remove(identity)
        if isinstance(value, (list, tuple)):
            identity = id(value)
            if identity in active:
                raise ValidationError(_('The Action returned a cyclic value.'))
            active.add(identity)
            try:
                if len(value) > self._MAX_ACTION_LIST_ITEMS:
                    raise ValidationError(_('The Action returned too many values.'))
                return [self._to_json_safe(item, depth + 1, active) for item in value]
            finally:
                active.remove(identity)
        raise ValidationError(_('The Action returned a value that cannot be represented as JSON.'))

    @api.model
    def _check_json_payload(self, value):
        try:
            encoded = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        except (TypeError, ValueError) as error:
            raise ValidationError(_('Action inputs and outputs must contain JSON values only.')) from error
        if len(encoded.encode('utf-8')) > self._MAX_ACTION_JSON_BYTES:
            raise ValidationError(_('The Action input or result is larger than the allowed limit.'))
        self._check_depth(value)

    @api.model
    def _check_depth(self, value, depth=0):
        if depth > self._MAX_ACTION_JSON_DEPTH:
            raise ValidationError(_('The Action input or result is nested too deeply.'))
        if isinstance(value, dict):
            for item in value.values():
                self._check_depth(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                self._check_depth(item, depth + 1)

    @api.model
    def _safe_action_error(self, error):
        if isinstance(error, AccessError):
            return 'ACCESS_DENIED', _('The Action is unavailable or you are not authorized to run it.')
        if isinstance(error, ValidationError):
            return 'CONTRACT_REJECTED', _('Action inputs or results do not match the approved contract.')
        if isinstance(error, UserError):
            return 'BUSINESS_REJECTED', _('The business operation could not be completed.')
        return 'ACTION_FAILED', _('The configured Action could not be completed. Contact an administrator with the audit time.')

    @api.model
    def _append_execution_audit(self, action, application, event_type, result, safe_message):
        return self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            action_definition=action or False,
            application=application or False,
            event_type=event_type,
            result=result,
            environment=self._environment_profile(),
            safe_message=safe_message,
            actor_id=self.env.uid,
        )
