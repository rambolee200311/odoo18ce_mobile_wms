# BeeSmart PDA Builder CC-04 Work Package v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **Draft / For Review — 尚未授权实施** |
| 基线 | Approved Implementation Plan v1.0；冻结 SRS v1.1、TDD v1.1、Technical Decision Log v1.1、Design Traceability v1.1 |
| 前置 CC | CC-01 CLOSED — PASS；CC-02 CLOSED — PASS；CC-03（含 CC-03-SUP-01）CLOSED — PASS |
| 目标 addon | 现有正式 addon `pda_wms_builder`；不新增独立必装 addon |
| 需求 | ORM-001..008；SEC-002、SEC-003、SEC-008；NFR-007 |
| 验收关联 | AT-04 的 Action 管理、受控调用、服务端安全和返回绑定子集；Designer 选择/参数编辑 UI 与 AT-04 全场景由 CC-05/最终集成 CC 完成 |
| 授权 | 本文仅供评审；CC-04 实施须另行授权 |

## 1. 工作目标

在 CC-01 已有 ORM Action Definition 管理基础上补齐配置校验、测试和授权目录；实现受控的 `model.method` 执行服务，并把它接入 CC-02 已有 Runtime 事件队列、绑定及结果处理链路。页面只能引用服务端登记的 Action stable key 和调用契约版本，通过现有 JSON binding 提供 `record_ids`、`args`、`kwargs`，再用现有 `call.assign` 将安全返回值绑定到 Runtime 状态。

每新增一条数据库 Action Definition，只能配置已有 Odoo Method、参数/结果契约和授权；不需要新增 OWL Action、修改 Runtime 分支或修改 Registry 源码。CC-04 允许新增一次共享的 ORM Action handler/service 集成；此后不同的业务 Action 仍只通过 Odoo 后台配置登记。

复用现有 Action Definition、Component/Plugin Descriptor、Registry、Resolver、Runtime、引用索引及审计基础。不得再建一套 Action Registry、页面配置协议、变量表达式或执行框架。

## 2. 源码基线、已有能力与差距

本工作包根据仓库当前正式源码核对；以下已有能力应直接复用，不应重复建设。

| 当前源码 | 已有实现 | CC-04 尚需完成 |
|---|---|---|
| `addons/pda_wms_builder/models/action_definition.py`：`PdaWmsBuilderActionDefinition` | 有 stable key、Model、Method、`invocation_style`、授权组/公司、args/kwargs/record IDs/result schema、contract revision、active、CRUD 权限检查、审计；`copy()` 生成新 key 且默认停用；逻辑删除被拒绝。 | 完善已存在的定义和校验逻辑，不另建 ORM Action 模型。校验目标模型/方法实际可用及允许调用、schema 完整性、参数/返回约束；补齐安全的后台测试入口。 |
| `addons/pda_wms_builder/views/pda_wms_builder_views.xml`：ORM Action list/form | 已有基础字段配置界面和只读引用关系列表；Action Manager 菜单已存在。 | 增补易用的参数/返回 schema 编辑说明、复制/测试操作和测试结果；只有确有必要时才新增视图字段。 |
| `addons/pda_wms_builder/models/reference_index.py`：`PdaWmsBuilderReferenceIndex` | 引用是从 Application JSON 派生的只读索引，可重建；Action Definition 有只读 One2many 引用视图。 | 确保调用契约 revision 被索引，并能显示草稿/发布应用、页面和 JSON path；不创建平行引用事实源。 |
| `addons/pda_wms_builder/models/definition_validator.py`：`_validate_call()` | 对 `type=orm` 的调用仅检查 Action key 是否存在并收集引用。 | 发布校验确认 Action active、调用契约版本兼容、引用形状和参数映射符合服务端 Action Definition；执行时仍独立复查实时授权。 |
| `addons/pda_wms_builder/static/src/js/runtime.js`：`processEvent()`、`executeCalls()` | 已有串行事件处理、Validator、异步 Action 委派、`variables.result`、`call.assign`、页面生命周期隔离。Action handler 通过 `pda_builder_runtime_actions` Registry 按 type 查找。 | 注册一个共享 `orm` handler，解析已有绑定并调用服务端 Executor；接收返回 envelope 后交给现有 result/assign 流程。不得按 Action key 写专用前端代码或增加 WMS 分支。 |
| `addons/pda_wms_builder/models/runtime_service.py`：`get_published_page()`、Descriptor 查询 | 发布页加载会校验当前组件/插件并返回对应目录；没有 Action 执行端，也没有 Action metadata catalog。 | 增加受授权 Action catalog/执行服务，Action 目录不混入 Component/Plugin Registry，也不把可执行权限发给浏览器。 |
| `addons/pda_wms_builder/models/audit_event.py`、`tests/test_action_and_script_metadata.py` | Action create/update、contract revision、copy、停用、引用索引和角色拒绝已有实现及事务测试。 | 补齐 Method/参数 schema 拒绝、Action 测试、执行审计、实时权限、实际 Executor 和 Runtime 集成测试。 |
| `tv/pda_wms_builder_tv01/models/action_registry.py`、`tests/test_action_executor.py` | TV-01 验证数据库登记 key、服务端解析目标、当前用户访问、参数限制、record IDs、JSON 结果安全化和拒绝行为。 | 作为行为/测试参考，按正式模型和安全边界重新适配；不得把 TV addon 当成正式依赖或直接照搬其业务/测试固定项。 |

