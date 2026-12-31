# BeeSmart PDA Builder CC-04 实施历史记录（IHR）v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **CLOSED — PASS** |
| 目标 addon | `pda_wms_builder` |
| 环境 | Odoo 18 / PostgreSQL `127.0.0.1:5555` / `pda_tv01` / HTTP `127.0.0.1:8071` |
| 模块版本 | `18.0.1.0.6` |
| 测试报告 | [CC-04 ATR v1.0](BeeSmart_PDA_Builder_CC-04_ATR_v1.0.md) |

## 1. 实施记录

### 1.1 CC-04 Action 管理与执行

- 在现有 Action Definition 上补充可信 Method 绑定、参数/返回契约校验、复制/停用/测试入口、引用展示和执行审计；未建立第二套 Action 注册框架。
- 新增 Trusted Business Method 目录和 Action Test 向导。Action Executor 从登记的可信方法解析调用目标，在当前 Odoo 用户的 ORM 环境中调用，验证 Application/发布页实际 Action 引用、参数和 Record IDs；JSON-safe 返回转换与 result schema 校验处于同一回滚边界。
- 通过 CC-02 Runtime Action Registry 注册一个通用 `orm` handler，复用既有事件队列、绑定与异步生命周期保护；没有按业务 Action 或 WMS 对象增加前端分支。
- 后台 ORM Action 管理及 Trusted Method、测试和审计统一由 `PDA Builder Administrator` 控制。Runtime Application 使用授权和业务 ORM ACL/Record Rules/Method 保持分离。

### 1.2 TD-039 权限简化

根据用户补充的 Builder 产品原则和权限边界，核查并修订当前实现及后续设计。确认 Builder 是面向可信管理员的低代码开发工作台，不应按 Application、组件、Action、脚本作者/审核等拆分成细粒度角色。

实施变更：

- 引入单一 `group_pda_builder_admin` 管理组，统一管理 Builder 配置、Action、可信 Method、JS 资产、审核和发布。
- 原有子角色 XML IDs 保留为隐藏、无 implication 的废弃组，避免升级期失去旧 external ID；正式 ACL、规则、菜单和业务逻辑改用统一 Builder 管理组。
- 没有把旧子角色成员自动提升为新的 Builder Administrator，也没有改动现有用户组成员关系，避免模块升级隐式扩大管理权限。后续环境部署若需迁移管理员名单，应由环境管理员明确分配唯一新组。
- 移除 Action Definition 的 `authorized_group_ids` 与 `allowed_company_ids` 配置字段、Action 级用户组/公司判定及其规则。Odoo 升级日志记录这两个先前 CC-04 草案字段定义已删除。
- 保留 Action 登记、可信 Method 来源、参数/结果契约、页面实际引用、事务回滚、异常脱敏及审计。Builder 管理权不自动授予任何 Application 运行权；Executor 使用当前操作用户 ORM 环境，不调用 `sudo()` 执行业务 Method。
- 将批准决策 TD-039 及其适用边界同步写入 `AGENTS.md`、SRS、TDD、Technical Decision Log、Design Traceability、Implementation Plan 和 CC-04 Work Package。
- 在 `AGENTS.md` 新增通用工具产品建设原则：以管理员构建和交付效率为首要目标；平台不替配置者决定业务流程；充分复用 Odoo；避免过度抽象/配置/授权；参考成熟 Builder 交互；自动化 PASS 不代表产品目标达成；以是否能快速灵活交付不同货主 Application 作为最终评价标准。

## 2. 修改范围

### 2.1 产品代码和测试

- `addons/pda_wms_builder/__manifest__.py`
- `addons/pda_wms_builder/models/__init__.py`
- `addons/pda_wms_builder/models/action_definition.py`
- `addons/pda_wms_builder/models/action_executor.py`（新增）
- `addons/pda_wms_builder/models/action_test_wizard.py`（新增）
- `addons/pda_wms_builder/models/trusted_method.py`（新增）
- `addons/pda_wms_builder/models/application.py`
- `addons/pda_wms_builder/models/application_version.py`
- `addons/pda_wms_builder/models/definition_validator.py`
- `addons/pda_wms_builder/models/script_asset.py`
- `addons/pda_wms_builder/security/ir.model.access.csv`
- `addons/pda_wms_builder/security/pda_wms_builder_security.xml`
- `addons/pda_wms_builder/views/pda_wms_builder_views.xml`
- `addons/pda_wms_builder/static/src/js/runtime_orm_action.js`（新增通用 handler）
- `addons/pda_wms_builder/static/tests/runtime_queue.test.js`
- `addons/pda_wms_builder/tests/__init__.py`
- `addons/pda_wms_builder/tests/test_action_and_script_metadata.py`
- `addons/pda_wms_builder/tests/test_action_executor.py`（新增）
- `addons/pda_wms_builder/tests/test_application_lifecycle.py`
- `addons/pda_wms_builder/tests/test_management_views.py`
- `addons/pda_wms_builder/static/description/`（模块图标资源目录；图标沿用先前已授权交付）

