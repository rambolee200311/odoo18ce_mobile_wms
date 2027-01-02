# BeeSmart Mobile WMS Builder UI/UX Design v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **Approved / Baseline — 产品形态冻结（CC-05 CLOSED — PASS）** |
| 版本 | v1.0 |
| 设计范围 | Builder Workspace、Application Designer、Page Designer 与可点击界面原型 |
| 产品基线 | BeeSmart PDA Builder；冻结 SRS v1.1、TDD v1.1、TD-039 |
| 原型 | [交互式三屏原型](BeeSmart_Mobile_WMS_Builder_UIUX_Prototype_v1.0.html) |
| 源码参考 | `eh_board` 本地源码快照：commit `f1679f5d5e857f5e1c629577264fa688b75f1926`；manifest 版本 `18.0.7.2.0`；许可证 OPL-1 |

## 1. 设计目标

本设计把 PDA Builder 作为可信管理员使用的低代码开发工作台。界面目标是让管理员从已有应用、模板或空白应用开始，顺畅地完成 Application 配置、菜单组织、页面搭建、预览、校验和发布。主工作路径直接进入可视化构建任务，不以传统 Odoo List/Form 管理视图作为产品主交互。

设计只定义交互和信息组织，不修改冻结需求、技术架构或权限边界。Builder 管理功能统一由单一 `PDA Builder Administrator` 组控制。Application 的 PDA 使用授权仍单独配置；业务数据权限仍由当前 Odoo 用户的 ACL、Record Rules 和业务 Method 执行。界面不增加 Builder 子角色、组件级授权或 ORM Action 级用户组。

成功标准是管理员能否快速、灵活地交付不同货主的 PDA Application。页面设计应减少寻找入口和配置项的时间，同时让页面结构、JSON 定义、组件元数据与最终 Runtime 页面保持一致。

## 2. 源码研究与设计依据

### 2.1 实际研究的 eh_board 源码

本次复查了仓库内 `references/open_source/odoo18ce_dashboard/eh_board/` 的实际 OWL、XML、Python、manifest、菜单、测试 Tour 与产品截图。引用均为本仓库当前保存的源码快照，commit 和版本见文档头部。