当前正式 Runtime 没有注册 `orm` Action handler；正式服务端没有执行已配置 Action 的 Executor。CC-03 的 ORM Action Plugin Descriptor 仅描述契约，不是 Action Definition 目录或执行器。Action Key 即使可通过页面 Validator，也不能因此视为已能执行。

## 3. 范围与技术约束

### 3.1 完善现有 Action Definition 管理

- 保留 `pda.wms.builder.action.definition` 为唯一可配置 Action 目录；复用其 stable key、contract revision、`active`、`model_id`、`method_name`、调用方式、参数/返回 schema、授权组/公司、审计及引用关系。
- 保留现有创建、编辑、复制、停用与引用能力；补充必要的字段说明、参数/结果契约校验、目标模型/公开方法存在性与可调用性检查。拒绝私有、缺失、被平台禁止或危险的通用 CRUD/管理方法；不能仅以“公开 Python 方法”判定安全。
- Action Manager 负责登记调用目标与 schema，不因此获得业务数据访问权。配置的 `authorized_group_ids`、公司范围、当前用户 ACL/record rules 和业务 Method 内部检查共同生效；无授权组或 scope 不匹配时必须拒绝。
- Action 修改如影响 Model、Method、调用方式、组/范围或参数/返回契约，应沿用现有 revision 管理并推进 contract revision。复制出的定义保持独立、默认停用；被引用的 Action 不物理删除。
- Odoo 后台 Action 测试需能输入 schema 允许的 Record IDs、args/kwargs，并查看脱敏结果或可操作错误。测试仍以当前用户运行并遵守 ACL、record rules、业务 Method。具有写入副作用的调用只能在服务端确认的授权非生产环境中由用户显式执行；不得用浏览器 `preview`/`test` 参数决定环境，也不得从纯 UI/Mock 预览触发真实 Action。此处只落实 Action 测试需要的最小 server-side environment-profile 门禁，不开发 CC-06 的三种预览模式或 Designer 调试 UI。自动化写入测试使用专用测试模型/方法并在 Odoo 测试事务回滚，不调用库存业务。
- 引用查看消费现有派生索引；若源配置 revision/checksum 变化或索引缺失，按现有 Validator/引用服务重建。Action 的 Model/Method 和参数/返回说明可导出为 CC-05 可消费 metadata，但本 CC 不实现 Designer UI。

### 3.2 受控 Executor 与 Runtime 事件链路

一次配置好的 ORM 调用按此路径工作：

`Runtime Event Queue → processEvent() / Validator → executeCalls() → Registry 中唯一通用 orm handler → 服务端 Action Executor → 当前用户 env 的 model.method → JSON-safe result → variables.result / call.assign → OWL 刷新`

