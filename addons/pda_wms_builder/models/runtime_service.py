from odoo import api, models, _
from odoo.exceptions import AccessError, UserError


class PdaBuilderRuntimeService(models.AbstractModel):
    _name = 'pda.wms.builder.runtime.service'
    _description = 'PDA Builder Published Runtime Service'

    @api.model
    def get_component_descriptors(self):
        """Expose only active, addon-registered component metadata to internal users."""
        records = self.env['pda.wms.builder.component.descriptor'].search([
            ('active', '=', True),
        ])
        return [record.export_contract() for record in records]

    @api.model
    def get_plugin_descriptors(self):
        """Expose trusted plugin contracts; runtime code remains addon supplied."""
        records = self.env['pda.wms.builder.plugin.descriptor'].search([
            ('active', '=', True),
        ])
        return [record.export_contract() for record in records]

    @api.model
    def get_published_page(self, application_key, page_key):
        if not isinstance(application_key, str) or (page_key is not None and not isinstance(page_key, str)):
            raise AccessError(_('The requested PDA Application or page is unavailable.'))
        application = self.env['pda.wms.builder.application'].search([
            ('stable_key', '=', application_key),
        ], limit=1)
        if not application:
            raise AccessError(_('The requested PDA Application or page is unavailable.'))
        application._check_application_scope_access()
        snapshot = application.published_version_id
        definition = snapshot.published_config_json if snapshot else None
        if not isinstance(definition, dict):
            raise AccessError(_('The requested PDA Application or page is unavailable.'))
        start_page_key = next((item.get('targetPageKey') for item in definition.get('menus', [])
                               if isinstance(item, dict) and item.get('targetPageKey')), None)
        start_page_key = start_page_key or next((
            item.get('page', {}).get('key') for item in definition.get('pages', [])
            if isinstance(item, dict) and isinstance(item.get('page'), dict)
        ), None)
        page_key = page_key or start_page_key
        page_definition = next((page for page in definition.get('pages', [])
                                if isinstance(page, dict)
                                and isinstance(page.get('page'), dict)
                                and page['page'].get('key') == page_key), None)
        if not page_definition:
            raise AccessError(_('The requested PDA Application or page is unavailable.'))
        validation = self.env['pda.wms.builder.definition.validator'].validate_application(
            application, definition, mode='publish')
        if not validation['valid']:
            raise UserError(_('A component or plugin in the published Application is no longer available.'))
        descriptors = self.get_component_descriptors()
        plugins = self.get_plugin_descriptors()
        allowed = {(item['key'], item['version']) for item in descriptors}
        for node in self._walk_nodes(page_definition.get('page', {}).get('regions', {})):
            if (node.get('type'), node.get('componentVersion')) not in allowed:
                raise UserError(_('A component in the published page is no longer available.'))
        # 不把草稿、权限快照或业务数据注入客户端；上下文仅包含本次发布应用的安全摘要。
        return {
            'application': {'key': application.stable_key, 'title': application.name,
                            'version': snapshot.version_number},
            'start_page_key': start_page_key,
            'page': page_definition,
            'component_descriptors': descriptors,
            'plugin_descriptors': plugins,
        }

    @api.model
    def _walk_nodes(self, regions):
        if not isinstance(regions, dict):
            return
        pending = [node for nodes in regions.values() if isinstance(nodes, list) for node in nodes]
        while pending:
            node = pending.pop()
            if not isinstance(node, dict):
                continue
            yield node
            children = node.get('children', [])
            if isinstance(children, list):
                pending.extend(children)
