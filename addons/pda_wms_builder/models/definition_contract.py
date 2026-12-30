from odoo import models, _
from odoo.exceptions import UserError


class PdaBuilderDefinitionValidator(models.AbstractModel):
    _name = 'pda.wms.builder.definition.validator'
    _description = 'PDA Builder shared definition validation contract'

    def validate_for_publish(self, application, definition_json):
        """CC-02 必须实现的共享校验/引用提取契约；缺失时正式发布必须失败关闭。"""
        raise UserError(_('The shared Page Definition validator is not installed.'))

    def validate_for_import(self, application, definition_json):
        """导入复用与发布相同的正式校验器，不接受第二套 JSON 规则。"""
        raise UserError(_('The shared Page Definition validator is not installed.'))
