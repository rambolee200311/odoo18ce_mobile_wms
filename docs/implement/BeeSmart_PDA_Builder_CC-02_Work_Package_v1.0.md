# BeeSmart PDA Builder CC-02 Work Package v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **Approved / Baseline — 已冻结；CC-02 CLOSED — PASS** |
| 基线 | Approved Implementation Plan v1.0、冻结 SRS v1.1、冻结 TDD v1.1、[冻结 CC-02 契约 v1.1](BeeSmart_PDA_Builder_CC-02_Contract_v1.1.md) |
| 前置工作包 | [CC-01 Work Package](BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md)、[CC-01 ATR](BeeSmart_PDA_Builder_CC-01_ATR_v1.0.md)、[CC-01 IHR](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md) |
| 目标 addon | `pda_wms_builder` |
| 计划需求 | GEN-001、GEN-002、GEN-005；PAGE-001、PAGE-009、PAGE-010；RUN-001..008、RUN-010、RUN-011；NFR-003、NFR-006、NFR-007 |
| 关联验收 | AT-01 配置驱动 Runtime 基础；AT-02 同一 JSON 定义在 Designer/预览/Runtime 的边界由 CC-02 提供协议与 Runtime 基础，完整 Designer/预览在 CC-05/06 验收 |
| 当前阶段结论 | CC-01、CC-02 已关闭；CC-03 Work Package v1.0 已提交评审，未启动实施 |

## 1. 工作目标

在正式 `pda_wms_builder` addon 中交付唯一 Application/Page Definition JSON 协议、服务端共享校验与引用提取实现，以及业务无关的通用 OWL Runtime。工作包以已关闭 CC-01 的配置生命周期接口为持久化和授权边界，以 TV-01 已验证 Runtime 为迁移参考。实施后，发布校验、Runtime 和后续 Designer/预览都消费同一份定义及同一套结构/语义规则；服务端 Validator 与前端 Resolver 按同一可信 Component Descriptor 契约识别可用组件；CC-03 在此基础上扩展元数据，不另建组件目录。本 CC 仅交付最小可运行组件解析机制，不提前交付完整组件元数据目录或 Designer。

## 2. 前置与执行边界

