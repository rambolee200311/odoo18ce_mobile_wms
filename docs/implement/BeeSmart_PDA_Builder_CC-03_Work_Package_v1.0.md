# BeeSmart PDA Builder CC-03 Work Package v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **Approved / Baseline — v1.0 已冻结；含 CC-03-SUP-01 补充交付** |
| 基线 | Approved Implementation Plan v1.0、冻结 SRS v1.1、冻结 TDD v1.1、冻结 Design Traceability v1.1 |
| 前置 CC | CC-01 CLOSED — PASS；CC-02 CLOSED — PASS |
| 前置工作包 | [CC-02 Work Package v1.0](BeeSmart_PDA_Builder_CC-02_Work_Package_v1.0.md)、[CC-02 ATR v1.0](BeeSmart_PDA_Builder_CC-02_ATR_v1.0.md)、[CC-02 IHR v1.0](BeeSmart_PDA_Builder_CC-02_IHR_v1.0.md) |
| 目标 addon | `pda_wms_builder` 与正式扩展 `pda_wms_builder_wms` |
| 计划需求 | GEN-004；COMP-001..008；PLUG-001..006 |
| 关联验收 | AT-03 扩展发现及复用；部分 AT-02 Runtime 组件集成。Designer 完整交互验收在 CC-05，不前移到本 CC。 |
| 当前阶段结论 | 已纳入评审补充验收要求并冻结；CC-03 实施已获授权。 |

## 1. 工作目标

在正式组件库和插件能力上扩充 CC-02 已实现的可信 Component Descriptor、OWL Registry、Component Resolver、Runtime Service 及共享 Runtime。让 Odoo addon 提供的组件和插件使用同一可信元数据契约，经服务端发现、校验并提供给 Runtime/后续 Designer；补齐通用 PDA 组件、可插拔插件和 WMS 可选复合组件。

**本 CC 不重建 CC-02 的 Registry、Descriptor 来源、Resolver、Runtime 组件查找逻辑或 JSON 协议。** 已有服务端组件描述符是唯一可信描述源；扩展元数据应向该契约兼容演进，保证同一个 key/version/registry implementation 在发布校验、Runtime Service 和 OWL Resolver 的解析结果一致。插件 executable code 由已安装、受信 addon 注册；数据库中的页面 JSON 只引用已注册 key 和配置值，不得注册任意代码。

## 2. 前置与执行边界

- SRS v1.1、TDD v1.1、Technical Decision Log v1.1、Design Traceability v1.1、Implementation Plan v1.0 为冻结基线；本工作包不得重开或扩展这些产品决策。
- CC-02 已提供并已通过验证的实现位置：
  - `addons/pda_wms_builder/models/component_descriptor.py`：受信组件 Descriptor ORM 模型、`key + version` 唯一约束及 `export_contract()`。
  - `addons/pda_wms_builder/data/component_descriptors.xml`：正式 addon 声明的六个内置组件 Descriptor。
  - `addons/pda_wms_builder/static/src/js/component_registry.js`：`pda_runtime_components` OWL Registry 注册 helper 和 `resolveRuntimeComponent()`。
  - `addons/pda_wms_builder/static/src/js/runtime_components.js`：六个基础 OWL 组件实现与命名空间注册。
  - `addons/pda_wms_builder/models/runtime_service.py`、`models/definition_validator.py`：当前活跃 Descriptor 的受控输出、服务端发布期引用/版本校验。
  - `addons/pda_wms_builder/static/src/js/runtime.js`：组件 Resolver、插件事件和通用绑定/事件运行基础。
