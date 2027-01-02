# BeeSmart PDA Builder CC-05 IHR v1.0

| 项目 | 记录 |
|---|---|
| CC | CC-05 — Builder Workspace、Application Designer、Page Designer |
| 实施状态 | **CLOSED — PASS**（关闭评审已通过） |
| 环境 | Odoo 18 CE `8071`；PostgreSQL `127.0.0.1:5555`；`pda_tv01`；配置 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf` |
| 模块 | `pda_wms_builder`，版本 `18.0.1.0.16` |
| 测试报告 | [`CC-05 ATR v1.0`](BeeSmart_PDA_Builder_CC-05_ATR_v1.0.md) |
| Builder HVR | [`CC-05 HVR v1.0`](../hvr/cc05/BeeSmart_PDA_Builder_CC-05_HVR_v1.0.md) |

## 1. 实施摘要

基于 CC-01 至 CC-04 已有 Application JSON 生命周期、Descriptor/Registry、OWL Runtime、共享校验和 ORM Action 契约，实现可操作的 Builder Workspace、Application Designer、Page Designer 和独立纯 UI Preview。Designer 沿用 Runtime 的 Page Definition JSON；未增加第二套配置协议、Action 执行框架、权限体系或业务分支。

CC-05 补充评审的两项要求已纳入工作包并冻结：Preview 复用 OWL Renderer 且禁用真实业务 Action；Codex 必须对 Builder 本身完成浏览器 HVR。实际步骤和截图列于 HVR 文档。

## 2. 文件交付

### 正式模块实现

- `addons/pda_wms_builder/static/src/js/builder.js`：Builder 工作台、应用/页面状态、组件目录及元数据驱动的编辑器；拖拽/插入/排序/复制/删除；属性与事件参数映射；Action 管理入口；草稿保存/校验/发布/复制；纯 UI Preview adapter。
- `addons/pda_wms_builder/static/src/xml/builder.xml`：工作台、Application Designer、Page Designer 和纯 UI Preview OWL 模板。
- `addons/pda_wms_builder/static/src/scss/builder.scss`：三层 Builder 工作台及移动端流式设计器样式；限定外层 shell 布局作用域，避免干扰 Runtime 复用页面。
- `addons/pda_wms_builder/views/pda_wms_builder_views.xml`：ORM Action 契约编辑、可信 Method 描述、公共资源/Workspace 导航入口。
- `addons/pda_wms_builder/__manifest__.py`：注册 Builder 前端资产及 Hoot 测试资源，版本提升到 `18.0.1.0.16`。
- `addons/pda_wms_builder/data/component_descriptors.xml`：刷新模块自有组件描述记录，使数据库 Descriptor 与本轮 OWL 组件目录一致。
- `addons/pda_wms_builder/data/examples/basic_application.json` 与 `addons/pda_wms_builder/tests/test_definition_runtime.py`：更新 PageHeader 字符串契约样例并补充共享 Descriptor/Resolver 一致性覆盖。
- `addons/pda_wms_builder/static/tests/builder.test.js`：新增 Builder JSON/参数元数据编辑和纯 UI Preview 不执行 ORM Action 的 Hoot 用例。

### 已评审产品设计交付

- `docs/design/BeeSmart_Mobile_WMS_Builder_UIUX_Design_v1.0.md`
- `docs/design/BeeSmart_Mobile_WMS_Builder_UIUX_Prototype_v1.0.html`
- `docs/implement/BeeSmart_PDA_Builder_CC-05_Work_Package_v1.0.md`：记录补充要求和冻结边界。

### 验收记录及截图

- `docs/implement/BeeSmart_PDA_Builder_CC-05_ATR_v1.0.md`
- `docs/hvr/cc05/BeeSmart_PDA_Builder_CC-05_HVR_v1.0.md`
- `docs/hvr/cc05/01_builder_workspace.jpg` 至 `06_owl_tests.jpg`

## 3. 实际环境操作和执行命令

所有 Odoo 操作均明确指向本机配置文件和 `pda_tv01`。未新建数据库、未新建端口、未安装无关模块、未修改 Docker/数据库配置。

模块升级命令（最终 CSS 修复后执行）：

```bash
/Users/lijianqiang/Documents/odoo-18.0/odoo-bin \
  -c '/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf' \
  -d pda_tv01 -u pda_wms_builder --stop-after-init --max-cron-threads=0 \
  --log-level=info --logfile=/private/tmp/pda-builder-cc05-preview-final-upgrade.log
```

自动化测试命令及结果见 ATR。Python 测试结果中的 33 是实际测试方法数；Odoo `odoo.tests.stats` 的 43 是 33 个测试方法加 5 个测试类的 `setUpClass`/`tearDownClass` 计时条目。完成模块升级/测试后，使用同一配置文件重新启动 Odoo，浏览器确认 8071 页面可用。为编译最新 Builder 样式进行了两次正常服务停止、模块升级和启动；最终 Odoo 服务在线。

## 4. ORM 数据影响及授权边界

在明确授权范围内，通过 Builder UI 建立验收用配置：

- 原应用 297：`CC-05 HVR — Builder Walkthrough`，owner 标签为既有 `TV Pallet Customer`；2 菜单、2 页面；草稿修订 4，已发布 v1。
- 复制应用 351：`CC-05 HVR — Builder Walkthrough (Copy)`；保留两页和菜单，生成独立 stable key 的 Draft，未继承发布版本。
- ORM Action 164：`CC-05 HVR — User Name Search`，只用于验证 Page Designer 元数据配置；页面参数来自 `event.value`，返回绑定到 `state.userSearchResults`。预览不执行它。

使用现有 Builder Administrator 会话，没有创建临时测试用户，也没有改用户权限、基础主数据、真实 WMS 单据、库存、Filestore 或附件。上述 Application/Action 是授权的验收配置，暂留 `pda_tv01` 供关闭评审检查；未删除任何既有记录。

ORM 核验通过 Odoo shell ORM 完成；没有直接查询或修改 PostgreSQL。

## 5. 偏差、修复及遗留

- Preview 模板首次暴露失效 XPath，已修复并复测。
- 截图检查发现 `.o_pda_builder_shell` CSS 命中 Renderer 同名子节点，已收窄选择器并增加 Preview 头部文字可读样式；最终浏览器显示单列 Runtime `flex` 布局、Action disabled 警示。最终 Hoot 37/37 通过。
- 加载已安装的既有 WMS 模块期间存在未知字段参数和未加载模型警告；不属于 CC-05 改动，未扩大范围处理。
- 不包含 CC-06 Mock/授权业务测试、JS 编辑与调试；不包含真实仓库业务验证和实体 PDA 验收。

## 6. CC 状态

**CC-05 CLOSED — PASS。** Work Package 自动化与服务集成测试、OWL/Hoot 回归、模块升级、真实浏览器 Builder HVR 及 ORM 记录核对均有证据。当前 Workspace、Application Designer 和 Page Designer 形态已冻结；CC-06 只按其工作包增加 JS、预览和调试能力，不重开或扩大 CC-05。
