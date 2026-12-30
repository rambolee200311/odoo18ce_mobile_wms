# BeeSmart PDA Builder 开源源码研究 v1.0

**日期：** 2026-12-30  
**用途：** 为正式 SRS 提供源码研究依据；不是 SRS、TDD 或产品实现承诺。  
**研究边界：** 只读源码和现有 TV 交付物。本轮没有改动 PDA Builder、Runtime、业务 addon，没有安装 Odoo 模块或创建数据库，也没有运行参考项目。

## 1. 结论摘要

四套 Builder 展示了互补的设计经验，而不是一套可直接搬进 Odoo 的完整方案：

- **eh_board** 最接近 Odoo 18 + OWL 的技术环境，能借鉴 Odoo Registry、OWL 组件分发、属性配置对话框、布局持久化及版本快照。它是看板编辑器，核心画布采用 12 列可拖动/缩放网格；对 PDA 页面，更适合作为 Registry 和 Odoo 集成方式的参考，不适合照搬网格布局。其 Manifest 声明 OPL-1，本报告不建议直接复制代码，除非另行取得许可。
- **AMIS** 的强项是 Schema、Renderer、Editor Plugin 和 Action Registry 之间有成体系的契约。它的事件可按顺序异步执行动作并根据表达式分流，编辑器插件可定义组件属性面板、事件和动作元数据。它是 React 生态，适合借鉴协议和设计器能力组织方式，不适合作为 BeeSmart Runtime。
- **Form Create Designer** 展示轻量组件面板、表单画布、结构树、复制/删除、设备预览、规则编辑及移动端表单渲染的组合。其 Rule 对象和 Vant Renderer 紧密配套，属性编辑主要由组件自身配置提供，Designer 依赖 Vue 3、Element Plus、Vant、vuedraggable，不是 OWL 可复用代码。
- **Epage** 最清楚地拆出了 Designer、Core Schema/Store/Logic、移动端 Renderer；其 widget Schema、属性设置器和渲染器按 widget 名称协作。它的移动端示例有嵌套、选择、复制、删除及事件逻辑，但版本较旧（Vue 2 / Vant 2），页面逻辑也使用动态函数执行，不宜直接引入。

当前 TV 已覆盖 JSON 驱动 OWL 渲染、组件 Registry、通用变量、事件与路由、Validator/Condition/Action/Parser/Merge Registry、受控 ORM Action 和 WMS 复合组件。现有 TV 未形成统一的 Designer 组件元数据协议：组件 Registry 返回 OWL 类，WMS 插件各自带有少量 parameters metadata，Action Registry 元数据由服务端配置，但组件属性 Schema、事件 I/O、可用容器、版本兼容性还没有由一个契约共同驱动 Runtime 和 Designer。因此正式 Page Designer 应消费现有 Registry 与 Action Registry 的可发现元数据，不能另造只给 Designer 使用的平行配置语言。

推荐的最小方向是 **OWL 纵向流式页面设计器**：页面由固定 Header、可滚动 Content、固定 Action Bar 三个可配置区域构成；组件沿纵向排序，容器只提供必要的嵌套分组；设计画布是运行时同款手机预览，不开放任意坐标定位。属性面板、事件编辑器和插件目录由 TV 扩展契约产生。配置草稿、验证、预览和保存应与上线发布治理分开排期。

## 2. 源码、版本与许可

研究参考的分支、Commit、本地路径和许可证声明详见 [参考源码清单](../references/open_source/README.md)。本报告引用均固定到研究时的 Commit；上游后续版本可能变化。

| 项目 | 研究版本 / Commit | 源码许可声明 | 依赖 / Odoo OWL 适配成本 | 适用结论 |
|---|---|---|---|---|
| eh_board | Odoo addon 18.0.7.2.0；f1679f5d5e857f5e1c629577264fa688b75f1926 | OPL-1 | 原生 Odoo 18 + OWL。依赖 base、web、mail。与运行环境近，但许可限制代码复用。 | 学习 Odoo Registry、OWL 资产及 Odoo 数据模型集成；代码复用必须先审许可。 |
| AMIS / amis-editor | package 6.13.0；b07b9e53a69eacb5dc179b17f28fe8b7e86092c5 | 仓库根 Apache-2.0；amis-editor 与 amis-editor-core 包 manifest 声明 ISC | React 18、MobX/Schema Renderer 等。移入 OWL 成本高，建议只借鉴概念/协议。 | 学习 Schema 与 Editor Plugin 的信息契约和事件动作编排。 |
| Form Create Designer | @form-create/vant-designer 3.6.0；d5ef39661ee516d2e82400ecc8f679bffe1fa6a9 | MIT | Vue 3、Element Plus、Vant、vuedraggable、CodeMirror。OWl 不能直接挂载其组件。 | 学习表单式移动画布、组件树、规则配置和即时预览。 |
| Form Create Runtime | @form-create/vant 3.3.8；ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5 | MIT | Vue 3 + Vant 4；Designer 与 Runtime 配套。 | 判断 Rule Schema、校验/联动如何落到实际渲染器。 |
| Epage | epage 0.7.4；0c9dc523a6ff35c50f1deb81111524bea3467725 | MIT | Vue 2、Vuex 3、iView，依赖 epage-core；旧版 Vant 移动组件另依赖 Vue 2。 | 学习独立 Core Schema/Store/Logic 与移动 Renderer 的分层。 |
| Epage Core / Epage Vant | core 0.5.6；e80068593524db8b6ea1b6ee224d4c2b5a7bccf9；vant 0.6.1；dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80 | MIT | Vue 2 / Vant 2。OWL 适配成本高，项目提交时间为 2021 年。 | 阅读 Schema、控件扩展、依赖联动和移动组件渲染。 |

