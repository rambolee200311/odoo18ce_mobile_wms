# BeeSmart PDA Builder CC-02 实施历史记录（IHR）v1.0

| 项目 | 内容 |
|---|---|
| 状态 | **CC-02 CLOSED — PASS** |
| 执行日期 | 2026-12-30 |
| 工作包 | [CC-02 Work Package v1.0](BeeSmart_PDA_Builder_CC-02_Work_Package_v1.0.md) |
| 测试报告 | [CC-02 ATR v1.0](BeeSmart_PDA_Builder_CC-02_ATR_v1.0.md) |
| 环境 | Odoo 18 CE；`pda_tv01`；PostgreSQL `127.0.0.1:5555`；HTTP `127.0.0.1:8071` |
| Addon | `pda_wms_builder`，从 `18.0.1.0.1` 升级到 `18.0.1.0.2` |

## 1. 实施摘要

按冻结的 CC-02 契约 v1.1 和 Work Package v1.0 在正式 `pda_wms_builder` addon 增加 Application/Page Definition JSON 协议、共享 Validator、可信 Component Descriptor 模型和 OWL Resolver、受授权的发布快照 Runtime Service、通用 OWL Runtime、6 个最小组件、有界 FIFO 事件队列及页面生命周期隔离。关闭评审追加了 Descriptor 全目录一致性、发布 Application 到 Runtime Renderer 的集成和此前缺项的队列/异步生命周期测试。集成测试发现并修复绑定写入后嵌套动态 OWL 组件未及时刷新的问题。

实施未修改其他 WMS addon、TV addon 或 Odoo 核心；未创建数据库、安装无关模块、增加端口或写入真实库存业务。

## 2. 文件影响

### 正式 addon 修改与新增

- `addons/pda_wms_builder/__manifest__.py`：版本升至 `18.0.1.0.2`；登记 Schema/Descriptor 数据、Runtime assets、Hoot 测试 assets 及 Python `jsonschema` 外部依赖。
- `models/application.py`：新增通过权限/发布状态校验的 Runtime 客户端动作入口。
- `models/definition_contract.py`：保留 CC-01 fail-closed 抽象入口；新增实现继承该模型，不创建第二个 Validator 服务。
- `models/definition_validator.py`：通过统一 JSON Schema 和可信 Descriptor 实现发布、导入、草稿全应用、单页结构校验及跨页面/菜单引用提取。
- `models/component_descriptor.py`：新增受信 addon 描述符模型，持久化最小稳定 `key`、`version`、OWL registry 实现标识及组件 props 描述。
- `models/runtime_service.py`：只读取已发布快照，提供当前授权页及同一批组件描述符；当前用户权限和应用范围在服务端检查。
- `models/__init__.py`、`tests/__init__.py`：注册新增模型与测试。
- `data/application_definition.schema.json`、`data/component_descriptors.xml`、`data/examples/basic_application.json`：协议 Schema、6 个受信内置描述符与一份合法样例。
- `security/ir.model.access.csv`、`security/pda_wms_builder_security.xml`：新增 Descriptor 访问、Application/Version 的 Runtime 读取权限及现有范围规则。
- `static/src/js/component_registry.js`、`runtime_components.js`：通用命名空间 Registry Helper、描述符解析和最小 6 个 OWL 组件。
- `static/src/js/event_queue.js`、`barcode_runtime_base.js`、`runtime.js`：有界串行队列、输入焦点/定时器清理底座、JSON 驱动 Runtime、变量/绑定/条件/事件/导航以及 generation 生命周期隔离。
- `static/src/xml/runtime.xml`、`static/src/scss/runtime.scss`：通用 Runtime 和组件模板/轻量 PDA 布局。
- `tests/test_definition_runtime.py`：Odoo 事务测试；包括样例 JSON 发布到 Runtime Service 集成，以及数据库导出的 Descriptor 与 OWL 注册代码集合一致性测试。
- `static/tests/runtime_queue.test.js`：最终 12 项 Hoot 浏览器用例，覆盖已发布 Runtime 响应集成、连续事件/异步 Parser 串行、变量隔离、迟到 Parser/Validator/Action 保护和队列异常恢复。
- `docs/implement/BeeSmart_PDA_Builder_CC-02_Work_Package_v1.0.md`：记录评审补充并标记 Approved / Baseline、CC-02 实施中。
- 新增本文件与独立 [ATR](BeeSmart_PDA_Builder_CC-02_ATR_v1.0.md)。

### 运行时共享 Registry 冲突规避

TV addons 仍装在相同测试库并可能加载到同一前端 Registry。正式组件实现以 `beesmart_pda_builder.*` 命名空间注册；单一数据库 Descriptor 以公开 `key + version` 映射至该实现标识。这样正式 Runtime 不依赖 TV addon，也不覆盖已装 TV 实现。

## 3. 实际执行与修复

