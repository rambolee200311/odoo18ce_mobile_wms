# BeeSmart PDA Builder CC-04 Work Package v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **Draft / For Review — 尚未授权实施** |
| 基线 | Approved Implementation Plan v1.0、冻结 SRS v1.1、冻结 TDD v1.1、Technical Decision Log v1.1、Design Traceability v1.1 |
| 前置 CC | CC-01 CLOSED — PASS；CC-02 CLOSED — PASS；CC-03 CLOSED — PASS（以其关闭记录为准） |
| 目标 addon | 现有正式 addon `pda_wms_builder`；不新增独立必装 addon |
| 需求 | ORM-001..008；GEN-005；SEC-002、SEC-003、SEC-008；NFR-007 |
| 验收关联 | AT-04 为主；AT-02 仅验证 Runtime 收到已配置、受控的 Action contract，不提前验收 Designer UI |
| 授权 | 本文仅供评审；CC-04 实施须单独授权 |

## 1. 工作目标

在已有 Application 配置、Page Definition JSON、Component/Plugin Descriptor、Registry、Resolver 和共享 OWL Runtime 基础上，交付可由授权管理员维护的 ORM Action Definition，以及通用、服务端受控的 `model.method` Executor。页面引用稳定 Action key 和参数映射；服务端按当前数据库配置、当前用户权限和业务对象权限即时决策。新增 ORM Action Definition 不要求修改 Registry 源码。

CC-04 应复用 CC-01 已有的安全组、审计及配置生命周期，CC-02 的 Action 引用和结果绑定合同，以及 CC-03 提供的 ORM Action Plugin metadata。不得再建一套 Action Registry、运行时调用框架或 Action JSON 语言。

## 2. 前置与约束

- SRS v1.1、TDD v1.1、Implementation Plan v1.0 及关联决策/追溯文档为冻结基线。若发现字段级或接口级选择未在 TDD 固定，由 CC-04 工作包实施设计确定，不改变既有行为决策。
- 复用核心 addon 已有的 `pda.wms.builder.plugin.descriptor`、Action 引用校验、Application/版本/引用服务、Runtime 事件队列和 CC-03 ORM Action contract descriptor。新增 Action 数据定义是管理员配置资产，不是新的可执行代码插件。
- 正式开发测试环境为 `127.0.0.1:5555 / pda_tv01 / 127.0.0.1:8071`。未经 CC-04 实施授权不得升级模块或写入数据。不得新建数据库、端口、测试账号、无关模块或测试主数据。
- Runtime 只提交 Action key、调用上下文及已绑定参数；客户端不得指定任意 Model/Method、任意 RPC 路径或 `sudo` 标记。Executor 不将 JSON 参数拼为 Python、SQL 或动态表达式。
- `sudo()` 默认禁止。保留当前 Odoo user、ACL、record rules、业务 Method 校验、事务和异常语义。Action 定义中的调用者范围不能扩大实际用户的访问权。
- Application 发布快照可以固定 Action key 和调用契约 revision；active、安全授权组、当前用户权限、记录规则和业务对象授权每次请求实时核查。停用或撤权必须立即阻断旧快照调用。
- Action 的“测试”能力不能绕过权限/业务校验。带写入副作用的测试只允许在授权非生产测试环境，并须通过明确的测试路径执行；纯 UI 预览及模拟动作不得调用真实写入或业务 Validate。

## 3. 复用范围与实现边界

### 3.1 Action Definition 管理

在 `pda_wms_builder` 中提供授权后台人员可用的定义管理能力：

- 创建、编辑、复制、测试、停用 ORM Action；停用为安全状态切换，不物理删除仍被引用的定义。
- 描述稳定 key、Model、公开 Method、调用方式、接口/契约 revision、Record IDs 来源、`args` / `kwargs` 参数模式、常量或变量映射、默认值/必填/类型约束、返回值说明/schema、可配置授权组与业务适用范围、active 状态。
- Model/Method 是经过管理员授权登记的调用目标。服务端检查模型存在、目标方法为允许公开调用的方法，并执行实现中的拒绝清单/类型校验；不得因 UI 文本可编辑就默许危险通用方法或任意 CRUD。
- 复制生成独立 key/记录；修改、停用或安全范围变化时显示引用的 Application/Page 位置，不能悄悄改写历史发布 JSON。
- 为 CC-05 提供可由 Designer 消费的当前授权 Action catalog/metadata endpoint，包括参数 schema、默认值、类型、required、返回说明、事件/变量映射提示及允许范围。此阶段不实现 Designer UI。

### 3.2 受控 Executor

