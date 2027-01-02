# BeeSmart PDA Builder CC-05 Work Package v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **CLOSED — PASS**（Approved / Baseline 工作包及交付证据保留） |
| 基线 | Approved Implementation Plan v1.0；冻结 SRS v1.1、TDD v1.1、Technical Decision Log v1.1、Design Traceability v1.1；《BeeSmart Mobile WMS Builder UI/UX Design v1.0》产品设计评审通过 |
| 前置 CC | CC-01 CLOSED — PASS；CC-02 CLOSED — PASS；CC-03（含 CC-03-SUP-01）CLOSED — PASS；CC-04 CLOSED — PASS |
| 目标 addon | 现有正式 addon `pda_wms_builder`；不新增 addon |
| 产品权限 | 遵循 TD-039：单一可信 `PDA Builder Administrator`；不建设 Builder 子功能角色、组件权限或 Action 级权限矩阵 |
| 需求追溯 | Implementation Plan 分配给 CC-05 的 `MENU-001..005`、`PAGE-002..008`、`PAGE-011..013`；`PAGE-001/009/010` 与 CC-02 共同验收。Application 与 ORM Action 的管理/执行服务仍由 CC-01/04 提供；CC-05 交付其 Builder UI 集成，不复制服务端实现。 |
| 授权 | 已授权在现有 `127.0.0.1:5555 / pda_tv01 / 127.0.0.1:8071` 开发、升级目标 addon、测试及浏览器验收；不授权新建数据库/端口或安装无关模块。 |

## 评审补充及冻结记录

CC-05 补充评审已通过并纳入本工作包基线：

1. CC-05 必须交付可实际使用的独立纯 UI Preview，复用现有 OWL Renderer，不执行真实业务 Action、Validate 或写入；Mock、授权真实业务测试及调试归 CC-06。
2. CC-05 必须由 Codex 在授权浏览器环境完成 Builder 自身 HVR，覆盖 Workspace、Application 创建、菜单/Page 创建、组件拖拽、属性/事件/Action 配置、保存/重新打开、Preview、校验、发布和复制。

以上两项已在下文范围、验收、测试及 HVR 步骤中细化；本记录不扩大冻结 SRS/TDD 或 CC-06 边界。工作包在开始实施前修订冻结，之后按此范围实施。

## 关闭评审记录

CC-05 关闭评审已通过，状态 **CLOSED — PASS**。保留本工作包、ATR、IHR、HVR、截图及测试日志证据。Workspace、Application Designer、Page Designer 的现有信息架构、布局及视觉形态冻结；后续 CC 不扩大或重开 CC-05 范围。需要扩展时只通过已批准的 extension point 增加对应功能，并维持当前三层工作台及唯一 Page Definition JSON。

## 1. 工作目标

实现可实际操作的 BeeSmart Builder Workspace、Application Designer 和 Page Designer，让可信管理员以统一、顺畅的编辑体验创建和交付 PDA Application。页面视觉编辑、高级 JSON 编辑、保存、导入、校验和 Runtime 均使用同一 Application 草稿中的 Page Definition JSON，并调用 CC-01/02 已有的配置服务与 Validator。

CC-05 的产品目标是把 CC-01 至 CC-04 已完成的 Application 生命周期、协议校验、组件/插件元数据及 ORM Action 能力组织成可用的 Builder 工作台。它不重建这些能力，也不新增另一套配置语言、数据模型、执行框架或权限系统。

## 2. 基线与可复用代码

以下是当前正式源码中可供 CC-05 集成的能力。正式实施前仍须核对分支与实际源码，不将 TV 实验代码直接当作正式产品依赖。