- 浏览器请求仅含已发布 Application/Page 上下文、Action key/契约 revision 和经过现有 JSON binding 解析的 `record_ids`、`args`、`kwargs`。服务器从 active Action Definition 读取唯一目标 Model/Method、调用方式、schema 和授权；忽略/拒绝客户端提供的替代目标、用户、公司、权限、Odoo context 或 `sudo` 指示。
- 复用现有 `type: "orm"` JSON Action 节点和 `$bind`、`$event`、`$result` 等已定义绑定语法。Action 返回值由现有 `call.assign` 映射，不新增第二套 return mapping 语言。解析器必须区分 `args`、`kwargs`、`record_ids` 的约定，并拒绝歧义/重复表达；页面 JSON 不得发出任意 RPC。
- server-side Executor 在每次调用时重新读取 Action Definition，核验 key/contract revision、active、Action groups/company scope、当前用户 Application 权限、模型访问、record IDs 存在及当前用户 ACL/record rules；recordset 调用逐条确认记录在目标 Model 且当前可访问。
- Action 和业务调用必须始终基于当前 `self.env` / `env.user`，不得用 `sudo()` 执行目标 Model.Method、读取/改写业务记录或绕过用户 ACL。若现有 Action Definition ACL 不允许普通作业用户读取服务端配置，允许 Executor 对 active 定义做窄范围、只读的内部查找，再以原始当前用户环境独立复核 groups/company/scope；不得把提升权限的记录集传给业务 Method，也不得把定义的敏感字段原样暴露给客户端。Audit 写入可按 CC-01 既有实现使用受限 sudo，但不能与业务执行权限混淆。调用业务 Method 时保留其 Odoo transaction、约束、业务校验和异常；服务端不复制库存规则。
- 根据 `args_schema`、`kwargs_schema`、`record_ids_schema` 验证必填、JSON 类型/结构、额外字段、长度、深度和数量上限。目标 Method 应确实存在且公开可调用。禁用任意通用 `create/write/unlink` 逃逸；要实现写入必须调用登记过的业务 Method 并满足 Action policy、ACL 和业务约束。
- 返回值经 server-side JSON-safe 转换和 `result_schema` 检查，限制数据规模、深度及可见字段；拒绝不可序列化、超限或超出授权的数据。Runtime 只把成功返回的 JSON-safe 数据放入 `result`，再按 `call.assign` 更新 `state`。失败用安全的业务错误/追踪标识反馈；不能泄漏 Python traceback、凭证、敏感参数或越权记录。
- Odoo RPC/OWL 异步请求完成后继续使用 CC-02 generation/page lifecycle protection；失效页面不能消费迟到结果、绑定状态、继续旧事件步骤或显示旧上下文的消息。Runtime 不重试写入 Action，结果不明时从服务端读取业务事实恢复。
- 执行日志记 Action、当前用户、Application/Page、结果类别、失败分类和时间；仅记录脱敏摘要。重用现有审计模型，不重复建设第二套执行日志表，除非实际字段不足并在实施记录说明最小扩展。

### 3.3 配置版本、权限及目录边界

- Application 发布快照可固定 Action stable key 与调用契约 revision；不得固定 Action 是否 active、用户/组授权、Odoo ACL/record rules、公司范围或业务 Method 授权。每次执行实时重查。已发布旧快照不能绕过 Action 停用、契约不兼容或即时撤权。
- 对现有 JSON `action.version`（字符串）、模型 `contract_revision`（正整数）和引用索引 `target_revision`（字符串）建立一套规范往返映射；不再造另一字段或两个独立版本来源。发布验证、引用展示、Executor 请求均使用同一契约 revision 语义。
- Action metadata/catalog 是由当前数据库的 Action Definition 生成的数据；它不是 WMS `orm_action` Plugin Descriptor。按调用者是否有权配置/引用和 Action 的 scope 过滤目录；不能用目录可见性代替执行端授权检查。
- Action Manager 的定义管理权限与操作员的运行权限分开。被授权维护 Action 的用户不自动获得其业务 Method、记录或公司数据访问权。

## 4. 明确不在 CC-04 范围内

