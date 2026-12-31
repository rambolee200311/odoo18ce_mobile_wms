import json

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PdaWmsBuilderActionTestWizard(models.TransientModel):
    _name = 'pda.wms.builder.action.test.wizard'
    _description = 'PDA Builder ORM Action Test'

    action_definition_id = fields.Many2one(
        'pda.wms.builder.action.definition', required=True, readonly=True,
    )
    environment_profile = fields.Char(readonly=True)
    record_ids_json = fields.Text(default='[]', help='JSON array of business record IDs.')
    args_json = fields.Text(default='[]', help='JSON array of positional arguments.')
    kwargs_json = fields.Text(default='{}', help='JSON object of named arguments.')
    result_json = fields.Text(readonly=True)
    error_message = fields.Text(readonly=True)
    rolled_back = fields.Boolean(readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        self._check_builder_admin()
        for vals in vals_list:
            action = self.env['pda.wms.builder.action.definition'].browse(
                vals.get('action_definition_id'),
            ).exists()
            if not action:
                raise AccessError(_('Select an existing ORM Action.'))
            action.check_access('read')
            vals.setdefault('environment_profile', self.env[
                'pda.wms.builder.runtime.service'
            ]._environment_profile())
        return super().create(vals_list)

    def action_execute_test(self):
        self.ensure_one()
        self._check_builder_admin()
        self.action_definition_id.check_access('read')
        try:
            record_ids = json.loads(self.record_ids_json or '[]')
            args = json.loads(self.args_json or '[]')
            kwargs = json.loads(self.kwargs_json or '{}')
        except (TypeError, ValueError) as error:
            raise ValidationError(_('Record IDs, args and kwargs must contain valid JSON.')) from error
        outcome = self.env['pda.wms.builder.runtime.service'].execute_action_test(
            self.action_definition_id.stable_key,
            str(self.action_definition_id.contract_revision),
            record_ids, args, kwargs,
        )
        super(PdaWmsBuilderActionTestWizard, self).write({
            'environment_profile': outcome.get('environment', 'unknown'),
            'result_json': json.dumps(outcome.get('result'), ensure_ascii=False, indent=2,
                                      allow_nan=False) if outcome.get('ok') else False,
            'error_message': outcome.get('error', {}).get('message') if not outcome.get('ok') else False,
            'rolled_back': bool(outcome.get('rolled_back')),
        })
        return {
            'type': 'ir.actions.act_window', 'res_model': self._name,
            'res_id': self.id, 'view_mode': 'form', 'target': 'new',
        }

    def write(self, vals):
        self._check_builder_admin()
        protected = {'action_definition_id', 'environment_profile', 'result_json',
                     'error_message', 'rolled_back'}
        if protected.intersection(vals):
            raise AccessError(_('Action test target and result fields are managed by the platform.'))
        return super().write(vals)

    def _check_builder_admin(self):
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_admin'):
            raise AccessError(_('Only a PDA Builder Administrator may test ORM Actions.'))