| 源码 | 当前能力 | CC-05 使用方式 |
|---|---|---|
| `addons/pda_wms_builder/models/application.py` | `pda.wms.builder.application`；`action_save_draft`、`action_publish`、`action_rollback`、`action_copy_application`、`action_export_definition` 等应用生命周期入口。 | Workspace/Application Designer 调用现有服务与动作；不复制草稿、发布、回滚、复制或导出逻辑。 |
| `addons/pda_wms_builder/models/application_version.py`、`reference_index.py` | 不可变发布快照、版本操作及从 Application JSON 派生的引用索引。 | Designer 展示现有状态和引用校验结果；不另建版本/索引持久化结构，不改变运行中的发布快照。 |
| `addons/pda_wms_builder/models/definition_contract.py`、`definition_validator.py`、`data/application_definition.schema.json` | Application/Page Definition 契约、前后端一致的校验入口、页面/菜单/扩展/Action 引用提取与校验。 | 可视化编辑、JSON 编辑、导入和保存/发布统一使用这些契约与 Validator；前端提示不得替代服务端校验。 |
| `addons/pda_wms_builder/models/component_descriptor.py`、`plugin_descriptor.py`、`static/src/js/component_registry.js`、`plugin_registry.js` | CC-02/03 的 Descriptor、组件/插件发现和运行时解析基础。 | 组件目录、属性表单、事件与容器编辑器直接读取这些元数据；不在 Designer 为每个标准扩展写专用分支。 |
| `addons/pda_wms_builder/models/action_definition.py`、`action_executor.py`、`views/pda_wms_builder_views.xml` | CC-04 的 ORM Action Definition、受控执行器、后台管理界面及 metadata 服务。 | 事件配置器消费 Action metadata，配置已登记 Action 的输入与返回绑定；资源管理入口复用现有管理能力。不得由 Designer 提供任意 `model.method` 调用。 |
| `addons/pda_wms_builder/models/script_asset.py`、`views/pda_wms_builder_views.xml` | Script Asset 模型及当前后台资源表单/列表基础。 | Page Designer 可以选择已登记 JS Library；需要新建或编辑时打开既有资源管理流程，并在返回后恢复设计上下文。CC-06 扩展正式 Library 管理、审核/测试及 Inline JS 编辑能力。 |
| `addons/pda_wms_builder/static/src/js/runtime.js`、`runtime_components.js`、`runtime_orm_action.js`、`event_queue.js` | 共享 OWL Runtime、组件渲染、串行事件队列和 CC-04 通用 ORM Action handler。 | Canvas/预览启动器复用共享渲染入口；CC-05 不复制 Runtime 或在预览中执行 Action。 |

**现状差距：** 正式 addon 中尚无可视化 Workspace、Application Designer、Page Designer 前端工作台。已有的 Odoo 管理视图是底层配置管理能力，不等同本 CC 要交付的 Builder 产品交互。已批准 UI/UX HTML 原型只描述布局和交互意图，不是上述功能已经实现的证据。

## 3. 实施范围

### 3.1 Builder Workspace

- 提供 Builder 默认工作台和 Application 卡片；默认按最近修改时间从新到旧排序，可切换排序和搜索。
- 提供空白创建、从成熟 Application 模板创建、复制、打开和停用入口。创建/复制调用 CC-01 现有服务，成功后进入对应 Application Designer；不复制已发布版本之外的业务运行记录。
- 展示 Application 名称、适用货主/项目、Draft/Published 状态、当前配置版本和最近修改时间。
- 提供 Components、Plugins、ORM Actions、JS Libraries 公共资源入口，跳转或打开对应现有管理目录；资源 CRUD、审核、发布和安全策略继续由现有模型/后端能力负责。

### 3.2 Application Designer

- 固定三栏布局：左侧 Menu Tree；中央菜单/页面工作区；右侧 Application 设置及发布信息。保存状态、应用名和常用动作在编辑过程中可见。
- 可视化创建和编辑菜单分组、菜单顺序、图标、标题、多语言显示值、条件及其 Page/导航目标；支持添加、移动排序、复制、删除/移除引用等 SRS 范围内操作。
- 管理页面列表：新建、选择 Home/List/Operation/Form 初始模板、打开 Page Designer、重命名、复制、调整顺序、移除引用；删除有其他引用的 Page 前展示影响并服从现有服务端规则。
- 提供 Application 基本信息、适用范围摘要、Draft/Published 状态和版本历史入口；保存草稿、校验、发布、基础配置回滚、导入/导出及复制均调用 CC-01 服务。
- 预览按钮进入 CC-05 的实际纯 UI Preview，复用共享 OWL Renderer 并传入当前草稿定义；不执行 Action、Validate 或写入。Mock 与授权真实业务测试入口由 CC-06 实现。