- 不重新建 Action Definition 模型、Component/Plugin Registry、Runtime 事件队列、Page JSON 或引用索引；不为每条 Action 注册一个插件或写一段前端代码。
- 不实现 Application/Menu/Page Designer 的 Action 选择器、完整参数编辑器或可视化属性面板；仅提供可供 CC-05 消费的 Action metadata/catalog 与集成契约。
- 不实现 CC-06 的 UI-only/Mock/授权真实业务三种 Designer 预览、调试面板或 JS 执行。本 CC 只为 Action 管理测试落实 TDD 所需最小服务端环境门禁。
- 不开发真实 WorldDepot、入库、出库、托盘、盘点业务 Method；不修改已有 WMS 业务 addon，不调用库存写入，不改变主数据或库存。
- 不引入任意 RPC、任意 `model.method` 直传、通用任意 CRUD、Python/SQL/eval、默认 `sudo()`、强制统一 Adapter 或统一 Plan/Fact 模型。
- 不扩大 Implementation Plan，不改冻结 SRS/TDD 或 CC-05/06 的责任边界，不新增 CC，不要求人工 HVR。

## 5. 测试环境与实施边界

- 唯一环境为 `127.0.0.1:5555 / pda_tv01 / 127.0.0.1:8071`，Odoo 配置为 AGENTS.md 指定的 `pda_tv01_5555.conf`。实施开始前依 AGENTS.md 核对正在使用的配置、数据库和 addons 路径。
- 本工作包评审不授权安装/升级 addon、改系统参数或写数据库。CC-04 实施需另行授权；届时只升级 `pda_wms_builder` 及其明确必要依赖，不新建数据库/端口/账号、不重置已有主数据、不安装无关模块。
- 所有数据库核验和测试数据管理只通过 Odoo ORM。自动化事务内可为专用测试模型/方法准备 Action、测试用户和配置并回滚；不得在 PostgreSQL 直连、SQL、`psql` 或外部驱动操作数据库。
- 不把 `55432` 历史 PostgreSQL 源实例用于 CC-04；不接触生产环境。

## 6. 交付物

1. 对现有 `pda.wms.builder.action.definition` 的增量完善：目标/schema 校验、必要的 Action 测试控件及安全结果；不新建平行 Action 定义目录。
2. 当前用户可见、权限过滤的 Action metadata/catalog 服务，含 Model/Method 标识、调用方式、授权说明、参数 schema/default/required、返回描述/schema 和 contract revision，供 CC-05 消费。
3. 受控服务端 Executor/API：服务端目标解析、参数/record 权限验证、当前用户 Odoo ORM 调用、JSON-safe result、异常安全返回和执行审计。
4. 一个通用 OWL `orm` handler，通过 CC-02 Runtime Action Registry 接通现有事件链；不新增按 Action 定义数量增长的前端代码。Runtime 侧沿用既有绑定、事件队列、变量隔离和迟到结果保护。
5. 复用并完善 Action 引用索引/引用展示与 contract revision 验证；source JSON 仍是引用事实源，派生索引仍可重建。
6. Odoo 后端 TransactionCase、服务/OWL 集成 Hoot、Action 安全拒绝矩阵及测试记录。
7. `BeeSmart_PDA_Builder_CC-04_ATR_v1.0.md` 和 `BeeSmart_PDA_Builder_CC-04_IHR_v1.0.md`；二者是 CC-04 关闭必需交付物。

## 7. 验收标准