**许可注意：** AMIS Editor 子包的 ISC 与仓库根 Apache-2.0 声明存在包级差异；商业分发前需要核验具体 npm 发布物和依赖许可证。本报告只记录源码中的许可证字段，不构成法律意见。eh_board 的 OPL-1 不应被误称为 OSI 开源许可证，也不能因为源码可读就推导出可复制或分发权限。

**地址可用性：** 用户提供的 baidu/amis-editor 独立仓库 URL 没有作为 Git 仓库访问成功；编辑器代码实际位于 baidu/amis 主仓库 packages/amis-editor 和 packages/amis-editor-core。didi/epage-core 地址不存在；epage/package.json 实际指向 epage-team/epage-core。所读真实依赖仓库已放入 references/open_source。

## 3. 各项目源码分析

### 3.1 eh_board：Odoo/OWL 集成与布局编辑

**组件注册和渲染分发。** addons/eh_board/static/src/registry.js 建立 Odoo Registry category eh_board_items，并按 key 注册组件类；BoardItem.component 根据服务端 meta.component 或 meta.type 从 Registry 查找对应类。这是明确的 key → OWL 类分发，没有把所有图表写在一个大 switch 中。[registry.js](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/registry.js#L18-L39) · [board_item.js](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/board_item.js#L159-L162)

**画布和交互。** BoardGrid 以 OWL 组件实现 12 列网格，采用浏览器 Pointer Events 自行做拖动、改尺寸和碰撞后向下推移；布局计算后交由 onLayoutChange。依赖浏览器事件而不是 GridStack、jQuery 或 interact.js。[grid.js](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/grid.js#L7-L31) · [拖动和布局压实](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/grid.js#L111-L189)

**配置、持久化和历史。** eh.board.dashboard.save_layout 校验编辑权限、清洗客户端布局并保存到 active layout；commit_layout 记录编辑前布局；get_layout_history 提供有上限的历史列表；restore_layout 恢复所选版本。eh.board.layout.version 将网格 JSON、密度和父版本作为一个版本记录。[dashboard.py](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_dashboard.py#L1333-L1455) · [layout version model](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_layout_version.py#L11-L35)

**导入导出。** eh_board 有可移植模板定义及节点引用重映射，服务端拒绝无效定义、数据库内数字 ID、超范围节点和无法还原的引用。它是 Dashboard/template 范围，不是完整 PDA Application 多页面发布包。[portable model](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_portable.py#L10-L41) · [dashboard import/export](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_dashboard.py#L1285-L1331)

**适合借鉴之处。** OWL registry 调度、动态组件边界、权限检查、后端规范化 JSON、布局快照、拖拽过程与最终持久化分离。12 列网格和 resizing 面向分析看板，不适合 PDA 扫码页面的纵向信息密度、固定底部操作、焦点和滚动语义。只可借鉴机制；OPL-1 下不得未经许可搬用其代码、样式或模板。

### 3.2 AMIS：Schema、Editor Plugin 和动作图

**Designer 插件架构。** amis-editor-core 的 BasePlugin 将 Renderer 识别、组件区域、Schema、属性面板、事件、动作、JSON Schema、工具栏及上下文菜单作为插件接口。buildEditorPanel 会把插件提供的 panelBody / controls 交给 Schema Form 渲染；registerEditorPlugin 管理插件注册，manager 会发现并动态加入插件。[BasePlugin 面板](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L1114-L1168) · [自动生成配置面板](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L1171-L1244) · [插件注册和动态加入](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/manager.ts#L120-L145) · [动态插件发现](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/manager.ts#L483-L517)

**组件属性和事件编辑。** ButtonPlugin 用 eventControl 生成 onEvent 配置区；基础插件信息含 rendererName、regions、$schema、scaffoldForm、events、actions 和面板生成函数。插件可以给默认事件配置、属性面板和组件特定动作提供结构化描述；高级组件也能定制面板。[Button Plugin](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor/src/plugin/Button.tsx#L390-L412) · [插件字段](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L860-L908) · [JSON Schema / 面板钩子](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L964-L1000)

**数据域和绑定。** dataMapping 遍历字符串及对象，根据当前数据域解析纯变量、插值、对象映射和数组逐项映射；DataScope 有 parent/children、id、tag/group 与 JSON Schema 结构。它不是把所有数据绑定都塞入任意 JS 文本，而是由 Schema 表达引用与结构，Runtime 做解析。[dataMapping](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/dataMapping.ts#L8-L99) · [DataScope](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/DataScope.ts#L13-L55)

**事件与动作。** Renderer Event 读取 Schema 的 onEvent[eventName] 并把 event data / scoped context 交给监听器；runActions 按配置数组顺序 await 动作、捕获异常并支持 stopPropagation；动作参数和 data 都先用数据映射规则计算。动作类型通过注册表解析，包含组件动作、跳转、异步请求、条件和自定义动作等。[事件派发](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/renderer-event.ts#L299-L378) · [动作序列执行](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/Action.ts#L162-L225) · [动作参数绑定和调用](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/Action.ts#L315-L367)

**条件和脚本。** Formula 工具提供受限变量/过滤器解析，也有 js 表达式分支；后者用 new Function 编译表达式。CustomAction 把配置字符串转成异步函数，并将 renderer、doAction、event 传入。它让管理员脚本能继续编排动作，但不是安全隔离沙箱；不能将这种同页面 JS 机制直接照搬成可执行不可信用户脚本。[Formula JS](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/formula.ts#L92-L125) · [CustomAction](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/CustomAction.ts#L38-L82)

**编辑器应用边界。** Editor.tsx 接收 schema value，维护 Editor Store，并向宿主调用 onChange、onUndo、onRedo、onSave、onPreview。由此可见它能编辑页面 Schema、支持撤销/重做和预览；业务 Application、菜单、用户权限、审批发布及版本回滚仍由集成宿主处理，不应仅因引入 AMIS Editor 就认为这些治理能力自动存在。[Editor props / Store](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/component/Editor.tsx#L180-L243) · [undo / save / preview](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/component/Editor.tsx#L545-L580)

**借鉴边界。** 值得移植到 OWL 的是插件描述能力、Schema Form 配置面板、作用域数据映射和有序动作协议。AMIS Editor/Runtime 使用 React 组件、数据 Store 与 Renderer 约定，直接集成会形成另一套前端栈和运行时，不符合当前技术路线。

### 3.3 Form Create Designer：轻量表单设计器

**设计器结构。** FcDesigner.vue 把组件面板、组件树、拖放画布、配置工具栏、设备切换、JSON Preview、保存回调和预览组合在一个 Designer 中。DragBox 使用 draggable 更新规则列表；DragTool 对节点提供选中、复制、添加子组件和删除入口。组件树和画布共用当前规则对象，方便从树上定位嵌套节点。[FcDesigner](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue#L53-L130) · [设备、保存及预览工具](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue#L134-L211) · [拖放列表](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/DragBox.vue#L1-L48) · [节点工具](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/DragTool.vue#L1-L40)

**Schema / 元数据。** Designer 的主要配置单位是 form-create Rule，含 type、field、title、props、validate、children、control、effect、事件等。组件分类由菜单配置组织；每个组件由自身 Config/Rule 文件决定有哪些属性，而非从一个统一 JSON Schema 自动推导所有面板。Form Create Runtime 通过 Core 的 schema/control/effect 和 UI 适配层把规则映射到 Vue/Vant 控件。[菜单类别](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/config/menu.js#L1-L22) · [Rule Runtime 联动](https://github.com/xaboy/form-create/blob/ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5/packages/core/src/handler/effect.js#L33-L104) · [条件控制](https://github.com/xaboy/form-create/blob/ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5/packages/core/src/handler/loader.js#L218-L265)

**自定义 JS。** FnEditor 保存时用 new Function 验证/构造函数文本；form-create core 的 context compiler 也会对配置函数字符串使用 new Function。代码在页面上下文中执行，不构成隔离安全边界；编辑器的编译试错只检测语法，不能替代审查、沙箱、超时、权限或 ORM 服务端验证。[FnEditor](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FnEditor.vue#L134-L160) · [Core compileFn](https://github.com/xaboy/form-create/blob/ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5/packages/core/src/handler/context.js#L18-L37)

**移动适配价值。** Vant Designer 提供设备切换及移动布局预览，Rule Renderer 可运行于 Vant 页面；但 Designer 面板自身依赖 Element Plus，整个工程 Vue 3 化，包之间有版本配套要求。它适合作为交互参考和规则契约研究，不适合直接嵌入 Odoo OWL。尤其 WMS 还需额外解决扫码硬件输入、连续扫码焦点、固定操作栏及服务端事务调用。

### 3.4 Epage：Designer / Core / 移动 Renderer 分层

**三层结构。** epage 负责编辑器壳、左侧 widget 工具、Schema/Logic 面板、右侧设置和手机预览；epage-core 提供 RootSchema、BaseSchema、Vuex Store、widget 注册、复制/删除/选择和 Logic；epage-vant 提供 Vant UI 控件及递归 Widget Renderer。Epage 构造器通过 widgets、schema、plugins 和 render 入口初始化 Store 与 Designer。[Designer layout](https://github.com/didi/epage/blob/0c9dc523a6ff35c50f1deb81111524bea3467725/src/index.vue#L1-L102) · [Epage 初始化和 plugin hooks](https://github.com/didi/epage/blob/0c9dc523a6ff35c50f1deb81111524bea3467725/src/Epage.js#L20-L99) · [Renderer](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/render/VueRender.js#L12-L52)

**组件和嵌套。** BaseSchema 提供唯一 key、widget 类型、hidden、option 和 style；GridSchema 以 children/list 保存容器层级，按 widget key 找对应 Schema class 构造子节点。StoreConf 把已注册 widgets 摊平为 key → widget，并读取组件声明的 Setting、Schema.validators。移动端 Item Renderer 对 container 递归渲染 children，叶节点从 flatWidgets 找 View。这是较完整的组件 Schema / 属性设置器 / Runtime 绑定样例。[BaseSchema](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/schema/BaseSchema.js#L15-L60) · [嵌套 GridSchema](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/schema/base/grid/Schema.js#L15-L67) · [Widget Registry / Setting / validators](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/store/StoreConf.js#L15-L102) · [递归移动组件](https://github.com/epage-team/epage-vant/blob/dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80/src/entry/item.vue#L17-L76)

**联动和事件。** EventLogic / ValueLogic 支持 prop 规则或 script 分支，定义目标 schema key 和 effects；Logic.applyPatches 把属性效果应用到 schema。移动 Renderer 将组件事件通过 schema key 传回页面逻辑。它可实现简单 UI 事件和属性联动，但不是事务工作流引擎。[EventLogic](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/logic/EventLogic.js#L3-L25) · [Logic effect application](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/logic/Logic.js#L67-L129) · [移动 Renderer event boundary](https://github.com/epage-team/epage-vant/blob/dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80/src/entry/item.vue#L120-L128)

**脚本和风险。** Script.exec 在主线程用 new Function 执行脚本并传入 Context；按钮可直接执行配置脚本。Epage Core 还包含 Worker 数据适配器，不过 Worker 存在并不等于通用逻辑都安全隔离。两种路径应按入口分别审查；本研究未将 Epage 的 Worker 认定为抗恶意代码的安全沙箱。[Script.exec](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/script/index.js#L1-L16) · [Button script invocation](https://github.com/epage-team/epage-vant/blob/dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80/src/widgets/button/View.vue#L53-L69) · [Worker adapter](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/store/Fetch.js#L62-L79)

**布局及项目状态。** Epage Designer 有 PC / H5 预览和可插拔工具/设置面板，epage-vant 组件树可嵌套；现有样例偏表单布局，并没有看到固定 PDA Header / Content / ActionBar 的标准区域契约。源码版本及依赖很旧（2021 年，Vue 2/Vant 2），且没有证据表明它自带完整应用权限、草稿发布、发布回滚治理。

## 4. 机制横向比较

| 机制 | eh_board | AMIS | Form Create | Epage | 对 PDA Builder 的启示 |
|---|---|---|---|---|---|
| Renderer / Designer 分离 | OWL 看板组件与看板动作相邻；非通用页面协议 | Schema Renderer 与 amis-editor/plugin 明确分包 | Designer 与 Vue Rule Renderer 配套 | Designer、Core、移动 Renderer 分层 | 保持一个 OWL Runtime，Designer 只编辑并预览其 JSON。 |
| 组件登记 | Odoo Registry key → OWL Component；不包含完整编辑元数据 | EditorPlugin 关联 rendererName、$schema、scaffold、events/actions | 菜单 + 组件 Rule/Config；属性面板按组件规则实现 | widget module 暴露 Schema、View、Setting | 把注册事实和 Designer 元数据放入统一、可版本化的插件契约。 |
| 属性面板 | 面向看板图表配置 | plugin panelControls/panelBody 可 Schema Form 自动编辑 | 组件各自 Rule/Config 决定面板项 | Widget Setting / Schema 提供面板 | 默认字段由元数据生成，特殊编辑器允许插件自定义。 |
| 布局 | 12 列自由拖放网格、可 resize | 复杂容器/区域与结构树 | 表单流式画布、支持嵌套和设备预览 | Grid children/list、嵌套 widget | 采用 PDA 纵向列表和有限嵌套，不采用坐标画布。 |
| 配置 / 数据绑定 | 看板 widget config 与布局 JSON | JSON Schema、作用域、dataMapping 和表达式 | Rule 对象、field、control/effect | Schema、model、Logic patches | 保持 TV 既有变量绑定语法；扩展约束表达式与版本校验。 |
| 事件 / 动作 | 主要为看板 drill/filter/config 交互 | onEvent → 有序 async Action[]、数据映射、stop/error 控制 | 控件 change / submit / effect 和组件事件 | EventLogic + effects/script | UI 编排只覆盖事件/校验/本地动作/ORM 动作/结果绑定/导航；不增加 BPM。 |
| 自定义 JS | 本研究样本以看板数据 authoring 和受控能力为主，不作为任意 JS 范例 | CustomAction / js formula 使用 Function；不隔离 | FnEditor 与 Core 使用 new Function | 主线程 Script.exec 使用 new Function；另有 Worker adapter | 只允许管理员审核脚本；继续采用 TV02 已验证的受控 sandbox 边界，不允许浏览器权限等同服务器权限。 |
| 撤销 / 预览 / 保存 | Layout 快照和 restore | undo/redo/save/preview 可由 Editor Store 与宿主回调管理 | 预览、JSON、保存回调及基本操作 | PC/H5 预览、Schema/Logic 面板 | SRS 可提撤销/重做与预览；发布/回滚须定义服务端对象和权限，不能混为 Designer 的保存按钮。 |
| 应用/页面治理 | Dashboard / 模板 / 用户权限，不是 PDA App 发布 | 编辑 Page Schema；应用治理由宿主集成 | 输出表单 Rule，持久化由宿主负责 | 编辑 Schema，应用管理由宿主负责 | 明确本期 Designer 管“页面草稿”，App、菜单、租户/仓库绑定和发布版本单独定义。 |
| Odoo 18 OWL 复用成本 | 低，但受 OPL-1 限制 | 很高 | 很高 | 很高且技术栈陈旧 | 源码层面只把 eh_board 当平台集成参考；其他项目采用架构借鉴。 |

### 4.1 页面、应用和发布能力核对

| 能力 | eh_board 实际实现 | AMIS 实际实现 | Form Create 实际实现 | Epage 实际实现 |
|---|---|---|---|---|
| Application / 多页面 | Odoo Dashboard 记录及其 widget/layout；不是 PDA Application / Page 集合。 | Editor 管理单个 schema 编辑上下文；App、菜单和权限由宿主应用提供。 | Designer 编辑一组表单 Rule；App 与页面路由由接入宿主负责。 | Editor 初始化一个 RootSchema；PC/H5 是设计/渲染视图选项，不是 App 页面管理器。 |
| 页面模板 / 复制 | 有 Dashboard 模板/portable definition；它导入的是 Dashboard/widget 引用。 | Schema scaffold、组件模板和复制粘贴服务于编辑器 Schema；产品宿主需负责业务页面组织。 | 组件 Rule 可拖放、复制和追加子项；没有据此建立完整应用模板中心。 | Widget 支持复制/动态添加；没有看到跨应用页面模板仓库。 |
| 菜单 / 导航 | Odoo client action 打开 Dashboard；不是 PDA 多页面导航配置系统。 | Editor 支持 schema 页面内动作/链接，但菜单树属宿主职责。 | 表单 Submit/事件配置，不是 App 菜单定义。 | 页面组件事件和业务逻辑在 renderer 内；无完整 app menu 路由管理。 |
| 导入 / 导出 | Dashboard portable export/import 有后端 schema 校验及引用重绑。 | Editor schema 由宿主通过 value/onChange/save 接管，可持久化 JSON；具体跨环境包由宿主实现。 | JSON Preview/规则数据可供接入方存取；存储与环境迁移由宿主实现。 | RootSchema 可读写和展示 Schema 面板；持久化、迁移由接入应用实现。 |
| 草稿 / 发布版本 | Layout 有历史快照和恢复；这是布局版本，不是完整页面发布生命周期。 | Editor 有本地编辑 Undo/Redo 与 save callback；未证明自身提供业务应用发布审批。 | 有预览和保存回调；未证明内建多版本发布回滚。 | 有预览及 schema 编辑；未证明内建发布/回滚治理。 |
| 组件/脚本引用影响 | portable export 对 widget ref 作映射；未见 PDA 插件/Action 版本兼容检查。 | Plugin/renderer 有 schema/renderer 标识和动作定义；宿主负责运行版本治理。 | Rule 引用控件 type 和函数文本；需与对应 Vue Renderer 版本匹配。 | Widget key 和 renderer module 配对；依赖版本需按宿主发布。 |

该核对区分源码中看得到的实际行为和接入方需要补齐的宿主管理功能。不能把 Designer 的 Save 按钮、预览或 JSON 导出等同于具备正式发布、审批、跨环境晋级和回滚。

## 5. 对现有 TV 实现的差异

### 5.1 已经具备，不应重复建设

- **TV-01 Runtime** 已用 JSON page definition 递归渲染 OWL 组件；解析 app/page/context/state/event/result 变量；支持条件、输入事件、点击、页面加载、扫码、消息、聚焦、页面导航和动作返回结果绑定。[runtime.js](../tv/pda_wms_builder_tv01/static/src/js/runtime.js)
- **TV-01 Component Registry** 已通过 pda_runtime_components key 动态选择 PageHeader、ScanInput、TextInput、NumberInput、RecordCardList、StatusMessage、ActionButton、ActionBar。[components.js](../tv/pda_wms_builder_tv01/static/src/js/components.js)
- **TV-01 服务端 Action Registry / Executor** 已使用受控 key 找到 ORM model.method，限定 args、kwargs、record IDs、权限组、模型 ACL、结果 JSON 可序列化和大小限制；页面不能传任意模型或方法。[action_registry.py](../tv/pda_wms_builder_tv01/models/action_registry.py)
- **TV-02 插件 Registry** 已有 Condition、Validator、Local/ORM Action、Merge Strategy、Barcode Parser 和 ProductTrackingInput / PlanFactBoard / OperationSummary。[wms_plugins.js](../tv/pda_wms_builder_tv02/static/src/js/wms_plugins.js) · [wms_components.js](../tv/pda_wms_builder_tv02/static/src/js/wms_components.js)
- **TV-02 自定义 JS** 已验证输入/参数/上下文 JSON 化、Worker 执行、超时终止、异常恢复、无 DOM/Odoo/Runtime 引用及 CSP 网络拒绝。它不是浏览器进程级隔离，当前报告限定管理员审核的可信脚本。[sandbox](../tv/pda_wms_builder_tv02/static/src/js/custom_js_sandbox.js) · [补充报告安全边界](../tv/docs/tv02_supplementary_validation_report.md)
- **TV-03** 已验证真实业务模型集成及货主配置/Parser 的部分能力；最终报告明确真实业务锁/恢复 E2E 部分通过，Hoot 页面没有测试列表结果，不能描述为所有验收全部通过。[TV-03报告](../tv/docs/tv03_technical_validation_report.md)

TV-01 浏览器 Runtime 冒烟和 TV-02 组件/插件能力的已验证结论来自既有报告，不在本轮复测。[TV-01报告](../tv/docs/tv01_technical_validation_report.md) · [TV-02报告](../tv/docs/tv02_supplementary_validation_report.md)

### 5.2 当前缺口（有源码依据）

1. **Registry 元数据不统一。** 基础组件注册只有名称和组件类；WMS 插件有局部 label/parameters metadata；服务端 ORM Action 有 schema 与权限数据，但未形成一个能供 Designer 检索的组件/插件/API 描述端点。因此新增组件注册后，不能仅凭现有机制就自动生成完整属性面板。
2. **Schema 校验与迁移未建立为正式 Page Definition 版本契约。** Runtime 校验 page 及 components 数组存在，但源码中没有完整的 JSON Schema 校验、兼容矩阵和自动迁移流程。SRS 应要求草稿保存和运行前校验；具体 Schema 版本和升级器留给 TDD。
3. **属性编辑器自动生成尚未实现。** 现有组件 props 可由 JSON 传入，但没有 Schema Form 自动编辑规则；没有组件的默认值、字段类型、选项、可见条件、只读/必填规则与属性控件的统一元数据。
4. **事件设计器尚未实现。** JSON 可写事件、Validator、calls、routes、assign、message、navigate；没有视觉事件编辑、选择已登记 Action、编辑参数绑定或展示结果映射的界面。
5. **UI 级撤销/重做及页面结构树未实现。** 后台 CRUD/JSON 存储能力不能替代设计编辑状态、Undo/Redo、节点树、嵌套插入/复制/删除及变更记录。
6. **Application / Page 发布治理不完整。** TV 页面读取和验证配置，已有货主项目可选择具体 JSON 页面；尚不等于拥有正式 App/Menu/Page 管理、草稿发布、环境晋级、版本比较、回滚与兼容检查完整产品能力。
7. **脚本安全不能扩大承诺。** TV02 仅证明受控沙箱与管理员审核脚本边界；Designer 需求不能允许普通业务用户任意执行 JS，不能以 Worker 等同恶意代码防护。

## 6. 复用建议分类

| 分类 | 来源 | 结论 |
|---|---|---|
| 可直接复用的现有 BeeSmart 代码 | TV-01 Runtime、Components、ORM Action Executor；TV-02 WMS components/plugins；TV-03 Parser/业务适配 addon | Designer 应消费它们而不是复制一套 Runtime。对已冻结 Runtime 的改动要遵循 TV 变更治理；本研究没有修改代码。 |
| 可能直接复用但需许可证核准 | eh_board 的 OWL Registry/布局历史实现 | Manifest 为 OPL-1；默认只复用设计思想。若授权允许代码复用，再审查依赖、接口和模块边界。 |
| 可改造为 OWL 的代码/模型 | AMIS 插件元数据、Form Create 的组件树和属性面板、Epage 的 Widget Schema / Renderer 分离 | 只把概念和配置字段映射成 BeeSmart 统一契约；不是复制 React/Vue 代码。 |
| 仅借鉴交互模式 | AMIS Schema Form/事件动作编辑、Form Create 移动预览、Epage 组件树、eh_board 可撤销布局快照 | 页面画布、树、属性栏、预览、JSON 校验可以据此设计。 |
| 不采用 | 任意坐标看板画布、React/Vue Runtime、浏览器内 unrestricted new Function、把普通页面事件升级成 BPM、以客户端验证替代 ORM 校验 | 与 PDA 流式操作、安全边界和既定 Odoo/OWL 路线不匹配。 |

## 7. 推荐的轻量 PDA Page Designer 方向

### 7.1 页面布局模型

采用明确的纵向页面分区：

```mermaid
flowchart TB
    H[固定 Page Header] --> C[可滚动 Content 区]
    C --> S[组件节点 / 有限嵌套容器]
    S --> F[固定 Action Bar]
```

- 设计器桌面端使用组件面板、手机比例画布、属性/事件配置面板和可折叠结构树；窄屏仅用于预览，不假定能在手持终端上设计。
- 组件可插入 Header、Content 或 Action Bar 的受控区域。Content 默认纵向排序；容器只允许可预测的分组/列表嵌套。无需首期支持任意 x/y/w/h、像素定位和复杂 CSS 布局。
- 画布渲染现有 OWL Runtime 的预览模式，设计器选择节点/显示占位提示；需要禁用真实 ORM 写入，测试动作走明确的预览 Mock 或只读 Action 环境。
- 固定底部按钮区、扫描输入区、作业摘要和记录卡片应以现有 Runtime 组件/复合组件呈现；组件使用区声明避免误把底部按钮拖入滚动区域。
- 操作包括拖入、插入、排序、复制、删除、树选中、撤销、重做、桌面/手持预览和 JSON 导入/导出。撤销先覆盖单次编辑会话，持久历史/发布回滚另行定义。

| 页面模板 | 建议提供的 JSON 起始结构 | PDA 体验要点 |
|---|---|---|
| Home Page | 仓库/用户上下文、作业入口卡片、连接/同步状态信息区 | 卡片是可配置导航入口；卡片网格只用于首页，不推导出 Operation Page 也用自由网格。 |
| List Page | 页面头、搜索/筛选区、记录卡片列表、分页/加载状态、底部动作 | 适配订单队列和作业记录；列表数据和选择动作来自注册 ORM Action。 |
| Operation Page | 作业上下文、统一 Scan Input、当前对象/明细卡片、状态提示、固定 Action Bar | 扫码输入保持可聚焦；底部确认持续可见；忙碌/异常不丢失上下文。 |
| Form Page | 纵向录入字段、校验/提示、只读业务摘要、固定确认/取消栏 | 适配 Lot、SN、数量等补充录入和确认；tracking 联动由复合组件 metadata 驱动。 |

这些是可评审的起始模板建议，不是本阶段已存在的产品页面。模板应存为 JSON Blueprint，由同一个 OWL Runtime 解释；其中的导航、扫码、记录列表和操作按钮依旧来自 Registry 组件，业务事务依旧由 ORM Action 完成。

### 7.2 单一插件描述契约

建议为既有 Registry 扩展一个共用描述约定。Registry 的运行对象依旧是 OWL Component / plugin handler；metadata 可由注册对象静态提供，也可通过统一服务端合并清单暴露；不要创建 Designer 专属组件表或另一套不兼容页面 Schema。

建议描述字段：

| 字段 | 作用 |
|---|---|
| key、label、category、icon、description | 组件面板发现、分类及帮助 |
| version、schemaVersion、minRuntimeVersion | 版本和兼容性 |
| defaults | 新建节点初值 |
| properties | 类型、必填、选项、范围、绑定能力、编辑器类型及动态可见性 |
| events | 事件名、参数 Schema、是否异步、是否可扫码触发 |
| inputs / outputs | 组件状态读写及数据输出边界 |
| children / regions | 是否为容器、可接受子组件和允许的布局区域 |
| capabilities | 是否需要焦点、是否需要底部固定区、是否只读预览 |
| permission / module | 插件所属 addon 和使用条件；服务端权限最终仍由 ORM/ACL 决定 |

组件、Validator、Condition、Action、Merge Strategy、Parser 都沿用 TV 的 Registry key 和 handler 入口，metadata 只补足 Designer 消费能力。服务端 Action 清单只返回当前用户有权看到/调用的登记动作；Action Executor 继续执行最终权限校验。

### 7.3 JSON 和事件编辑

- Schema 延续 TV 已有 page/components/variables/binding/events/calls/routes/assign 表达。为页面、组件和动作增加稳定 UUID、schemaVersion 和插件版本引用；实施方案由 TDD 决定。
- UI 属性绑定优先使用已有路径引用，条件优先使用 Registry Condition；保留 JSON 高级编辑但必须校验未知组件、属性、动作、事件和参数。
- 事件编辑器生成有限、可读的流程：触发事件 → 前置条件 → Validator → 顺序 Action → 条件 Route → 返回值赋值/消息 → 导航/焦点。它是单事件局部流程，不提供并行分支 BPM、定时器、补偿事务编辑器。
- Action 选项来自 Action Registry 元数据，参数编辑按 argument_schema 生成输入框与绑定入口。ORM Action 仍使用受控 key，不由 JSON 任意传 model.method。
- 自定义 JS 使用已审核脚本引用，Designer 仅选择/查看允许范围的版本并提供无副作用测试工具。脚本不直接调用 Odoo ORM；数据写入走已注册 ORM Action。

### 7.4 保存和版本

本次研究支持把“页面草稿编辑/导出”和“发布版本管理”拆分。建议先完成单页面草稿的校验、保存、预览、复制和导入导出；SRS 由业务方确定应用、项目、仓库、货主的绑定和授权边界。正式发布前必须有 schema/plugin/runtime 兼容检查。多环境晋级、回滚审计、并行编辑锁及差异审阅留待需求评审和 TDD，不从参考项目功能自动纳入。

## 8. 当前未验证事项与限制

- 没有安装依赖或运行外部项目，所以没有评价其运行时性能、最新版构建结果或浏览器兼容性；本报告根据固定 Commit 的实现源码判断。
- 外部开源分支会变化，引用的 package version 是研究检出时源码 metadata，不等于对 npm 当前 latest 的承诺。
- AMIS Editor 子包许可证与仓库根许可证不一致，必须在具体发行方式下单独核实。
- eh_board OPL-1 下的代码复用权限尚未授权或审核，本报告只给出架构借鉴结论。
- Designer 的目标用户、编辑权限、不同项目的配置隔离、发布批准人、生产回滚策略以及跨版本升级责任需 BeeSmart 业务方确认。
- 现有 TV-03 的部分锁恢复和前端自动测试状态仍须以 TV-03 最终报告为准；本研究不把源码研究视为补测，也不重验其 Runtime 可行性。

## 9. 关键源码索引

| 主题 | 本地源码 | 外部固定版本来源 |
|---|---|---|
| eh_board Registry / OWL Item / Grid | addons/eh_board/static/src/registry.js、board_item.js、grid.js | [registry.js](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/registry.js) · [grid.js](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/grid.js) |
| eh_board 布局历史 / 便携导入 | addons/eh_board/models/eh_board_dashboard.py、eh_board_layout_version.py、eh_board_portable.py | [dashboard.py](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_dashboard.py) · [portable.py](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_portable.py) |
| AMIS 插件/属性/Schema | references/open_source/amis/packages/amis-editor-core/src/plugin.ts、manager.ts、amis-editor/src/plugin/Button.tsx | [plugin.ts](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts) · [Button.tsx](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor/src/plugin/Button.tsx) |
| AMIS DataScope / Actions / JS | references/open_source/amis/packages/amis-core/src/utils、actions、formula.ts | [DataScope.ts](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/DataScope.ts) · [Action.ts](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/Action.ts) · [formula.ts](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/formula.ts) |
| Form Create Designer | references/open_source/form-create-designer/packages/vant/src/components | [FcDesigner.vue](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue) · [FnEditor.vue](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FnEditor.vue) |
| Form Create Core | references/open_source/form-create/packages/core/src/handler | [effect.js](https://github.com/xaboy/form-create/blob/ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5/packages/core/src/handler/effect.js) · [context.js](https://github.com/xaboy/form-create/blob/ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5/packages/core/src/handler/context.js) |
| Epage Designer / Core / Vant | references/open_source/epage/src、epage-core/src、epage-vant/src | [Epage.js](https://github.com/didi/epage/blob/0c9dc523a6ff35c50f1deb81111524bea3467725/src/Epage.js) · [BaseSchema.js](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/schema/BaseSchema.js) · [mobile item.vue](https://github.com/epage-team/epage-vant/blob/dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80/src/entry/item.vue) |
| TV 现有实现 | tv/pda_wms_builder_tv01、tv/pda_wms_builder_tv02、tv/pda_wms_builder_tv03_extension | [TV-01报告](../tv/docs/tv01_technical_validation_report.md) · [TV-02补充报告](../tv/docs/tv02_supplementary_validation_report.md) · [TV-03报告](../tv/docs/tv03_technical_validation_report.md) |