### 3.3 Page Designer

- 三栏 Page Designer：左侧 `Components / Structure` 双页签；中间移动端画布；右侧 `Properties / Variables / Events` 同级页签。使用已批准 UI/UX Design 的导航、保存状态、手机画布和交互布局。
- 使用流式 PDA 页面布局，支持固定 Header、滚动 Content、固定 Action Bar，以及纵向、横向、卡片网格及元数据声明允许的嵌套容器；不支持自由坐标 x/y 画布。
- 组件目录从 CC-03 Registry/Descriptor 动态读取分类、描述、版本兼容信息、属性、默认值、事件、I/O 和子节点能力。支持搜索、选择/插入、拖动及可访问的非拖动添加方式。
- 组件树与画布双向同步选中；组件支持新增、插入、排序、复制、移动/调整容器、删除。复制实例生成独立组件实例标识。容器接受规则来自元数据。
- Properties 根据 Descriptor 的 Schema/default/constraints 生成标准编辑控件，处理静态值、变量绑定及元数据允许的表达式。必要的特殊组件可消费其注册的自定义属性编辑器，不为场景页面增加专用 JS/XML。
- Variables 页签显示 `app/page/context/state/event/result` 中由当前页面、组件输入输出和已配置 Action metadata 可知的变量候选、路径及类型；支持新增显式 Page Variable，但只把它用于确需跨事件保持、转换或复用的状态。
- Events 页签消费组件事件及 Validator/Condition/Action 元数据，提供轻量、有序的事件动作配置和条件、输入映射、输出/result 绑定、消息、焦点及导航设置。参数和返回字段优先从组件/事件/Action metadata 提供类型匹配候选，避免要求管理员先手工声明每个中间变量。运行时的顺序、权限、业务事务仍由 CC-02/04 处理。
- 支持撤销/重做、键盘操作、选中焦点恢复和布局变化后的状态保留；提供高级 JSON 编辑入口。可视编辑和 JSON 编辑都操作同一 Page Definition JSON。
- 页面模板只是可编辑的初始 JSON 内容，不成为四种专用 Runtime 页面类型。

### 3.4 公共资源的上下文操作

- Page Designer 的 ORM Action/JS Library 参数配置提供搜索、选择和打开管理入口；ORM Action 的新建/编辑调用 CC-04 后台管理能力；JS Library 的新建/编辑使用现有 Script Asset 管理能力，后续由 CC-06 补足专用管理/审查/测试体验。
- 从 Page Designer 打开资源管理/编辑器后，返回时必须保留当前 Application、Page JSON 草稿、组件树、选中组件、选中事件、Inspector 页签、未提交的属性/参数输入和相关滚动位置；目录变更后刷新资源元数据并保留可恢复的选择状态。
- 该流程只提供资源引用与上下文恢复。不增加一份 Designer 私有 Action/Script 记录，不允许绕过 CC-04 的登记/执行边界或 CC-06 的脚本审核/执行策略。

### 3.5 唯一 JSON、校验与纯 UI Preview 边界