- SRS v1.1、TDD v1.1、Implementation Plan v1.0、冻结 CC-02 契约 v1.1 和本工作包为范围基线。用户已明确授权本 CC 修改 `pda_wms_builder`、在现有目标环境升级模块和运行测试；授权不覆盖其他 addon、端口、数据库或后续 CC。
- 目标测试环境固定为本机 PostgreSQL `127.0.0.1:5555`、数据库 `pda_tv01`、Odoo HTTP `http://127.0.0.1:8071`。实施获授权后，按 `AGENTS.md` 使用仓库外配置 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf` 核验服务及 ORM 目标。
- 不创建数据库，不使用 55432 历史源实例，不安装与 CC-02 无关模块，不重新初始化 TV 主数据。安装/升级 `pda_wms_builder` 仅限后续 CC-02 授权明确涵盖的动作。
- 所有测试数据准备、查询和清理遵守 `AGENTS.md`、Implementation Plan 及 CC-01 工作包的 ORM 限制。自动化事务可构造测试所需配置并回滚；不得永久修改既有主数据、测试用户或基础权限。
- 不修改冻结 SRS/TDD，不修改现有 WMS 业务 addon，不把 TV addon 作为正式运行依赖，不引入 `stock_barcode` 依赖，不增加 Application/Version/Reference Index 模型，不实施 CC-03 及后续功能。

### 本次评审补充约束

以下两项为本 Work Package 冻结要求，并作为 CC-02 契约 v1.1 的评审补充执行：

1. 服务端 Validator 与前端 Component Resolver 必须消费一致的可信 Component Descriptor 契约及同一注册来源；CC-03 只能在其上增补元数据，不新建组件目录或第二套解析协议。
2. Runtime 需用页面/执行生命周期标记隔离异步返回。页面切换或组件卸载后，旧页面 Parser、Validator、Action 的迟到结果不得更新当前页面数据/显示，不得继续运行旧页面后续步骤或执行旧页面通知、焦点和导航操作。已发出的服务端请求是否已提交由服务端事务决定，客户端不得声称可以撤销。

本补充不变更 SRS/TDD 和 CC 顺序，不增加其他功能范围。

## 3. 现状依据与职责交接

### 3.1 CC-01 正式 addon

- `addons/pda_wms_builder/models/application.py` 保存 `draft_definition_json` 单一草稿、发布版本指针及整应用快照；`action_save_draft()` 接受完整 JSON object。发布服务 `_validate_definition()` 调用 `pda.wms.builder.definition.validator`，要求 `valid is True`、非空 `protocol_version`、`references` 数组及每条引用的非空 `kind`/`key`。
- `addons/pda_wms_builder/models/definition_contract.py` 当前提供 `validate_for_publish()` 和 `validate_for_import()` 的 fail-closed 抽象入口。CC-02 必须实现真实服务端校验并接通现有入口，不能用测试 stub 作为正式发布校验器。
- `addons/pda_wms_builder/models/reference_index.py` 接收发布验证返回的引用并通过 `_replace_for_source(...)` 维护派生索引。CC-02 负责从 JSON 解析并提供应用级引用；索引持久化及其事务仍由 CC-01 管理。
- 因此 Application Definition 是一份包含 menus 和 pages 的完整配置；Page Definition 是该 JSON 的 `pages[]` 子对象。CC-02 不增设 Menu/Page 持久化表，也不把页面作为第二份可独立发布配置。

### 3.2 TV-01 可复用实现

- `tv/pda_wms_builder_tv01/static/src/js/runtime.js` 提供变量空间、动态 Registry 查询、顺序动作执行、`busy` 状态、`pendingScans` 扫码队列及 `finally` 清理/续取机制。其普通事件忙碌时可能直接返回，且 Parser 当前位于扫码事件忙碌保护之前；CC-02 采用 FIFO consumer 思路并补齐统一排队、Parser 串行化、背压和异常恢复。
- `tv/pda_wms_builder_tv01/static/src/js/components.js` 以 Odoo Registry category `pda_runtime_components` 注册 OWL 组件，`ScanInput` 将 Enter 输入交给 Runtime。`barcode_runtime_base.js` 提供输入焦点、timer 管理及卸载清理的复用参考。
- `tv/pda_wms_builder_tv01/static/src/js/actions.js`、TV 服务端和 `tests/test_action_executor.py` 可用于识别已有参数/返回映射和受控调用测试；正式 CC-02 仅定义事件与动作委托边界，不复制/交付 CC-04 的完整 ORM Action Executor。
- TV-01 报告记录的浏览器冒烟覆盖 JSON 渲染、动态组件、配置事件调用 ORM、结果绑定刷新。队列的压力、并发 Parser、变量隔离和导航取消并非 TV 已完成的验收项，必须在本 CC 新增自动化覆盖。

## 4. 范围与实施任务

1. **定义完整 JSON 协议。** 按契约定义 Application Definition 根、`menus[]`、`pages[]` 及 Page Definition 子对象；定义协议版本、菜单/Page/node key、受限流式区域、组件节点、绑定、事件、有序步骤、导航、变量初值和显式依赖引用。维护有效/无效 JSON 样例与版本兼容规则。
2. **实现唯一共享 Validator / Reference Extractor。** 在既有 abstract model 上实现发布、导入、整应用草稿及单页编辑诊断入口。区分页面局部结构检查、全 Application 结构/菜单检查和跨页面目标/引用检查；发布/导入 fail closed。服务无持久化副作用，产出的引用应与 JSON 实际引用一致，并兼容 CC-01 既有响应契约及索引写入。
3. **实现可信 Component Descriptor 与最小 Resolver。** 定义单一可信 Descriptor 契约（至少稳定 `key`、`version`、组件实现标识和最小节点约束）；服务端 Validator 与前端 Component Resolver 使用同一契约及兼容判定。Descriptor 必须来自已安装、受信 addon 的代码/数据注册，不得由 Page JSON 自注册。为避免两份独立组件目录，实现时选定可由服务端校验及前端解析共同消费的规范注册来源/载荷，并用一致性测试证明二者解析出的 `key + version` 集合一致。至少提供可渲染 PageHeader、ScanInput、StatusMessage 的真实 Resolver；未知、重复或不兼容描述 fail closed。CC-03 在此基础上增加属性/事件/输入输出/容器等元数据，不另建目录、注册协议或 Resolver。
4. **实现正式配置加载与共享 Runtime。** Runtime 的正式入口仅从 CC-01 授权服务获取当前已发布快照，运行请求仍按当前权限检查；使用通用 renderer 解析同一 Application/Page Definition、六类变量根、受限绑定、响应刷新、通知、导航及焦点协作。不得由客户端参数覆盖已发布配置或权限。
5. **接通有界事件队列及页面生命周期隔离。** 将 load/input/click/scan/Enter/focus 等有状态事件交给单一 FIFO consumer；Parser、校验、条件及事件内异步步骤均按序完成。实现连续扫码队列、上限及明确 overflow 反馈、事件 payload/correlation 隔离、页面切换时旧页待执行事件取消、异常后的 busy/loading 清理与后续事件恢复。为每个页面/事件执行建立生命周期或 generation 标记；页面切换或 Runtime 卸载后，异步 Action/Parser/Validator 的迟到结果不得写入当前变量、刷新/提示新页面、恢复旧焦点、继续执行旧页面后续 Action/路由或触发旧页面导航。对已发出的服务端请求，客户端失效保护不声称撤销已提交的服务端事务。禁止不透明丢弃及自动重试写入 Action。
6. **分离正式入口与预览能力接口。** Renderer 与纯绑定/渲染核心可以接受内部已验证定义以便自动化集成测试；生产配置 Provider 只接受授权的发布快照。CC-02 不交付 Designer 预览 UI、Mock Action、可执行用户 JS、真实业务测试权限或客户端预览绕过参数；后续 CC-05/06 在同一 JSON 和 Renderer 上交付对应预览能力。
7. **文档、迁移及回归。** 提供协议说明、样例、组件注册/解析说明、测试证据和兼容性说明。迁移或新增数据仅在确实必要且经授权时实施；不得为了 JSON 协议重复持久化菜单/页面/引用索引。

## 5. 交付物

- `pda_wms_builder` 中唯一 Application/Page Definition JSON schema、样例、服务端 Validator/Reference Extractor 和其诊断格式。
- 通用 OWL Runtime、最小 Component Registry 注册 helper/Resolver、最小内置通用组件及受限 binding/event 接口。
- 与 CC-01 Application 发布和引用索引的集成，以及正式已发布配置加载路径。
- 后端自动化测试、JSON contract 测试、OWL/Hoot 组件集成测试和 CC-01 发布事务回归结果。
- 独立交付文档：
  - `BeeSmart_PDA_Builder_CC-02_ATR_v1.0.md`
  - `BeeSmart_PDA_Builder_CC-02_IHR_v1.0.md`

CC 关闭前，ATR 记录实际文件、测试命令/结果、升级及验证环境、失败重跑和未完成项；IHR 记录相对实施前基线的文件影响、数据库/配置影响、权限/安全影响、回滚方式及遗留风险。两份记录必须独立存在并互相链接。

## 6. 完成与验收准则

- Application Definition 根只存一份完整配置；页面 JSON 是其 `pages[]` 子定义。保存、发布和 Runtime 不形成第二套 Menu/Page 配置存储。
- Page-only Validator 能明确给出页内结构诊断，但不将跨页检查结果伪称为已执行；Application Validator 会完整校验菜单/Page key、全部页面、菜单目标、跨页导航与引用汇总。缺目标、重复 key、声明与实际引用不一致、未知组件或不兼容协议均按规则拒绝发布/导入。
- 共享服务端 Validator 已接入 CC-01 发布和导入入口；失败时发布指针、快照、引用索引和审计事务保持原子性；不保留 Validator Stub 的正式执行通道。
- 正式 Runtime 从授权的发布快照运行；内部内存定义注入仅供自动化测试且无业务 Action 权限。不存在任意模型/方法调用、WMS 专用分支、任意代码执行或 `stock_barcode` 依赖。
- 最小 Resolver 是正式 OWL 运行代码而非测试 stub；注册/解析/版本/重复 key/未知组件拒绝测试通过。测试扩展组件使用已定义入口，不改 Resolver 核心逻辑。
- 服务端 Validator 与前端 Resolver 对可信 Descriptor 的 key、version 和可解析范围保持一致；未知/重复/冲突 Descriptor 在服务端发布校验和前端运行加载时均拒绝。后续 CC-03 能仅扩充现有 Descriptor 元数据而不重建组件目录。
- 同一事件队列不并行改变变量/页面；连续扫码顺序稳定，超过容量有可见反馈，无静默丢码；异步 Parser 与动作串行；异常后解除 busy 并能处理后续有效事件；新事件的 `event`/`result` 隔离；页面切换不会让旧页面输入落到新页面上下文。
- 页面切换及 Runtime 卸载后模拟迟到的 Parser、Validator、异步 Action 返回；确认旧 generation 的回包不能写入当前状态、触发通知/焦点/导航或执行后续旧页步骤，并确认新页面事件仍可正常运行。
- OWL 响应绑定更新和焦点回归通过；共享的渲染核心不依赖正式/预览入口差异，配置 Provider 与 Action capability 隔离。
- Odoo 后端、JSON、OWL/Hoot 和 CC-01 发布委托/事务回归自动化测试通过。中间 CC 以自动化及组件集成测试为完成标准，不要求此 CC 完成完整业务 HVR 或真实仓库作业 E2E。
- 完成 ATR/IHR，列出实际 PASS、FAIL、INCOMPLETE、BLOCKED 项。未验证项不得标记 PASS。

## 7. 测试设计

| 测试组 | 计划验证 |
|---|---|
| 协议和校验 | Application/Page 合法样例；坏类型、缺字段、未知版本、重复 Page/node/menu key；页内错误路径；跨页导航与菜单目标；引用重算、一致性及 fail-closed。 |
| CC-01 集成 | 真实共享 Validator 被 `validate_for_publish`/`validate_for_import` 调用；有效发布写入派生索引；Validator、索引替换及版本快照失败时事务无部分状态；既有生命周期测试保持通过。 |
| Resolver | 内置组件实际渲染；受信 addon 注册组件可解析；重复注册、缺失组件、版本不兼容拒绝；运行代码与测试专用扩展的边界。 |
| Descriptor 一致性 | 服务端 Validator 和前端 Resolver 从规范可信描述源读取同一 `key/version`；确保发布校验可解析的组件与 OWL 实际可解析组件集合相符；测试恶意 JSON 自注册及冲突描述拒绝。 |
| Runtime 变量/绑定 | 六类变量读取写入约束；输入更新触发 OWL 刷新；事件数据不可变；新事件清理旧结果；非法路径拒绝；不同 JSON 页面复用同一 Runtime。 |
| 事件队列 | 连续扫码次序；多个异步 Parser 不并行；扫码与点击/input 混排；队列满时反馈；执行失败后继续；导航取消旧页积压项；卸载 timer 清理；无自动写入重试。 |
| 页面生命周期 | 延迟/挂起 Parser、Validator、Action 后切页或卸载 Runtime；检查迟到回包不更新当前 state/result、不提示、不聚焦、不导航、不执行旧页后续动作；新页面正常响应。 |
| 配置和权限入口 | 正式入口读取已发布快照；未发布/未授权/停用配置拒绝；客户端不能传任意 JSON 绕过 loader；内部测试注入路径无 ORM/业务动作能力。 |
| 前端组件集成 | OWL/Hoot 覆盖动态解析、变量绑定、事件路由、通知、navigation、focus 及 TV-01 首次响应刷新缺陷回归。 |

测试不得通过直接 SQL 或数据库驱动访问数据。任何环境测试须使用授权的 `127.0.0.1:5555 / pda_tv01 / 8071` 环境和 Odoo ORM；不需要环境真实业务事务来替代本 CC 的自动化验收。

## 8. 依赖与风险

- **CC-01 委托契约：** CC-01 已冻结 `_validate_definition()` 对响应字段的要求，且 Validator 入口当前 fail closed。实现时应优先补真实实现并保持发布事务原子性；不能为了通过升级而临时允许无校验发布。
- **唯一 JSON 语义：** 若协议根、页面引用和菜单目标出现歧义，须在 CC-02 实施前通过契约评审解决；实现过程中不得另加第二种 JSON 方言。
- **TV 队列差异：** TV 源码有 `pendingScans`/`busy` 队列先例，但没有验证统一非扫码事件串行、解析器并发和队列导航隔离。因此这些属于 CC-02 新增实现与测试，不可写成既有测试已通过。
- **组件目录分期：** CC-02 只交付可用 Resolver 和最小注册/解析机制；CC-03 扩展元数据、组件/插件种类及可视化消费契约，不重复造 Resolver。
- **预览权限：** 同一 renderer 不等于同一配置来源或 Action 权限。任何从草稿读取或注入定义的测试路径必须与正式 loader/capability 隔离，并且不得被前端参数触发。
- **工作包偏差：** 如发现本工作包与冻结 SRS/TDD 或 Implementation Plan 存在实质冲突，应先提交偏差项评审；不得静默扩范围或修改冻结基线。

## 9. 工作包状态

本工作包经评审通过并按补充授权修订，状态为 **Approved / Baseline**；CC-02 按批准范围完成、测试 PASS，并已依据用户关闭评审结论正式关闭。独立 ATR/IHR 记录关闭证据。CC-03 Work Package 另行提交评审；该工作包不授权其实施，也不扩展数据库、端口或后续 CC 范围。