- 新增代码应以扩展已有 Descriptor/Registry/Resolver/Runtime 扩展点为主。若实现中证明某项通用接口缺失，须先在本 CC 范围内说明原因和最小修改，再确保它不增加业务专用分支；不得静默另建目录或 Resolver。
- Component/Plugin 元数据、Runtime 结果和 Designer 编辑值均服从同一 Page Definition JSON。不得建立第二套配置语言、WMS 作业引擎或全局组件名硬编码分支。
- 优先在正式 `pda_wms_builder_wms` addon 中交付并验证组件及插件扩展，不为满足隔离演示额外创建临时实验 addon。核心 addon 保持对 WMS/`stock` 的依赖无感；WMS addon 仅声明经实际实现需要的依赖。
- 仅在授权的非生产环境 `127.0.0.1:5555 / pda_tv01 / 8071` 验证；遵守 `AGENTS.md` 的 ORM-only 数据规则，不新建数据库或端口，不重新初始化主数据，不安装与该 CC 无关的模块。升级 addon、重启服务及新增 addon 的安装须在 CC-03 实施授权后执行。
- 不修改真实 WMS 业务模块或真实库存事实；基础/复合组件负责呈现、交互和局部通用校验，业务权限、Plan/Fact 和库存事务仍由后续受控 ORM Action 与业务 Method 负责。

## 3. 复用契约与技术范围

### 3.1 Component Descriptor 与 Registry

- 原地扩展 `pda.wms.builder.component.descriptor` 及其可信 addon 声明/导出契约。不得另建平行 Component Registry 或重新建立 key/version 到 OWL class 的查找路径。
- 元数据应能描述：稳定 key、kind、版本和兼容 API；分组与可翻译 label/description；defaultProps；属性类型、约束、选项和绑定能力；事件名及参数；输入/输出契约；区域/容器及子组件约束；权限提示、文档信息；可选自定义属性编辑器标识。
- 常规属性元数据为未来 Designer 自动生成组件面板、属性表单、绑定选择和事件参数表单提供结构化输入。特殊组件可提供自定义属性编辑器扩展；扩展仍修改同一 Page Definition 节点，不能要求改 Designer 核心。
- Descriptor 的服务端输出必须是 OWL Resolver、Validator 和后续 Designer 消费的规范契约。禁止服务端与前端各自维护可手改的重复组件目录。任何 key/version/registry key 冲突、无效 metadata、缺少实现或不兼容 descriptor 均须明确拒绝。

### 3.2 Plugin Registry

在 TV 阶段验证过的插件注册思路上，为以下插件建立同一受信发现/描述/配置契约：

- Validator、Condition（含 `all`/`any`/`not` 组合）、Local Action、ORM Action 描述、Barcode Parser、Merge Strategy、Compare Strategy。
- 元数据覆盖 stable key、版本/兼容性、翻译描述、参数 Schema/default、输入输出、适用事件/配置位置和文档信息。
- 运行时扩展按插件类型进入既有 OWL/Odoo registry 机制；新增插件由独立 addon 声明和注册，不修改 Runtime 核心。
- 本 CC 可交付 Runtime 侧 Validator/Condition/Local Action/Parser/Merge/Compare 的注册与受控调用扩展及元数据。ORM Action 在此仅提供引用/参数/返回契约 metadata 与配置校验；数据库 Action 管理、授权解析和 ORM Executor 属 CC-04。
- 新插件必须有至少一个实际消费其配置的集成用例，不能仅以注册成功作为完成证据。未登记或被停用/不兼容的 key 在配置校验或 Runtime 解析时 fail closed。

### 3.3 基础与 WMS 复合组件

完善并通过同一 Registry/Descriptor/Resolver 提供以下基础组件：

`PageHeader`、`ScanInput`、`TextInput`、`NumberInput`、`SelectionInput`、`RecordCardList`、`StatusMessage`、`ActionButton`、`ActionBar`、`Container/Section`。

WMS 专用但业务事务无关的可选复合组件至少覆盖：

`ProductTrackingInput`、`OperationSummary`、`RecordEditor`、`PlanFactBoard`、`SourceTargetContext`、`PalletContent`。

复合组件须声明输入/输出、绑定、事件、校验和焦点交互契约，能组合基础组件并响应配置数据；不内置托盘为必需对象的假设、不直接 CRUD 真实 WMS 表，也不代替 ORM Method 的服务端校验。`pda_wms_builder_wms` 正式 addon 与核心 addon 的边界遵循 Implementation Plan 的三 addon 划分。至少两份结构不同的 Page Definition JSON 应通过不同 props、bindings 和事件配置复用同一个 WMS 复合组件，验证单一实现的实例级复用。