- 视觉操作以当前 Application 草稿内的唯一 Page Definition JSON 为编辑对象；保存、导入、可视化校验、JSON 校验和发布使用 CC-02/CC-01 既有协议与权威 Validator。JSON 编辑提交失败时保留之前有效草稿并显示路径、问题和可恢复操作。
- 配置序列化/反序列化不引入临时私有 schema。导入/导出调用现有 Application Definition 服务；引用和兼容性错误显示具体 Application/Page/组件/事件路径。
- CC-05 必须交付可实际使用的独立 **纯 UI Preview**：从草稿或指定页面定义加载同一 OWL Renderer 和真实组件布局，允许检查页面显示/布局及不会触及业务数据的 UI 状态；预览显著显示 `UI Preview — business actions disabled`。Preview 进入与返回后保留原 Designer 页面、选中节点、Inspector 页签和编辑草稿。
- Preview 的执行上下文必须 fail closed：不提供真实 ORM Action/业务写入/Validate 执行凭证；用户触发配置为 Action 的事件时只显示禁用反馈或以无副作用方式忽略。自动化验证须断言 ORM Action Executor 未被调用、业务数据不变。组件可以使用只读样例/预览初始状态；该状态不得冒充真实服务端结果。
- CC-05 不实现 Mock Action 测试、授权真实业务测试、JS 执行/测试、运行调试及变量/事件/Action 参数追踪；它们属于 CC-06。CC-05 Preview 不依赖 CC-06 执行服务，但其入口和模式标记需留出集成接口。
- 批准的 HTML 原型只能作为布局/交互参考。原型中的模拟数据、`prompt`、Toast、成功/校验/发布提示、模拟资源选择/保存和“可运行”行为不能作为功能交付、测试证据或验收依据。

## 4. 明确边界与不在范围

- 不重建 CC-01 Application/版本/权限/审计/引用索引模型或其服务，不替代 CC-02 Runtime、Page Definition/Validator、事件队列和绑定机制，不重建 CC-03 Registry/Descriptor/组件，不重建 CC-04 ORM Action、可信 Method 或 Executor。
- 不新增 Builder 角色、细粒度组件/插件/Action 权限、业务权限引擎或安全执行框架。Builder UI 仅供 TD-039 的可信 Builder Administrator 使用；服务端既有权限仍是安全边界。
- 不建设另一套 Page Definition、Designer 专属 ViewModel 持久层、BPM 工作流画布、自由坐标编辑器、任意 ORM RPC 或业务专用 Page JS/XML。
- 不实现 CC-06 的 Inline JS 编辑器、JS Library 完整管理/版本/审核/测试、JS 执行安全机制、三种预览执行模式和脱敏调试追踪。CC-05 只提供后续能力可接入的稳定入口/扩展点。
- 不实施 CC-07 PDA App 选择、终端多语言/反馈服务；CC-05 管理端遵循现有 Odoo 翻译机制并使编辑文案可翻译，但不代替 CC-07 的 PDA Runtime 交付。
- 不进入真实仓储业务 Method 集成或完整人工 HVR；这些留在 Implementation Plan 的 CC-08/CC-09。
- 不修改冻结 SRS/TDD、Implementation Plan 的 addon 划分或 CC-06 及后续 CC 边界；若实施时发现基线冲突，先记录并提交评审。

## 5. 交付物

1. `pda_wms_builder` 内可操作的 Workspace、Application Designer、Page Designer OWL 界面及必要样式/客户端动作。
2. 三层界面调用 CC-01/02/03/04 现有服务和元数据的集成；资源编辑返回时设计上下文可恢复。
3. 同一 Page Definition JSON 的视觉编辑、高级 JSON 编辑、保存、导入/导出及结构/引用校验交互。
4. 编辑器对标准组件/插件/Action 元数据的动态发现、属性编辑和绑定参数配置；无需为新增标准扩展修改 Designer 核心。
5. 可实际使用的独立纯 UI Preview；与 CC-06 的 Mock/授权真实测试和调试入口衔接契约。
6. OWL/Hoot 自动化、Odoo 服务集成测试、浏览器 HVR 记录及实际截图。
7. `docs/implement/BeeSmart_PDA_Builder_CC-05_ATR_v1.0.md`、`docs/implement/BeeSmart_PDA_Builder_CC-05_IHR_v1.0.md`。二者是 CC-05 关闭必需交付物，按实际执行记录填写。

## 6. 验收标准