1. 核对 AGENTS 指定环境及 8071 当前服务，ORM 确认数据库为 `pda_tv01`、现有 `pda_wms_builder` 已安装；未更改配置或数据库目标。
2. 编写协议 Schema、Descriptor、Validator、Runtime Service、OWL Runtime/组件/队列及事务和 Hoot 测试；执行 Python AST、XML、JavaScript 语法检查。
3. 首次 Apps 升级因 8071 进程加载了旧 Python registry，测试 ACL 引用了尚未注册的新模型。日志定位后，在授权的同一 8071 配置下重启 Odoo 并重新升级；新模型和 ACL 随后正常注册。
4. Apps 升级后的 ORM 检查确认 `pda.wms.builder.component.descriptor` 已注册、模块版本 `18.0.1.0.2`、6 个受信描述符。样例 Application 通过发布模式 Validator，派生 5 条引用。
5. Odoo 测试运行器在 `--test-enable` 时会尝试启动 HTTP，即使指定 `--no-http` 仍占用配置端口。因此按顺序停止 8071、在同一端口执行升级及后端测试、再用同一配置恢复服务；没有新开临时端口。
6. 后端首次测试报告 1 个失败、2 个错误。错误依据为：测试菜单缺 Schema 必需的 `sequence`/`parentKey`；新建用户测试 fixture 未考虑当前账户扩展的 partner 字段约束。修正菜单后只剩账户 fixture 错误；再改为优先使用既有非管理员内部测试用户、无此用户才事务性创建合法伙伴/用户。最终 23 个模块测试 0 failed、0 error。
7. 首次 Hoot 点击运行时启动全局共用测试树。页面当时报告 2,149 个已完成、16 个其他模块失败，CC-02 自有用例尚未执行。随后显式筛选本 addon 套件，历史初始结果为 9/9 通过；范围外全局运行不作为 CC-02 回归证据。
8. 关闭评审按 Work Package 核对事件队列、异步 Parser 串行、变量隔离、迟到结果与 Descriptor 前后端一致性。补充 OWL 用例发现 `state` 写入后条件 StatusMessage 子组件不刷新；`writeState()` 更新共享渲染修订号后重跑目标浏览器套件，12/12 通过。此修复属于通用绑定刷新，不含业务专用分支。
9. 增加 ORM Descriptor 一致性和后端配置生命周期定向测试。首次 Descriptor 对照测试因测试解析器假设每行一个注册名而失败；按 `Object.entries` 注册列表实际语法修正测试提取后，于 2026-12-30 07:38:05 两个定向测试 2/2 通过。首次全模块运行 23 项 0 failed/0 error 的记录仍保留；没有重复执行全局后端测试。
10. 最终通过 ORM 确认版本、6 个 Descriptor、Application 记录数 0；`/web/login` 为 HTTP 200。自动化用例使用 `TransactionCase` 回滚，没有测试 Application 留存。

## 4. 数据库、安全与环境影响

| 方面 | 影响 |
|---|---|
| 数据库 / Filestore | 在既有 `pda_tv01` 对模块进行 schema/data upgrade，增加 Descriptor 模型结构及 6 条由 addon XML 声明的内置组件描述记录。没有创建新库、修改连接配置、迁移 Filestore 或变更主数据。 |
| 测试数据 | 测试 Application、版本、用户与可能的伙伴 fixture 由 Odoo 测试事务管理并回滚；升级及测试后通过 ORM 确认 Application 记录 0。未永久修改测试用户权限。 |
| 仓储业务 | 入库、出库、库存、WMS、Package、LOT/SN 均无业务写入；CC-02 Runtime 无业务对象分支或业务 Method 实现。 |
| 权限 | 内部用户只读受信 Component Descriptor；发布 Runtime 查询通过 Application/Version ACL、公司/范围记录规则及服务端方法校验。当前用户权限和停用状态仍实时适用，不由版本快照冻结。未进行外部安全渗透测试。 |
| 服务 | 测试期间对现有 8071 服务做必要的停止/恢复，以便测试进程使用唯一已授权端口。恢复后健康检查 HTTP 200，原配置与数据库目标保持不变。 |
| 代码依赖 | `pda_wms_builder` 仍不依赖 TV addon、旧 PDA addon、`stock_barcode` 或 `wd_barcode_lite_core`；新增 Python `jsonschema` 外部依赖用于 Draft 2020-12 Schema 校验。 |

## 5. 回滚方式与遗留风险

- 源代码回滚：按 CC-02 文件差异恢复 `pda_wms_builder` 到升级前 addon 版本。
- 数据库/模型结构回滚：Odoo 18 不提供通用模块降级。若需回到升级前的完全一致状态，应恢复 CC-02 升级前的官方 Odoo 数据库备份及配套 Filestore，再部署旧 addon 源码。本次未额外创建 CC-02 专属数据库备份；实施阶段未执行数据库回滚。
- 本轮新增模型与权限仅为增量结构，没有删除既有数据或字段。直接卸载 addon 会影响该模块数据，不能作为无损回滚替代。
- 仍待后续验收：已发布 Application 真实页面从 WebClient 启动的完整人工端到端流程；Designer/预览；CC-04 ORM Action 执行器；CC-05/06 的 JS 及调试能力；真实仓库业务 Method 集成。它们不属于本 CC 的已完成范围。

## 6. 实施结论

CC-02 按批准范围完成，后端 Odoo 模块测试和 CC-01 回归通过，补充定向后端集成 2/2，OWL/Hoot 浏览器测试最终 12/12 通过，Runtime/Core 无 WMS 专用分支。根据用户关闭评审结论，**CC-02 正式关闭，技术验收 PASS**。未执行人工 HVR；未完成功能仍按 Implementation Plan 交付后续 CC，不改变 SRS/TDD 或 CC 顺序。