- 输入为 Action key/revision、声明的调用方式、Record IDs/args/kwargs 绑定后的数据及必要的应用/页面执行上下文。目标 Model/Method 只从服务端 active Action Definition 读取。
- 将 JSON binding 结果按参数 schema 验证、归一化后通过 Odoo ORM 执行已注册 Model.Method；不要求所有 Method 采用统一签名，不改写业务 Model 的事务逻辑。
- 只在已批准的调用方式内支持模型方法调用及记录集调用。Record IDs 必须服务端验证模型/记录存在并可访问；拒绝跨授权范围的记录。未授权 key、停用 Action、revision 不兼容、私有/不存在/拒绝方法、错误参数、越权记录均 fail closed。
- 使用当前 `env.user` 和当前 `env`，默认不 sudo。写入事务与 Method 原子性由 Odoo ORM 保持；业务异常按安全的可操作格式回传，异常和回滚不得泄漏堆栈或敏感值。
- 以规范返回 envelope 支持 JSON 路径映射到 Runtime 的 `result`/state/component binding；保留原始业务返回值的兼容性，不强制每个业务 Method 新建 Adapter。
- 记录受控执行事件、Action、用户、应用/页面上下文、执行结果类别和失败类型；日志不记录凭证、完整敏感参数或未授权业务内容。审计模型优先复用 CC-01，只有确有缺项时才新增最小日志字段。
- 引用关系优先调用既有 Page Definition 引用解析/派生索引服务，明确该索引可重建；不得维护第二个同步事实源。

### 3.3 实际扩展点

| 现有资产 | CC-04 用法 |
|---|---|
| CC-01 Application/版本、组权限、审计及引用基础 | 复用已有 ACL/record-rule、生命周期和审计接口；Action 安全停用实时生效 |
| CC-02 JSON Action reference、参数绑定、结果绑定和异常事件队列 | 维持同一 Page Definition JSON；不在 Runtime 写 WMS/Model 分支 |
| CC-03 ORM Action Plugin Descriptor / metadata | 提供 Action kind、参数字段和返回契约描述，供 Action 管理服务与未来 Designer 消费 |
| TV-01 `action_registry.py` 及测试 | 作为受控 `model.method`、参数验证、权限拒绝和结果映射的行为参考；按正式 Odoo 代码边界审查移植，不把 TV addon 作为产品依赖 |
| TV-03 业务 Method 映射 | 作为调用方式和异构参数/返回结构测试样例，不要求集成真实 WorldDepot 或真实库存业务 |

## 4. 明确不在 CC-04 范围内

- 不实现 Application/Menu/Page Designer 的可视 UI；只交付稳定 Action metadata/catalog。
- 不实现自定义 JS/脚本执行、完整预览台、设备入口、离线同步或发布管理扩展。
- 不编写真实 WorldDepot、入库、出库、托盘绑定或库存业务 Method；不修改现有业务 addon，不改变库存。
- 不要求所有 Method 共用统一 Adapter、基类、参数签名或统一业务持久化模型。
- 不允许任意 RPC/动态 Python/eval/SQL、通用任意 CRUD、静默 sudo 或客户端给出目标 Model/Method。
- 不重建 CC-01 的授权/审计/Action 基础，也不建设多版本代码 Runtime。

## 5. 交付物

1. `pda_wms_builder` 中的可配置 ORM Action Definition 服务端模型、权限与管理视图/API。
2. 受控 Action catalog/metadata endpoint，供后续 Designer 自动发现和参数配置。
3. 参数映射、Record IDs 验证、受控 `model.method` Executor、返回绑定与业务异常处理。
4. Action 引用查询/影响查看，复用现有引用索引或解析服务。
5. 受控执行日志与脱敏规则；如 CC-01 已有可复用模型则不另建平行审计模型。
6. Odoo 后端自动化测试、Runtime/OWL Action 组件集成测试、安全拒绝矩阵与文档。
7. `BeeSmart_PDA_Builder_CC-04_ATR_v1.0.md` 与 `BeeSmart_PDA_Builder_CC-04_IHR_v1.0.md`；两者是 CC-04 关闭必需交付物。

## 6. 验收标准

- 管理员可在 Odoo 后台新增、编辑、复制、停用和测试 Action Definition；新增定义不改 Registry 源码。
- 定义的 Model/Method/调用方式/Record IDs/args/kwargs/参数 schema/返回说明/权限范围可持久化、校验并被授权目录发现；复制结果与源定义可独立修改。
- 页面 JSON 仅引用已注册且 active 的 Action key/revision；未知/未授权 Model.Method 不可通过 JSON 参数覆盖目标调用。
- 单个 ORM Action 支持记录集或模型调用中至少一种明确定义方式，并允许不同方法拥有不同合法参数和返回结构；不用每个方法开发 Adapter。
- 常量、事件变量、页面变量和 Record IDs 可按 binding schema 映射到方法参数；成功结果映射到 Runtime 变量后刷新组件。
- 缺失 Action、停用 Action、调用版本不兼容、无权组、用户权限撤销、ACL/record-rule 拒绝、私有/不存在/拒绝方法、非法参数及不可访问 Record IDs 均由服务端拒绝。
- 使用真实 Odoo `env.user`，无默认 sudo；调用受 Odoo 事务保护；业务异常和事务回滚行为有自动化覆盖，且无敏感堆栈/参数泄漏。
- Application/Action 配置版本不能冻结当前授权；action 停用或撤权后已发布旧版本请求立即失败。
- Action 引用关系可查询并列出使用位置，派生索引可用共享引用解析机制重建。
- 可视化/模拟预览不产生真实 ORM 写入；有副作用的管理测试只在已授权非生产环境执行并保留可核查结果。
- 中间 CC 以自动化和组件集成测试为关闭标准；完整业务 HVR 留在 CC-09，CC-04 不要求人工仓库 HVR。