- Workspace 首次进入默认按最近修改降序；管理员可创建空白应用、以成熟应用为模板、复制、搜索和打开应用，并看到正确草稿/发布状态。
- Application Designer 为固定三栏；菜单分组、顺序、显示属性与页面引用编辑后写入同一 Application 草稿。删除或跨应用复制遵守已有引用、校验及访问规则。
- Page Designer 左栏 `Components / Structure` 双页签、右栏 `Properties / Variables / Events` 同级页签；选择节点在画布、树和属性检查器一致。
- 页面通过组件目录元数据动态发现组件/插件；可用添加、移动排序、复制、删除操作构造流式页面，容器限制、Header/Content/Action Bar 和响应式重排生效，无自由坐标配置。
- 标准属性面板由 Descriptor 元数据生成；输入/输出、Action 参数和结果结构提供类型匹配的直接绑定候选。只有确需跨事件保存/转换的值才要求显式 Page Variable。
- ORM Action 参数配置只引用 CC-04 已登记的 Action；不能指定任意 Model/Method。新增 Action 通过已有管理入口建立后可在 Page Designer 发现和绑定，不修改 Runtime/Registry 核心。
- 从事件配置进入 ORM Action 或 JS Library 新建/编辑/选择后返回，当前编辑上下文和未保存 JSON 草稿不丢失；资源变动被识别，过期/停用/不兼容引用经既有 Validator 明确拒绝。
- 在可视化与高级 JSON 入口对同一页面修改可互相看到；应用/页面保存、导入、验证和发布均调用同一结构与引用校验，非法配置不覆盖有效草稿。
- Undo/Redo 对配置变更有效；保存、复制、发布、回滚操作调用 CC-01 既有服务，不修改已发布快照及其他 Application。
- Builder 提供独立且实际可用的纯 UI Preview，复用现有 OWL Renderer 和当前 Page Definition；Preview 中尝试触发真实 Action/Validate 时服务端调用链不被进入，数据无变化。Mock/授权真实业务测试和调试仍归 CC-06。
- Workspace、Application Designer、Page Designer 的真实浏览器 HVR 按第 7.3 节执行并留截图；原型模拟提示不计验收。
- 无须增加场景专用 JS/XML 或新增标准组件的 Designer 特例；专有属性编辑器仅通过既有 Descriptor/扩展契约接入。

## 7. 测试与关闭标准

中间 CC 的完成标准为自动化测试和组件/服务集成测试通过。本 CC 另有经本次评审明确要求的 Builder 工具自身浏览器 HVR；真实仓库业务全流程 HVR 仍按 Implementation Plan 集中在 CC-09。

### 7.1 自动化/集成覆盖

- Workspace 默认排序、排序筛选、应用卡片、创建/复制/模板入口、应用状态和现有 Application service 调用。
- 三栏 Application Designer；菜单添加、条件/标题/图标/顺序编辑；页面创建、模板初始化、复制、移动、引用移除及服务端拒绝路径。
- Page Designer 双页签、组件树/画布/Inspector 同步；元数据组件发现；添加/插入/拖动排序/非拖动排序/复制生成新 ID/删除；嵌套与容器限制；固定区域与流式布局。
- Properties 根据 Component Descriptor 自动生成基本控件、默认值及约束；非法字段/值被共用 Validator 拒绝。不同组件 Descriptor 可驱动无需核心改动的属性面板。
- Variables 按 metadata 自动发现输入、事件输出、Action 参数和结果路径；类型匹配成功/不兼容拒绝；显式 Page Variable 作为可选高级能力。
- Events 的已登记 Action 搜索/选择、参数绑定、返回字段绑定和资源停用/契约变更提示；仅验证配置与 CC-04 metadata/Validator 集成，不执行真实业务 Action。
- ORM Action / JS Library 资源入口 create/edit/select/back 往返；用保存中的 Page JSON、节点、事件、右栏页签及滚动状态验证上下文恢复；验证资源目录变化刷新和原绑定状态恢复。
- Page JSON 视觉/高级编辑往返一致；Home/List/Operation/Form 模板均可二次编辑；撤销/重做、保存、JSON parse/schema/reference/import/export 错误保留草稿并展示路径。
- 纯 UI Preview 使用草稿/发布同一 JSON 及共享 OWL Renderer，布局及常见组件可正常显示；从 Preview 返回能恢复 Designer 上下文。
- 在 Preview 中触发配置为真实 ORM Action 的事件，确认显示禁用反馈且 Executor 不会被调用；通过 ORM 检查相关测试业务数据在前后无变化。不得以普通实时 Runtime 或原型提示替代。
- 与 CC-06 的 Mock/授权真实测试/调试入口边界清晰；CC-05 不实现这些能力。
- 当前用户为 Builder Administrator 时可打开 Designer；普通用户不能获得 Builder 配置入口；不测试或引入新的细粒度管理角色。Application 使用授权和业务 ACL 的负向能力引用 CC-01/04 已有测试，不在前端重复实现权限判断。