| 观察点 | 源码依据 | 实际实现及可借鉴点 |
|---|---|---|
| OWL Builder 弹窗/属性编辑 | [`add_item_dialog.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/add_item_dialog.js#L66) `AddItemDialog`，[`authoring_dialog.xml`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/authoring_dialog.xml) | 一个编辑面板按 Data、Display、Actions、Advanced、Description 分组；左侧提供组件类型，中央编辑配置，右侧显示实时预览；配置和预览先在前端状态中调整，用户确认后再提交。借鉴“类型/画布/属性”职责分区与配置分组，BeeSmart 属性项改由组件元数据驱动。 |
| 实时预览与持久化边界 | [`add_item_dialog.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/add_item_dialog.js#L161)、`refreshPreview`、保存方法；[`board_action.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/board_action.js#L907) `openAddDialog`、`onEditorSaved` | 编辑窗口先预览，只有用户执行 Add/Save 后父视图才更新项目；新增和编辑走不同回写路径。BeeSmart 延续草稿编辑与显式保存的清楚边界，预览动作不产生真实业务写入。 |
| 组件解析与注册 | [`registry.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/registry.js)、[`board_item.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/board_item.js#L155) | 用 Odoo Registry 按类型 key 解析绘制组件，避免中心组件内堆叠类型分支。BeeSmart 已有 Component/Plugin Descriptor 与 Resolver；Designer 直接读取它们的元数据，不另造目录格式。 |
| 拖拽和布局 | [`grid.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/grid.js#L13) `BoardGrid.onDragStart/onDragMove/onDragEnd` | Odoo OWL 组件自行处理 pointer 拖动、网格吸附、边界和碰撞后推，不依赖额外布局库。其拖放是自由网格、适合仪表板，不适合直接用于纵向 PDA 表单。BeeSmart 采用纵向流式排序和容器放置；只借鉴拖放反馈和可撤销编辑。 |
| 编辑会话保存/撤销 | [`board_action.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/board_action.js#L650) `_enterEdit/toggleMode/discardEdits/onLayoutChange` | 编辑开始时保存布局快照，退出可提交或 Discard；布局变化通过 ORM 写回。BeeSmart 的草稿由 Application Definition JSON 统一保存，支持撤销/重做和离开保护，不使用布局专属数据库模型替代配置 JSON。 |
| 配置复制及模板入口 | [`template_gallery.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/src/template_gallery.js#L18)、[`eh_board_dashboard.py`](../../references/open_source/odoo18ce_dashboard/eh_board/models/eh_board_dashboard.py#L1123) 模板 API | Gallery 先呈现可用模板，再提供选择、预览和应用流程；完整 Dashboard 也可保存成模板。BeeSmart Workspace 把“空白创建、模板创建、复制成熟应用”并列提供，目标是形成独立 Application 配置。 |
| 可测试交互 | [`board_builder_tour.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/tests/tours/board_builder_tour.js#L10)、[`board_template_tour.js`](../../references/open_source/odoo18ce_dashboard/eh_board/static/tests/tours/board_template_tour.js) | Odoo Tour 按 UI 真实事件走编辑器标签、编辑来源并校验保存后没有重复项目。说明编辑器可通过页面行为验收，而不仅依赖模型测试。 |
| 模块入口 | [`eh_board_menus.xml`](../../references/open_source/odoo18ce_dashboard/eh_board/views/eh_board_menus.xml#L4) | Odoo App 根菜单直接打开客户端 OWL 主工作面，同时将配置入口放在次级菜单。BeeSmart 建议 Builder 图标进入 Workspace 客户端，而非打开配置记录列表。 |
| 产品界面参考 | [`shot_builder.png`](../../references/open_source/odoo18ce_dashboard/eh_board/static/description/shot_builder.png)、[`shot_gallery.png`](../../references/open_source/odoo18ce_dashboard/eh_board/static/description/shot_gallery.png) | 编辑屏左侧清晰选择器、中央属性面板、右侧即时反馈；模板以视觉卡片并排浏览。BeeSmart 使用类似分区，但换成 PDA 手机画布与页面结构，并重新设计品牌和交互。 |

实际的 `eh_board` 是 Dashboard Builder，不具备 BeeSmart 所需的 Application 工作台、菜单树、OWL PDA 页面树、Page Definition JSON 编辑或 PDA 预览流程。本设计仅提取它已有的交互机制；不把并不存在的功能归因于它。

### 2.2 许可证及源码使用边界

`eh_board/__manifest__.py` 标记许可证为 OPL-1。此次使用源码和截图进行内部研究，仅把观察结果写成交互建议；本原型的 HTML、CSS、JS 和图标均独立编写，不复制 `eh_board` 源码、样式、模板或产品截图。后续如拟直接复用任何 OPL-1 代码或资产，必须先完成许可证审核及授权判断。

### 2.3 BeeSmart 冻结决策的承接

- Designer 与 Runtime 共用同一套 Page Definition JSON。视觉编辑、JSON 高级编辑、预览、保存和发布校验对同一配置进行读写/检查。
- Application Definition 包含菜单和页面定义；整体校验负责完整性和跨页面引用，Page 校验负责组件树、属性、事件、绑定、布局和组件兼容性。
- Component、Plugin、ORM Action 的 Descriptor/metadata 生成组件库条目、属性控件、事件配置、参数表单和变量绑定候选。标准扩展通过 Registry 发现；特殊组件可以提供自己的属性编辑器。
- 页面使用纵向流式布局，支持固定头部、滚动内容和固定操作栏，以及纵向、横向、卡片网格和声明允许子节点的必要嵌套容器。不建设自由坐标画布。
- Home、List、Operation、Form 是可继续编辑的初始模板，不是封闭的页面类型。
- Workspace 提供独立 Application 创建、复制、成熟应用作为模板、启用状态和公共资源入口；草稿和已发布快照分离，发布/回滚只处理配置版本。
- 纯 UI 预览不得执行真实写入或业务 Validate。模拟动作测试与授权环境真实测试需明确区分，进入真实测试时显示环境。
- 应用切换/发布配置不覆盖已有作业会话及已确认 Fact；持续授权检查由服务端落实，界面提示不能代替检查。
- 菜单、页面标题、按钮和提示信息按冻结多语言需求显示；没有翻译时回退源语言。

### 2.4 已批准的 UI/UX 评审补充

- Workspace Application 卡片默认按最近修改时间从新到旧排序；管理员可切换其他排序，不改变默认值。
- Application Designer 固定采用三栏：Menu Tree、页面/菜单工作区、Application 设置与发布信息。
- Page Designer 左侧组件区域采用 `Components / Structure` 双页签；右侧 `Properties / Variables / Events` 为同级页签。
- 组件事件和 Action 参数优先根据组件输入/输出、事件 payload、Action 参数及返回 metadata 直接提供兼容绑定。只在需要跨事件保留或计算额外状态时，管理员才显式创建 Page Variable。
- 在 Page Designer 的事件配置中可以打开 ORM Action、JS Library 等公共资源选择/管理界面，执行选择、新建或编辑后回到原 Page Designer 上下文；保留当前 Application、Page Definition 草稿、选中节点、事件、配置页签及滚动位置。资源本身仍由 CC-04/CC-06 所属管理能力保存，不另建平行资源记录。
- HTML 原型仅说明界面布局和建议操作流。原型的静态样例、Toast 和模拟提示不是产品功能、自动化测试证据或验收结果。

## 3. 信息架构与全局工作区

Builder App 进入 Workspace。主侧栏保留少量稳定入口：Workspace、Applications、Public Resources。Public Resources 下按 Components、Plugins、ORM Actions、JS Libraries 分页/筛选；这些都是统一管理员管理的公共资产，不额外拆管理角色。Workspace 首次打开时按最近修改时间降序显示 Application；其他排序作为可选筛选。

全局顶部栏显示当前位置、当前语言、帮助入口和管理员账户；进入 Application/Page Designer 后提供面包屑返回。危险操作使用确认对话框；保存、发布、复制和错误状态用清楚的状态标签及通知回报。任何界面不显示技术记录 ID 作为主要标签。

| 入口 | 默认呈现 | 常用动作 |
|---|---|---|
| Workspace | 搜索框、创建主按钮、最近/全部应用卡片、公共资源快捷入口 | 新建、模板新建、复制、打开、停用/启用 |
| Applications | 可筛选的应用卡片/列表视图，可按货主、状态、最近修改筛选 | 打开、复制、改名、停用；复制后的 App 配置相互独立 |
| Public Resources | 组件、插件、ORM Actions、JS Libraries 四个资源类别的目录卡片/表格 | 搜索、看描述和版本/兼容性、打开对应配置编辑器 |

Workspace 的主内容不以普通 Odoo List 为中心。卡片展示：Application 名称及图标、货主/项目摘要、Draft/Published 状态、当前发布版本、最近修改时间和快捷入口，默认以最近修改时间降序排列。更多按钮显示复制和停用；打开卡片进入 Application Designer。小屏幕下卡片变为单列，功能不依赖悬停才可发现。

## 4. 界面一：Builder Workspace

### 4.1 目标和布局

Workspace 回答三个问题：“我有哪些 PDA 应用”“从哪里开始”“常用公共资源在哪里”。采用全局导航侧栏 + 主工作区。顶部显示简洁欢迎语、搜索、`Create Application`；主区有 Recent Applications 卡片和资源入口，不把管理统计、技术信息或多个配置表直接摆在首屏。

### 4.2 创建和复制

`Create Application` 打开轻量创建菜单，提供：

1. **Blank Application**：填写应用名称、货主/适用范围、默认语言，创建草稿并进入 Application Designer。
2. **Start from template**：视觉卡片展示系统模板与可用成熟模板。模板可预览内容摘要，选择后创建新的、互相隔离的 Application 草稿。
3. **Copy an application**：搜索并选取现有应用，输入新名称和目标货主/项目；生成独立配置副本，原应用和已发布版本不受影响。

三种入口共用同一创建向导。必要字段在第一步填好，其他应用配置进入 Designer 后继续调整。创建成功后立即打开新 App，不让管理员回到列表再找刚创建的记录。

每张 App 卡片提供 `Open` 主动作以及 `Copy` 和 `More` 次动作。复制成熟 Application 时显式提示页面配置、菜单和公共资源引用将被复制/复用，运行数据不会复制。是否停用需二次确认并说明其对 PDA 入口的影响。

### 4.3 公共资源入口

首屏资源快捷区提供四个卡片：Components、Plugins、ORM Actions、JS Libraries。每张显示数量和一句描述，进入后在同一 Builder shell 中打开对应资产目录。组件/插件/Action 的可用属性、版本和兼容性信息来自已注册元数据；ORM Action 的配置及引用管理来自其管理界面。资源入口为管理员构建应用提供能力，不需要先理解低层 Odoo 菜单树。

## 5. 界面二：Application Designer

### 5.1 页面构成

Application Designer 编辑 Application Definition 的菜单和页面组成；顶部始终保留应用名、草稿状态和核心动作：`Save Draft`、`Preview`、`Validate`、`Publish`。工作区固定三栏：左侧 Menu Tree，中央当前菜单项/页面列表，右侧 Application 设置与发布信息。常用编辑操作不通过 Odoo List/Form 跳转。

**应用概览区**显示图标、名称、货主/项目适用范围、默认语言、授权 App 范围简述、当前 Draft/Published 状态。改名、图标、显示名称和翻译从这里编辑；应用运行授权仍由已有应用使用授权配置负责，不增加业务权限规则。

**Menu Tree**直观表示 PDA 首页的分组、菜单和页面目标。提供新增分组、新增菜单、移动排序、复制菜单、隐藏/条件、图标和多语言标题。拖动只改变树内顺序或父子层级；禁止拖入不允许的目标并显示落点反馈。菜单条件是显示配置，不是授权。

**Page List**展示当前菜单项引用的页面：页面名、模板起点、状态/未保存标记、引用位置。可新建、复制、重命名、打开 Page Designer、移除引用。多个菜单可以指向同一 Page；删除页面前应显示受影响引用，避免误删仍被使用的页面。

### 5.2 应用级操作

- **保存草稿**：将整个当前 Application Definition 保存为唯一可变草稿；页面局部更改和菜单更改一起保存。保存后提示最近保存时间/状态。
- **预览**：使用共享 OWL Runtime 渲染当前草稿；默认纯 UI，不调用真实 ORM 写入或 Validate。预览面板上清楚标示 `UI Preview — business writes disabled`。
- **校验**：服务端依据统一协议做 Application 整体校验，包括 Menu → Page、事件/Action、Script Library、扩展依赖和跨页面引用；结果汇总为按页面路径可点击的错误列表。
- **发布**：仅当完整校验通过后允许发布。弹出发布摘要，明确新版本及影响；发布生成不可变配置快照。应用发布不会改变其他 Application，也不会覆盖进行中会话或已确认 Fact。
- **版本与回滚**：显示配置版本历史及发布说明；回滚操作针对 Application 配置快照，不回滚 OWL/Plugin/Python 代码。界面不提供“回滚运行时代码”。

## 6. 界面三：Page Designer

### 6.1 工作台布局

Page Designer 采取左侧双页签工具面板 + 中央 PDA 画布 + 属性检查器的三栏布局：

1. **左栏：Components / Structure 双页签**。Components 页按 Basic、WMS、Layout 分类，支持搜索、收藏、点击添加及拖入；Structure 页显示当前组件树。组件条目含名称、图标、简短用途和兼容提示。容器按其 Descriptor 声明的 slot/子节点限制允许放置对象。
2. **中间：移动端页面画布**。画布外框保持近似 PDA 纵向比例；固定头部、滚动内容、固定底部操作栏区域均有边界和名称。画布内容由共享 OWL Renderer 渲染，当前选中组件显示边框和快速操作。小屏/低高度下画布自身可滚动，不缩放成自由坐标编辑面。
3. **右栏：属性检查器**。Properties、Variables、Events 三类上下文页签根据选择对象显示内容。属性控件由 Component Descriptor 的 schema/default/metadata 生成；变量和事件根据协议、扩展元数据提供候选及参数绑定控件。自定义复杂组件可以提供专属属性编辑器。

画布上方工具条含页面名称、模板类型标记、撤销/重做、设备尺寸选择、`Preview`、`Save Draft`。JSON 高级编辑入口始终可达，并明确提示它编辑同一 Page Definition JSON。视觉编辑和 JSON 编辑切换后运行同一结构、引用校验；无效 JSON 阻止发布并定位路径。

### 6.2 拖入、排序与选择

- 可把组件从左栏拖到画布可接受的插入线、容器 slot、头部或底部区域；光标和插入线显示有效落点。也支持组件行上的 `+` 按钮，避免触屏、键盘或辅助技术用户只能依赖拖拽。
- 拖入后创建新的组件实例 ID，不共享实例属性；重复使用同一组件类型时仍引用同一注册组件定义。
- 组件树显示嵌套关系、区域和节点类型。选择画布/树节点后，画布高亮、树滚动定位、属性检查器同步定位同一节点。
- 组件更多菜单可复制实例、上/下移动、移动到容器、删除；删除前显示确认，并同步更新引用/当前配置。
- 纵向/横向流式容器按顺序布局；卡片网格使用列数和间距属性，不允许直接设组件 x/y 坐标。容器元数据声明可接受的子组件和 slot。

### 6.3 属性、变量与事件配置

**Properties** 显示组件名称、显示标题、布局/样式、默认值及 schema 元数据。基础属性自动生成 Text、Number、Boolean、Selection、Reference 等编辑控件。绑定属性提供“静态值 / 绑定变量 / 表达式（若元数据支持）”选择，并展示变量域与类型；不可兼容的绑定不提供为候选。

**Variables** 以 `app`、`page`、`context`、`state`、`event`、`result` 域呈现当前页面和组件/Action metadata 已知的字段，并允许查看引用路径和数据类型。参数绑定优先从事件 payload、组件 output、已配置 Action result 及现有变量中自动发现并匹配类型；不要求管理员把每一个事件值都手工声明成中间变量。只有跨事件需保留、转换或复用的值才显式添加 Page Variable。组件间数据联动使用同一 JSON binding，不需要编写场景专用 JS。

**Events** 列出组件 Descriptor 提供的事件（如 input、change、scan、confirm、click、focus）。事件配置按一个轻量流程列表显示：条件 → Validator → Local Action / Custom JS / ORM Action → 结果绑定/消息/导航。管理员可增减、排序、复制动作，逐项配置参数和返回绑定。ORM Action 参数候选及结果字段来自 CC-04 的 Action metadata；JS Library 引用来自公共资源目录。事件面板可打开相应资源选择/管理视图，创建、编辑或选择资源后返回时恢复当前页面、事件、节点、未保存草稿及滚动上下文。无需为页面引入 BPMN 流程画布。

### 6.4 Preview 和测试模式

Preview 默认为纯 UI：不执行 ORM Action、不写库存事实、不调用真实 Validate。模拟动作测试可在显式测试入口执行受控模拟响应，界面常驻显示模拟状态。真实业务测试必须由授权操作者主动选择已授权非生产环境，并显示环境标识及可发生写入的范围。预览和调试变量、事件、参数、返回及错误按 SRS 脱敏规则处理。

在 Preview 顶部提供桌面工作台返回按钮，手机内显示 PDA 页头、滚动内容、底部固定操作区。关闭 Preview 回到原选中节点与属性状态，避免破坏编辑上下文。

## 7. 典型完整操作流程

以“Rotterdam 收货及上架”应用为例：

1. 管理员从 Odoo PDA Builder App 进入 Workspace；选择 `Create Application → Start from template`，或空白创建后输入应用名和货主/项目。
2. 创建后直接进入 Application Designer。先改应用名称、图标和适用范围，然后在 Menu Tree 组织 Inbound、Put-away 等菜单组。
3. 在 Inbound 菜单下新建 Page，选择可编辑的 Operation 模板；点击 `Open Page Designer`。
4. 在组件栏搜索 Scan Input、ProductTrackingInput、Record Card List 和 Action Bar，依次加入页面；通过插入线排序，使用固定头部/滚动内容/固定操作区。
5. 选中扫码组件，在 Properties 设置提示文案和绑定；在 Events 配置 Parser / 已登记 ORM Action，映射扫描结果到 `state`；在条件/追踪组件中配置需要的 WMS 组件元数据。将 Confirm 按钮事件绑定到经授权登记的 ORM Action；页面不直接拼业务库存规则。
6. 在 Variables 检查变量类型与引用；在画布切换组件、检查层级和组件树。需要特殊逻辑时编辑内嵌 JS 或选用 JS Library；两者接受一致的审查和执行限制。
7. 点 `Save Draft`，使用纯 UI Preview 检查手机布局；页面异常从预览返回可定位到相应组件。模拟 Action 测试与真实测试分开入口。
8. 回到 Application Designer 检查 Menu → Page 导航、跨页面引用及依赖；运行 Application Validate。按错误路径逐项修复并保存。
9. 发布页显示版本摘要与提示，管理员确认后发布为新的不可变配置版本。Workspace 卡片显示 Published 和版本号。日后复制成熟 Application 会得到独立草稿；发布或配置回滚不覆盖正在运行作业中的会话及已确认 Fact。

## 8. 状态与反馈

| 状态 | UI 表达 | 下一步 |
|---|---|---|
| Draft / 未保存 | 明确显示 Draft 与 “Unsaved changes”；保存按钮突出 | Save Draft、Undo/Redo 或离开确认 |
| 已保存草稿 | `Saved just now`/最近保存时间 | Preview、Validate、继续编辑 |
| 校验失败 | 错误清单显示问题摘要、页面/节点路径和跳转入口 | 点击错误聚焦树/画布节点 |
| 可发布 | 校验通过、发布按钮启用 | 查看发布摘要并确认 |
| Published | 显示当前配置版本及时间 | 新改动进入草稿；可再次发布或回滚配置版本 |
| 预览 | 顶部常驻 `UI Preview — no business writes`；若切换测试模式，状态标签改变 | 返回编辑，恢复原选中节点 |
| 扩展不兼容/缺失 | 显示扩展名称、版本范围和依赖页面路径 | 选择兼容扩展或修复配置，不静默降级 |

删除页面、停用应用、发布/回滚和清除未保存更改等需要不可逆/影响范围确认的动作，显示准确对象和影响，不用泛化的“确定吗？”。

## 9. 交互原则和边界

- **先给可用起点**：空白、模板和复制入口清晰并列；新建后直接进入编辑。
- **上下文一致**：选中组件、树节点和属性面板始终指向同一实例；面包屑保持 Workspace → Application → Page。
- **所见即所得，但不越权**：预览和设计器复用实际 OWL Renderer；按钮显示与实际服务端授权不矛盾，真正的权限仍由服务端校验。
- **结构化而非坐标化**：页面组件采用流式区域和声明式容器，支持拖动排序；PDA 页面不做桌面式自由定位。
- **元数据驱动**：标准组件/插件/Action 的目录和编辑器来自注册元数据。新增标准扩展不要求改 Runtime 或 Designer 核心。设计器只为必要特殊组件提供定制编辑器。
- **清晰的保存含义**：Page 保存的是唯一 Application 草稿配置中的对应 Page Definition；发布生成独立快照；引用索引属于可重建派生数据。
- **避免 Builder 角色膨胀**：配置工作台按单一可信管理员设计；不把组件能否拖入、属性是否可见扩展成安全授权系统。
- **不让标签变权限**：菜单条件、组件显示/禁用和按钮状态只是交互配置，不替代 Application 使用授权或 ORM ACL/Record Rules。
- **对失败可恢复**：错误与失败校验保留用户编辑；输入校验明确字段及原因；发布失败不丢草稿。
- **满足键盘及平板输入**：新增/移动组件均有非拖拽操作；焦点可见；表单控件可键盘操作；窄屏下侧栏折叠为抽屉，画布保持可视。

## 10. 与冻结 SRS/TDD 的边界对照

| 设计内容 | 基线承接 | 本设计不改变的内容 |
|---|---|---|
| Workspace/Application 创建、复制、成熟 App 模板 | APP-001、APP-010 | 不重新定义 Application 模型和复制实现 |
| Menu Tree、应用入口和本地化 | MENU-001..005、LOC 相关需求 | 菜单条件不是授权；不创建新作业枚举 |
| Page Designer、单一 JSON、可视化和高级 JSON 编辑 | PAGE-001..013、GEN-002 | 不建立第二配置协议或自由画布 |
| 元数据驱动的组件属性/事件/变量编辑 | COMP、PLUG、PAGE 需求 | 不替换 CC-02/03 已实现 Registry/Descriptor/Resolver |
| App 独立草稿、发布快照、配置回滚 | APP-004..011 | 不回滚 addon 软件代码，不影响进行中作业/Fact |
| 单一 Builder Administrator | TD-039、SEC-001/002 | 不新增 Builder 细粒度管理角色及 Action 权限矩阵 |
| ORM Action 与业务访问 | ORM-001..008 | 不构造权限引擎；不执行未登记动作；业务校验继续在 ORM Method |
| 纯预览/模拟/真实测试分层 | JS、PREVIEW、SEC 需求 | 不让 Designer 预览产生真实业务写入 |

## 11. 原型使用说明

打开 [BeeSmart_Mobile_WMS_Builder_UIUX_Prototype_v1.0.html](BeeSmart_Mobile_WMS_Builder_UIUX_Prototype_v1.0.html) 查看交互示意。原型用于表达三层工作台、布局和操作入口；所有样例、保存提示、校验提示、发布提示及资源选择行为均为前端模拟，不连接 Odoo、ORM、真实权限或数据库，不能据此验收产品功能。

## 12. 评审决定及后续边界

- Workspace 最近修改降序、Application Designer 三栏、Page Designer 组件库/组件树双页签、Properties/Variables/Events 同级页签已确定，后续实施按这些布局约束验收。
- 资源创建/编辑入口须保留当前设计上下文；Action 与变量绑定优先消费现有 Descriptor/Action metadata，减少人为维护的中间变量。
- Prototype 仅作为交互参考，不把模拟功能计入产品实现、测试或验收。

本文件的产品交互方向已评审通过，并由 CC-05 实际交付及关闭评审确认。Builder Workspace、Application Designer、Page Designer 的当前信息架构、布局和视觉形态作为 Approved / Baseline 冻结；后续 CC 通过既有扩展点补充能力，不扩大 CC-05、不重新设计这三屏。HTML 原型仍仅作为界面交互参考，不替代正式功能验收。