## 4. 明确不在 CC-03 范围内

- 不新增 Component Resolver、第二个 Component Registry、第二个 metadata 事实源或替代 `pda_runtime_components` 的查找方式。
- 不实现完整 Application/Menu/Page Designer、属性面板 UI、结构树、JSON 编辑器、预览工作台；只提供未来 Designer 可消费的元数据和可测试契约。
- 不实现 CC-04 ORM Action Definition 后台管理及实际服务端 ORM Action Executor，不直接通过页面配置调用任意 `model.method`/RPC。
- 不实现 CC-06 自定义 JS 执行与沙箱、不实现 CC-07 App 选择器/多语言完整交互反馈服务。
- 不实现入库、出库、上架、盘点、托盘绑定等业务事务方法，不写入真实库存，不创建统一 Plan/Fact 数据模型。
- 不引入 Vue/React/AMIS Runtime、复杂插件管理框架、BPM、离线同步或业务模式字段。

## 5. 交付物

1. 扩展后的统一 Component Descriptor/Plugin metadata 契约及 Schema/示例。
2. 扩展已有模型/服务/注册机制的正式 core addon 实现；未另建 Resolver 或 Component Registry。
3. 正式 `pda_wms_builder_wms` addon 的基础/复合组件与插件实现（与核心保持依赖边界）。
4. 通过正式 WMS addon 证明组件和插件可注册、发现、校验及动态调用；覆盖缺失扩展与版本不兼容拒绝路径，不新增独立实验 addon。
5. 至少两份不同 JSON 页面配置复用同一 WMS 复合组件，验证不同配置下实例行为。
6. 属性/默认值/绑定/事件/输入输出/区域限制 metadata 测试及 Schema 版本兼容测试；自动化证明 Component/Plugin metadata 可直接提供给后续 Designer 消费。
7. Component/Plugin Registry、Resolver、服务端 Validator/Runtime Service 和 OWL Runtime 的组件集成自动化测试。
8. `BeeSmart_PDA_Builder_CC-03_ATR_v1.0.md`、`BeeSmart_PDA_Builder_CC-03_IHR_v1.0.md`；二者为 CC 关闭必需交付物。

## 6. 验收标准

- 在 CC-02 组件 Descriptor/Registry/Resolver/Runtime 上完成扩展；测试确认没有第二个 Component Registry 或 Resolver，已发布页面仍由现有 Runtime 调用现有 `resolveRuntimeComponent()` 机制加载。
- 同一受信 Descriptor metadata 经服务端 Service 输出、Validator 校验，并由前端 Resolver 的同一 `key + version + registry implementation` 接受；故意制造缺项、冲突、无效属性或 API 不兼容时明确拒绝。
- 正式 `pda_wms_builder_wms` addon 的组件和插件能自动被发现，其默认值、参数描述、绑定/事件契约可导出并可供未来 Designer 消费；缺失扩展和不兼容版本被拒绝。完成发现和引用配置不需修改 Runtime 或 Designer 核心。
- 两份不同 JSON 页面配置实际复用同一个 WMS 复合组件，并由自动化测试核对配置差异和组件输出。
- 自动化测试将 Component/Plugin metadata 投影为后续 Designer 可消费的属性、绑定、事件和参数定义，覆盖默认值、类型、选项及自定义编辑器标识；不实现 Designer UI。
- 基础组件全部按 metadata 约束挂载、渲染、输入和响应式刷新；`Container/Section` 的子组件限制由 metadata/Validator 校验，而非组件名业务分支。
- 插件实现按契约读取参数并返回约定结构；至少验证组合 Condition、基础 Validator、Parser 路由、Local Action 与 Merge/Compare 的代表行为。未知 key、错误参数、异常结果及不兼容版本有明确失败行为。
- WMS 复合组件在纯 JSON/OWL 测试数据下覆盖 `serial`、`lot`、`none` 展示联动及产品追踪输入清理/焦点合同；不执行真实业务保存。业务 Rule 和持久事实仍不由前端取代。
- 以自动化及组件集成测试作为中间 CC 完成标准；对实施改动执行针对性后端 Odoo tests 和 Hoot/OWL tests，覆盖允许/拒绝路径及现有 CC-02/CC-01 关键回归；不要求人工 HVR 或真实仓储 E2E。
- 在授权测试环境完成相关 addon 安装/升级验证，所有环境读写通过 Odoo ORM；记录运行环境、命令、真实测试计数、日志位置、失败重跑及数据影响。