### 7.2 CC-05 关闭条件

- 每条已批准工作包要求有对应的 Hoot/服务集成自动化证据；失败、重跑、未覆盖项如实记入 ATR。
- `AT-01`、`AT-02`、`AT-03`、`AT-04` 的 CC-05 Designer/UI 子集具备自动化或集成证据；AT 的完整浏览器业务旅程依 CC-09 HVR，不在本 CC 宣称完整 AT PASS。
- 符合上述验收标准；无未解释的失败；未测试能力明确标记 `INCOMPLETE`/`BLOCKED`，不以源码检查或 HTML 截图替代运行证据。
- ATR 和 IHR 内容完整并互相链接，环境、模块版本、实际命令、覆盖/结果、差异、遗留项和结论与真实实施一致。
- 本 CC 通过只代表技术/组件交付，不代表业务用户 UAT 签署。

### 7.3 浏览器 HVR — Builder 自身

本 CC 必须由 Codex 使用内置浏览器在经核验的 `8071 / pda_tv01` 环境自主执行以下真实 UI 流程；此项不是完整仓储业务 HVR，不替代 CC-09 HVR 或业务用户 UAT。

1. 打开 Builder Workspace，确认最近修改默认排序和公共资源入口。
2. 在 UI 创建测试 Application；编辑名称/适用信息并保存。
3. 创建菜单分组、菜单入口和 Page；选择可编辑模板。
4. 打开 Page Designer，从组件目录拖入至少一个组件，并用组件库/结构树检查落位。
5. 修改组件属性；配置一个已有 ORM Action 的事件、输入参数和返回值绑定。使用没有业务副作用的已登记只读 Action 或通过配置校验来验证，不执行真实写入 Action。
6. 保存草稿，离开 Page Designer 后重新打开，确认组件、属性、事件和绑定仍在。
7. 打开真实纯 UI Preview，确认复用 OWL Renderer、布局与组件呈现正确；触发绑定真实 Action 的事件时显示 disabled 状态且没有 Executor 调用或业务数据变化；返回后确认编辑上下文保留。
8. 执行 Page/Application 校验，检查有效配置通过且错误路径可定位；确认校验不发布、不改已发布版本。
9. 发布测试 Application，确认 UI 显示发布版本状态；复制该 Application，确认得到独立草稿且来源应用不变。
10. 对关键 Workspace、Application Designer、Page Designer/Inspector、纯 UI Preview 和发布/复制结果保存真实浏览器截图至 `docs/hvr/cc05/`；在 IHR/ATR 中记录操作步骤、URL、可见结果及截图路径。截图不得包含密码、token 或敏感业务数据。

该 HVR 使用测试 Application/配置；如需测试用户，仅在现有数据库创建临时账号并通过 ORM 管理，完成后依据授权清理仅由本 CC 创建的用户及其测试记录。不得改动基础主数据/权限。无法安全清理时保留并记录归属，不删除既有用户或记录。

## 8. 需求追溯