Runtime 核心没有新增仓储业务分支。CC-04 允许新增的前端代码限于一个通用 ORM Action handler；`runtime.js` 等既有 Runtime 主流程不针对 WMS 或每个 Action 增加专用代码。

### 2.2 设计与工作包文档

- `AGENTS.md`
- `docs/design/BeeSmart_PDA_Builder_SRS_v1.1.md`
- `docs/design/BeeSmart_PDA_Builder_TDD_v1.1.md`
- `docs/design/BeeSmart_PDA_Builder_Technical_Decision_Log_v1.1.md`
- `docs/design/BeeSmart_PDA_Builder_Design_Traceability_v1.1.md`
- `docs/implement/BeeSmart_PDA_Builder_Implementation_Plan_v1.0.md`
- `docs/implement/BeeSmart_PDA_Builder_CC-04_Work_Package_v1.0.md`

本次形成的权限简化是已批准基线补充，不改变冻结需求编号、优先级、整体范围或 CC 顺序。历史 TV 报告、旧版本决策记录和历史测试证据未改写。

## 3. 环境操作及数据影响

- 使用经核验的 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`，目标是 PostgreSQL `127.0.0.1:5555`、数据库 `pda_tv01`、HTTP `8071`；密码未输出、未写入仓库或报告。
- 通过 Odoo 命令执行 `-u pda_wms_builder --test-enable` 升级并运行测试，随后使用同一配置重新启动 Odoo。最终监听进程 PID 为 38206，监听 `*:8071`，日志位于 `/private/tmp/pda-builder-cc04-odoo-final.log`。
- Odoo 模块升级更新 addon 数据模型、访问控制、组、视图、菜单和静态资源；升级日志显示此前草案里的 Action 组/公司字段元数据删除。此为权限简化所需的正式模块升级变更，不是只读操作。
- 测试用户、权限及 Action fixture 仅在 Odoo 自动化测试事务中构造并随测试回滚。浏览器查看 ORM Action 列表及打开新建表单时没有保存 Action；未主动创建、修改或删除测试主数据、用户或业务单据，未执行真实 WMS/库存事务。
- 没有新建数据库、PostgreSQL 实例、端口或安装无关模块；没有访问/修改 `55432` 历史源实例。

## 4. 实际验证命令与结果

后端测试及模块升级命令、Hoot 测试、静态检查及计数差异详见 [ATR v1.0](BeeSmart_PDA_Builder_CC-04_ATR_v1.0.md)。

实际结果：后端最终结果行 `0 failed, 0 error(s) of 32 tests`；Hoot 页面实际执行 `14/14 passed`；Python 编译、XML 解析、`git diff --check` 均通过。首次权限简化后的 r1 有一项断言失败，修正测试预期后 r2 全量通过。Odoo 测试统计行报 42 的原因已查明：统计实现将 5 个测试类各自的 setUpClass/tearDownClass 共 10 个生命周期统计条目计入 `tests`，实际测试仍为 32 项，详见 ATR。

## 5. 偏差和遗留

- 不存在 CC-04 业务流程扩围；没有启动 Designer、真实 WMS 集成、设备验收或 CC-05 及后续 CC。
- CC-04 是中间技术交付，未执行真实入库/出库、库存变更或最终 HVR；这些按冻结 Implementation Plan 留给后续 CC。
- Odoo 的 42 与 32 测试统计差异已依据本机 Odoo 源码确认是类生命周期统计条目造成；Odoo 最终结果行确认运行的 32 项全部通过。
- 测试日志中的既有 WorldDepot 字段/方法弃用警告仍存在，未在本 CC 改动其源码。

## 6. 结论与状态

CC-04 已完成工作包范围内的实现、自动化测试、组件集成测试、浏览器管理界面检查及报告。

**实施结论：CLOSED — PASS。**