- Action 定义后台沿用现有 Model/视图和 stable key；授权管理员能创建、编辑、复制、停用、做安全测试并查引用。复制产生独立、默认停用的记录；已引用定义不物理删除；关键变更按现有机制推进契约 revision。
- Model/Method 不存在、私有、禁止、危险通用 CRUD 或不兼容调用形状时，Action 配置/执行被服务端拒绝。不能只验证方法名不是 `_` 开头。
- 管理界面提供 Action Test 输入和结果；运行时使用当前用户权限及服务端 environment profile。浏览器字段不能把生产请求变成测试请求；有副作用的测试在未识别/未授权测试环境不可执行，不通过纯 UI/Mock Preview 执行。
- 任意新建 Action Definition 只需后台配置 Method、schema 和授权，不需要修改 Runtime、前端 Action 代码、Component/Plugin Registry 源码或模块代码。
- 不同 model.method 可采用合法的 model/recordset 调用、不同 `args`/`kwargs`/`record_ids` 参数和不同 JSON 返回结构；不要求一 Method 一个 Adapter。
- JSON `type=orm` 调用进入唯一通用 OWL handler，再由服务端 key 解析实际目标。客户端无法覆盖 Model、Method、调用用户、company、context 或权限；页面使用现有 Action 节点和绑定语法。
- 服务端检查 unknown/missing/stale revision、inactive、当前组撤权、公司或 Application scope、未授权 model/method、参数错误、越权/不存在 Record IDs；在发布后停用或撤权后旧快照请求被拒绝。
- 使用当前 `env.user`、无默认 sudo；实际读写受 Odoo ACL、record rules、业务 Method 和 Odoo transaction 约束。Method 异常不产生伪成功结果；安全错误不含 traceback/敏感值。
- JSON-safe 返回通过 result contract 后进入 `variables.result`；现有 `call.assign` 能把嵌套返回路径写入 `state` 并刷新 OWL。异步页面失效时迟到结果不更新状态或触发旧页操作。
- Action 引用视图显示 draft/published source、Application/Page、revision/path；引用派生索引可从 JSON 重建，修改/停用不改写发布快照。
- 事件队列/真实 ORM Action 不在 Designer 纯 UI/Mock 预览中执行；完整预览隔离 UI 由 CC-06 实施，本 CC 对服务端执行 capability 做隔离测试。
- CC-04 以自动化与组件/服务集成测试、ATR/IHR 通过关闭；不执行真实仓库 HVR。AT-04 的完整 Designer 流程不能在本 CC 提前标记整体 PASS。

## 8. 自动化与集成测试设计

| 测试组 | 覆盖重点 |
|---|---|
| Existing Definition regression | 现有 CRUD/Action Manager 权限、copy 新 key 且 inactive、不可 unlink、revision 更新规则、审计及引用视图保持兼容。 |
| Definition validation | 未知模型/方法、私有/禁止方法、错误 call style、无效 JSON schema、缺少执行授权、空/异常 scope 和非法 revision 拒绝；复制后独立编辑。 |
| Catalog / metadata | 权限过滤、active 状态、参数/default/required、返回契约和 revision；Designer 不可见未授权敏感 Action；目录数据不授予执行权限。 |
| Runtime → ORM Action | 真实 OWL `dispatch` 事件经 FIFO、`executeCalls`、一个通用 `orm` handler 到测试 ORM Method；`$event`/`$bind` 输入、`record_ids`/args/kwargs、异步返回、`result` 及 `call.assign` 更新和组件刷新。 |
| Invocation styles | 用专用测试模型覆盖 model method、recordset method、不同参数签名及不同返回 shape；recordset 有/无记录、跨模型、缺失或无权 ID 均拒绝。 |
| Security live checks | 未知/停用/stale Action、发布后撤权/改 company scope、无 Action group、普通用户直接 RPC、手工修改客户端 Model/Method/context、ACL/record rule 拒绝、危险 `create/write/unlink` 直调拒绝。 |
| Transaction / result / exception | 专用测试 Method 成功与受控写入、业务异常回滚、无副作用错误、非 JSON/超深/超大返回拒绝、result schema/字段可见性、错误脱敏与审计。测试数据由 TransactionCase ORM 创建并回滚。 |
| Action test gate | 有/无服务器认可的测试 environment profile、当前 Action Manager 身份、普通用户拒绝；写入型测试不通过浏览器参数绕过环境门禁，不触达真实仓储事实。 |
| Runtime lifecycle | Action 延迟返回期间切换/卸载页面；迟到结果不写 state/result、不显示旧消息、不执行旧页路由；Action 失败后事件队列仍恢复。 |
| Preview capability boundary | Mock/UI-only 入口不能调用 ORM endpoint；服务端不信任 `preview=true`、客户端 user/company 或 `sudo` 字段。CC-06 完整三模式视觉测试不属于本 CC。 |

CC-04 不重复执行 CC-01/02/03 全套回归；根据变更运行相关后端测试及 `@pda_wms_builder/runtime_queue`、Action 集成 Hoot 和必要兼容回归。真实浏览器可用于管理/调用界面组件验证，但不能以浏览器提示替代 ORM 返回及事务断言。

## 9. SRS / Implementation Plan 追溯