| SRS/AT | CC-05 责任 | 主要验收证据 | 责任边界 |
|---|---|---|---|
| `MENU-001..005` | 完整 UI 交付与既有校验/服务集成 | 菜单配置、顺序/条件/Page 导航及非法引用拒绝测试 | Application/权限后端由 CC-01/02；不以显示条件作为授权。 |
| `PAGE-002..008`、`PAGE-011..013` | 完整视觉 Designer 与高级 JSON 编辑 UI | Designer Hoot 集成测试、同一 JSON round-trip、节点/布局/撤销/保存/校验测试 | 同一 JSON contract 和权威 Validator 由 CC-02；组件/兼容 metadata 由 CC-03。 |
| `PAGE-001/009/010` | 与 CC-02 共同验收 | 视觉、JSON、导入的定义一致，结构/引用校验一致 | CC-05 不新建配置协议或 Validator。 |
| `APP-001..012` | 仅 Workspace/Application Designer 的可操作前端 | UI 与 CC-01 lifecycle service 的集成，发布/回滚状态及草稿隔离 | 后端 CRUD、授权、快照、发布、复制、版本和事实保护归 CC-01/既有服务；不得重复持久化。 |
| `ORM-001..003`、`ORM-008` | 仅 Action 选择、参数/返回绑定 UI、引用管理入口 | 消费 CC-04 metadata，配置完成后 Validator 接受/拒绝 | Action CRUD、可信 Method、Executor、安全、事务与权限均归 CC-04。 |
| `GEN-002` | Page Definition 编辑器与 Runtime 同协议的集成子集 | Visual/JSON 保存后由共享 Runtime 读取同一 JSON 的 contract test | Runtime 不重建；全协议覆盖由 CC-02。 |
| `GEN-003`、`SEC-001/002` | 管理入口与既有 Application/服务端校验集成 | 引用查询/错误导航、非 Builder 用户访问拒绝的 service/UI integration test | 不增 Builder 角色、不把前端显示作为安全边界。 |
| `AT-01..04` | Designer/UI 对应子集 | Automation/组件集成；CC-05 Builder 自身 HVR 覆盖工具功能；完整业务旅程仍待 CC-09 | 本次新增 Builder 工具 HVR，不改变完整仓储业务 HVR 在 CC-09 的集中安排。 |

其他需求的责任按冻结 Implementation Plan 保持原分配；本工作包不改变 `JS-008`、`NFR-008` 的 Should 和 `NFR-009/010` 的 TBD 口径。

## 9. 环境、实施及文档边界

- 工作包起草阶段未连接 Odoo 或运行测试；实施阶段环境和命令按 ATR/IHR 记录。
- CC-05 已获明确实施授权。按 AGENTS.md 复用经核验的 `127.0.0.1:5555 / pda_tv01 / http://127.0.0.1:8071`；只通过 Odoo ORM 执行数据核查/测试，不为 CC 新建数据库。
- 实施期只修改当前正式 addon `pda_wms_builder` 和 CC-05 必要的前端/测试文件；不安装无关模块、不修改真实 WMS 业务模块、不提前实施 CC-06 或之后 CC。
- 工作包、ATR、IHR 均放在 `docs/implement/`。实施授权已生效；完成自动化/组件集成、Builder 自身浏览器 HVR、修复和回归后，由评审决定 CC-05 关闭。

## 10. 待实施前复核事项

1. 核对 CC-01 Application 服务可供 OWL Builder 使用的调用入口、并发草稿 revision 和冲突反馈；不足时优先扩展既有服务，不引入平行保存模型。
2. 核对 CC-02 当前 JSON schema/Validator 是否向浏览器暴露可定位的标准错误格式，定义可视化表单和 JSON 编辑器共用的错误呈现。
3. 核对 CC-03 Descriptor/Registry 返回的属性编辑器、I/O/event schema 和 container slot 元数据是否完整，记录缺口并只在已有扩展契约内补齐。
4. 核对 CC-04 Action metadata catalog 与 Script Asset 现有 Odoo 视图如何被 OWL client action 内嵌/打开并安全返回；此处不得为追求界面方便创建第二份资源记录。
5. 明确与 CC-06 预览入口和 JS editor extension 的稳定调用契约，避免 CC-05 内暂时复制一份 Preview/Script 执行器。

**冻结边界：** 本工作包已按补充评审决策 Approved / Baseline，并已通过后续指令正式授权实施；上述范围不改变 SRS/TDD、addon 划分、CC-06 或后续 CC 的职责。实施结果、截图和验收状态须以真实执行证据记录。