## 7. 测试设计

| 测试组 | 验证范围 |
|---|---|
| Descriptor 契约 | 已有六组件升级兼容；metadata schema/default/约束、key/version 唯一性、跨服务导出一致性、未知版本/错误实现拒绝。 |
| 正式 WMS addon 扩展 | 新组件、新复合组件、Validator、Condition、Local Action、Parser、Merge/Compare 插件经 `pda_wms_builder_wms` 注册并由现有目录发现；缺失扩展/不兼容版本拒绝；确认不改 Resolver/Runtime 核心查找机制。 |
| 复合组件复用与 Designer 元数据契约 | 两份不同 JSON 配置复用同一个 WMS 复合组件；自动化验证 metadata 可投影为 Designer 属性/绑定/事件/参数描述，不实现 Designer UI。 |
| Validator/Condition | 必填、正负数/范围/格式等可复用校验；单条件和 `all`/`any`/`not` 组合；非法参数与未登记 key 阻断。 |
| 事件/插件集成 | Scan/Click/Input 事件进入现有串行队列；Parser/Validator/Local Action 依序调用；结果绑定、焦点、异常恢复和变量隔离不回退。 |
| 基础组件集成 | 注册发现、默认值、输入/输出、响应式绑定、容器子节点检查、窄屏布局基础及事件触发。 |
| WMS 复合组件 | `serial`/`lot`/`none` 联动、候选值/数量状态、产品变化暂存值清理、焦点路由和 Fact 卡片列表交互，使用 JSON fixture，不调用库存 Method。 |
| 回归 | CC-02 12 个 Hoot 用例、CC-02/CC-01 后端发布/校验关键集成测试按覆盖影响选择运行；不重复无关全局测试树。 |

所有 ORM 测试使用回滚测试事务；不得用直接 SQL、psql 或数据库驱动准备/清理测试数据。

## 8. 需求追溯

| 需求 | CC-03 承接和验收方式 |
|---|---|
| GEN-004 | 独立 addon 扩展被发现、校验、配置和消费，Runtime/Designer 核心不按场景修改。 |
| COMP-001 | 新 addon 的基础及复合 OWL 组件由同一 Registry/Resolver 动态解析；未知 key fail closed。 |
| COMP-002 | metadata 提供分组、翻译说明、默认值和可自动生成通用属性表单的 schema。 |
| COMP-003 | metadata 提供属性/类型/约束/绑定、事件参数、I/O、区域和容器契约并接受一致校验。 |
| COMP-004 | 自定义属性编辑器只提供 metadata 标识和扩展接口约束；Designer UI 实际编辑留 CC-05。 |
| COMP-005 | 首批基础 PDA 组件组合挂载、绑定和事件集成通过。 |
| COMP-006 | WMS 复合组件元数据和 JSON/OWL 行为通过，不接管 ORM 事务。 |
| COMP-007 | ProductTrackingInput 展示/输入模式覆盖 serial、lot、none 及临时值清理；服务端业务验收仍属于后续业务集成。 |
| COMP-008 | ScanInput 使用已有排队 Runtime 支持连续输入、焦点和异常恢复；设备级验收仍留最终集成/设备矩阵。 |
| PLUG-001 | 所有规定插件种类可稳定注册、引用；缺插件校验失败。 |
| PLUG-002 | 插件描述能驱动后续 Designer 发现、参数/default/限制信息选择；UI 面板由 CC-05 实现。 |
| PLUG-003 | 独立 addon 扩展无需 Runtime/Designer 核心业务修改，并以注册及调用测试证明。 |
| PLUG-004 | Condition 支持单项和组合条件并连接响应式属性/事件路由。 |
| PLUG-005 | 可复用 Validator 的合法放行和非法阻止用例通过，不能取代业务 ORM 校验。 |
| PLUG-006 | Parser 只做输入解析/标准化，Merge/Compare 只处理页面数据；真实批量写入原子性留给 ORM 业务 Method。 |