| 需求 | CC-04 承接范围和验收边界 |
|---|---|
| ORM-001 | 交付统一 Action key/参数/返回调用契约及 Runtime 消费；可视 Designer Action 选择 UI 归 CC-05。 |
| ORM-002 | 由定义目录输出受权限过滤的 Model/Method/调用/组/参数/返回 metadata；实测未授权项不泄漏。 |
| ORM-003 | 现有 JSON Action binding 中的 Record IDs、args/kwargs、结果变量映射经集成测试；不增加第二套表达式。 |
| ORM-004 | Executor 可分别调用不同业务 Method；本 CC 用专用测试模型证明，不实现真实 WMS Method。 |
| ORM-005 | 当前用户、Action active/scope、ACL、record rules、参数及目标记录均服务端校验。 |
| ORM-006 | ORM transaction、异常安全返回、受控写入回滚和结果限制有自动化覆盖；实际幂等由被调用业务 Method 负责。 |
| ORM-007 | 不新增统一 Plan/Fact 表或统一业务接口；以两个不同签名/返回的测试 Method 验证。 |
| ORM-008 | 复用现有后台模型与生命周期，补足测试、目标校验、metadata 和引用；Action 新增不改 Registry 源码。 |
| SEC-002 | 每次执行复核用户、Application/公司 scope、record ACL/rules 和业务 Method 权限。 |
| SEC-003 | 未登记 Action、任意 Model/Method 直传、非法参数、危险通用 CRUD 和越权 Record IDs 被拒。 |
| SEC-008 | 不泄漏服务器异常细节或敏感参数；该需求在本 CC 仅覆盖 Action 异常/审计，不提前实现 JS 审核工作流。 |
| NFR-007 | metadata/result 不包含当前调用者授权范围外的数据。 |
| AT-04 | 本 CC 关闭 Action 管理、受控执行、绑定、权限/拒绝和引用子集；完整 Designer 选择/编辑与跨场景验收仍按 CC-05/CC-09 计划完成。 |

## 10. 复用资产和实现禁区

| 资产 | 复用方式 |
|---|---|
| CC-01 Action Definition、security group、audit event、reference index | 增量扩展，不重建；保持授权、审计、配置事实与可重建索引的现有边界。 |
| CC-02 Action JSON、binding resolver、`executeCalls()`、事件队列 | 保持单一协议和调用顺序；只注册通用 ORM handler，并遵守 generation 生命周期。 |
| CC-03 `pda.wms.builder.plugin.descriptor` ORM Action contract | 仅供契约/元数据兼容检查；不把数据库 Action 记录伪装成可执行代码 Plugin。 |
| TV-01 executor 与测试 | 复用测试场景和安全结论，按正式类/权限/运行环境重新实现。 |
| TV-03 Model.Method fixtures | 只作异构参数和返回 shape 参考；不依赖 WorldDepot，不触碰业务库存。 |

不得把 Model/Method 编码进 JS registry；不得让 ORM Action Descriptor 直接带 Python callable；不得从页面 JSON 接收 RPC path、完整 Odoo context、uid、权限或 sudo；不得绕过发布 Validator 或当前 ORM 权限。

## 11. 风险和关闭规则

- **公开方法不等于安全方法：** Action Definition 必须验证并限制目标；用户登记权限与业务访问权限分离。对于无法安全限制的通用 CRUD/管理方法 fail closed。
- **模型/方法升级：** Module 更新后可能移除或改变签名；启动/发布/执行均应安全检测，错配时拒绝而非猜测参数或重放调用。
- **已提交与迟到结果：** 客户端取消旧事件不撤销已提交的 ORM transaction。未知写入结果禁止自动重试，须由后续 Get Fact/业务 Method 恢复。
- **Action Test 环境：** 当前 CC-04 先接入 TDD server-side environment profile 最小门禁；不得以尚未完成的 CC-06 预览能力作本 CC 前置，也不得从浏览器参数推断环境。
- **关闭条件：** 本工作包范围内的 Action 管理、Runtime/Executor 集成、权限/事务/异常拒绝用例及自动测试全部通过；ATR/IHR 完成，结果区分 PASS/INCOMPLETE。完整 HVR 和完整 AT-04 业务闭环按 Implementation Plan 留至后续 CC。

**评审说明：** 本文件是 CC-04 Work Package v1.0 草案。评审通过且另行获得 CC-04 实施授权前，不修改产品源码、不升级 addon、不写入 `pda_tv01`。本轮不实施 CC-04。