## 7. 测试设计

| 测试组 | 验证范围 |
|---|---|
| Definition lifecycle | 新建、编辑、复制独立性、停用、引用关系、schema/revision 兼容与配置权限 |
| Catalog / metadata | 仅返回当前用户可配置且 active 的 Action；参数类型、必填、默认、返回描述可由 Designer 消费 |
| Parameter binding | args、kwargs、Record IDs、常量与变量映射；缺值、超范围、错误类型/形状拒绝 |
| Executor allowlist | 通过服务端 Definition 找到公开方法；页面无法覆盖 Model/Method；未注册/私有/不存在/禁止方法失败 |
| Security | 当前用户组撤权、用户 ACL/record rule、跨范围记录、停用 Action 和旧 App snapshot 均即时拒绝；无 sudo |
| Transaction / exception | 受控写入测试成功、业务异常回滚、无效方法失败、结果规范化和异常脱敏 |
| OWL integration | JSON 配置 Action、输入绑定、事件队列、异步返回绑定和组件刷新；预览/模拟执行拦截副作用 |
| Reference / audit | 多应用/多页面引用查看、索引重建一致性、成功/失败审计与敏感值脱敏 |

测试数据仅在 Odoo ORM 测试事务内构造并回滚；不得使用 SQL、`psql`、直接 PostgreSQL driver 或改动既有永久测试主数据。写入 Action 集成测试使用专用测试模型/方法，不调用真实库存方法。

## 8. 需求追溯

| 需求 | CC-04 承接和验收方式 |
|---|---|
| ORM-001 | Designer catalog 只提供可授权选择的 Action key；正式选择 UI 留 CC-05 |
| ORM-002 | Action 元数据包含 Model/Method、调用方式、组/范围、参数和返回说明，并应用用户权限过滤 |
| ORM-003 | Record IDs、args/kwargs、常量/输入绑定和返回结果绑定自动化覆盖 |
| ORM-004 | 执行接口可将计划/事实/保存/修改/删除/Validate/Cancel/锁等业务调用配置为独立 Action，不建固定业务引擎 |
| ORM-005 | 当前用户、scope、ACL、record rule 和 Odoo 事务保留并可测试 |
| ORM-006 | 异常、安全返回与原子回滚覆盖 |
| ORM-007 | Action 调用与管理操作留有最小脱敏审计 |
| ORM-008 | 后台创建/编辑/复制/停用/测试与引用查看可用；新增 Action 不改 Registry 源码 |
| GEN-005 | 页面中的写入和确认只能经受控服务端 ORM Action |
| SEC-002 | 执行时检查当前访问者与目标业务记录权限 |
| SEC-003 | allowlist 之外的 Model/Method 和非法参数被拒绝 |
| SEC-008 | 当前用户授权和 Action 安全停用实时生效，不随配置快照冻结 |
| NFR-007 | 未授权范围数据不进入 Action catalog、执行结果或前端 |
| AT-04 | 新建/复制/测试/停用/引用/绑定/权限拒绝全路径自动化覆盖；副作用测试限定非生产 |

## 9. 风险与完成规则

- **通用 Method 的风险：** 任何可从 ORM Action 调用的公开方法都可能有比业务所需更宽的副作用。Executor 必须采用 allowlist 定义并按模型、方法、参数 schema 与当前权限逐项校验；不得以“公开方法”等同于“安全方法”。
- **权限时效：** Action 版本可保持调用合同，不能缓存用户授权结果、active 状态或业务记录权限。测试须在发布之后撤权/停用再执行旧配置。
- **跨 addon 业务边界：** 本 CC 证明受控机制和测试 Method；WorldDepot/库存 Method 集成归 CC-08。
- **关闭条件：** 本工作包范围内自动化、OWL 集成、安全拒绝和配置管理测试通过；ATR/IHR、失败和限制记录完成；环境仍为授权的 `pda_tv01 / 8071`。完整业务 HVR 由 CC-09 执行。

**评审说明：** 本文件是实施工作包草案。批准并单独授权后方可开始 CC-04；当前不得据此实施或修改源码。