## 9. 依赖、风险与完成规则

- **元数据兼容演进：** 不得静默改变 CC-02 最小 Descriptor 字段语义或现有 JSON 的含义。需要协议变更时必须增版本、显式兼容/拒绝测试并按 TDD 兼容策略处理。
- **Designer 依赖：** CC-03 交付可消费的元数据契约和 registry-backed discovery 接口；CC-05 将复用该契约生成实际设计器 UI。不得因 CC-05 尚未开始而在 CC-03 建立一次性编辑协议。
- **正式 WMS addon：** 通过 `pda_wms_builder_wms` 隔离 WMS 组件和插件；依据实际源码确认最小依赖。不得让核心 `pda_wms_builder` 引入 `stock`、`stock_barcode`、旧 PDA 或特定业务 addon。
- **客户端安全：** 页面 JSON 不能注入组件实现、JS 模块路径或替代 registry key。展示 metadata 不授予 ORM Action 执行权限。
- 所有实现与测试文件、组件清单、插件清单和 SRS 需求 PASS/FAIL/INCOMPLETE 项应在 ATR/IHR 如实记录。中间 CC 未覆盖项不能被静态审查或 Designer 后续计划标作 PASS。

**冻结记录：** 评审通过后补入本工作包的验收要求已同步至范围、交付物、验收标准和测试设计：正式 WMS addon 扩展及拒绝路径、两个不同 JSON 页面复用同一复合组件、Component/Plugin metadata 的 Designer 可消费性自动化证明。随后按独立实施授权执行 CC-03。

## 10. CC-03-SUP-01 补充交付：ProductQuantityInput

本节记录授权增加的 WMS 复合组件验收，不重开 SRS v1.1 或 TDD v1.1 基线。需求映射到既有 GEN-004、COMP-006、COMP-007：新增独立通用交互组件；ProductTrackingInput 的追踪采集职责和冻结需求含义不变。

### 范围

- 在正式 `pda_wms_builder_wms` addon 中新增并独立注册 `ProductQuantityInput`，与 `ProductTrackingInput` 使用不同的 Descriptor key、OWL 类及模板。
- 提供产品条码输入/识别事件、产品名称呈现、始终可用的数量输入、可配置默认数量、`product`/`productCode`/`quantity` 变量绑定、`identify`/`confirm` 事件，以及声明式 Validator 和焦点属性。
- 对 `serial`、`lot`、`none` 三类产品采用相同交互合同：组件不显示或输出 LOT/SN 字段，数量字段始终显示；不同追踪规则的业务合法性由服务端 Method 校验。
- 复用 `ProductCaptureWidget` 等公共呈现逻辑及既有基础输入、Runtime binding/event queue 和 Validator Registry。组件只负责交互与结构化事件数据；不得直接执行库存事务或自行持久化。
- Designer metadata 描述 key/version、group/label、props schema、默认值、binding、events、输入输出和 focus 配置，能够直接投影供后续 Designer 使用；本补充不实现 Designer UI。

### 补充验收与证据

1. 同一个 OWL 组件分别用于 `serial`、`lot`、`none` 产品，数量字段均可输入和确认，且不采集 LOT/SN。
2. 初始焦点、扫描识别事件、产品切换时旧条码/数量临时值清理，以及产品识别后数量焦点转移均通过 OWL/Hoot 测试。
3. 产品确认输出产品对象、条码及数值数量；已配置 Validator 可校验数量，不合法数据不得通过 Runtime 事件处理；后端业务 ORM 仍是最终校验权威。
4. 有效 Descriptor metadata 可供 Validator 和 Designer 投影机制读取；缺失/不兼容版本仍由既有 Resolver 拒绝。
5. 更新 ATR/IHR，注明实际文件、addon 版本、自动化测试结果、缺陷及复测结果。SRS/TDD 不因本交付增加新需求编号，也不修改核心 Runtime 架构。
