# BeeSmart PDA Builder SRS 输入建议 v1.0

**日期：** 2026-12-30  
**状态：** 研究建议，供业务评审；不是正式 SRS，也没有变更已确认的业务规则。  
**依据：** [开源源码研究报告](BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md)、现有设计基线和 TV-01/02/03 交付物。

## 1. 阅读方式与已确认边界

本文将内容分成：

- **已确认基线：** 用户此前明确的产品原则及已通过 TV 证明的技术边界，可作为 SRS 前提继续保留。
- **建议纳入 SRS：** 依据开源源码和当前 TV 差距提出的需求候选项，须由业务/产品评审决定。
- **待业务确认：** 需要业务负责人作出产品决策，不能由参考开源项目替业务拍板。
- **留待 TDD：** 技术实现选择、协议字段、数据迁移、隔离和扩展机制细节。

开源项目具有某项能力不构成 BeeSmart 必须实现它的理由。推荐依据及固定版本源码锚点详见 [研究报告](BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md#4-机制横向比较) 与 [参考源码清单](../references/open_source/README.md)。

## 2. 已确认基线（从既有决策继承）

以下不是本次研究新增的产品要求：

1. 核心路线为 Odoo 18 CE、OWL、JSON 配置、自定义 JS、ORM Method。
2. Runtime 业务无关；不得以托盘为基础假设，不在 Runtime 里硬编码托盘/非托盘业务分支。
3. 组件化抽象通用交互，配置化表达可配置内容，难抽象的特殊逻辑允许 JavaScript，库存/单据事务由 ORM Method 负责。
4. 页面动作经过服务端已登记的 Action Registry/Executor；JSON 不得任意指定未授权 model.method。
5. 前端校验只改善交互，不替代 ORM 权限、记录规则、并发、库存约束和事务处理。
6. 真实仓库作业可用真实业务 Plan / Fact 模型和业务方法，不强制统一持久化模型。
7. TV-02 自定义 JS 已证实的安全范围是管理员审核的可信脚本；已有 opaque-origin iframe/Worker、CSP、超时及宿主上下文隔离验证，但不是浏览器进程级恶意代码隔离。
8. 真实仓库作业规则仍以设计基线和业务方法为准；TV-03 有未完成/部分通过项，不能因本报告改写为全部验证通过。

证据：TV-01 Action Executor/浏览器验证、[TV-02 补充验证报告](../tv/docs/tv02_supplementary_validation_report.md)、[TV-03 最终报告](../tv/docs/tv03_technical_validation_report.md) 及 [设计基线](PDA_WMS_Builder_Design_Baseline_v1.0.md)。

## 3. 建议纳入正式 SRS 的功能需求

下表编号为本输入文档的提议编号，不是已批准的 SRS 编号。优先级建议：M=第一版 Page Designer 必须，S=建议，L=后续版本候选。

### 3.1 页面 Designer 与 Runtime 共用配置

| 候选编号 | 优先级 | 建议需求 | 验收重点 | 源码依据 |
|---|---:|---|---|---|
| PD-001 | M | 系统应允许授权配置人员创建、打开、编辑、保存 PDA Page Definition 草稿，并在保存前验证 JSON 结构、组件 key、属性、绑定路径、事件、插件引用和 Action 参数。 | 非法/未知项显示可定位的错误；有效配置可由现有 OWL Runtime 预览。 | AMIS Editor 从 schema value 更新 Store、通过 onChange 交给宿主；Designer Schema/Renderer 分离。[Editor.tsx](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/component/Editor.tsx#L180-L243)；TV Runtime 读取 page definition。[runtime.js](../tv/pda_wms_builder_tv01/static/src/js/runtime.js) |
| PD-002 | M | Designer 与 Runtime 必须消费同一份 Page Definition 协议和同一套 Component/Plugin/Action Registry key；不允许 Designer 保存一种结构、上线 Runtime 另行转换为另一套业务协议。 | 对同一 JSON，Designer 预览和 PDA Runtime 渲染组件、变量、事件及条件一致。 | AMIS Renderer Plugin 通过 rendererName 关联 schema 和编辑器插件；Epage 通过同一个 widget Schema 连接 Designer/Renderer。[AMIS BasePlugin](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L1114-L1168)；[Epage BaseSchema](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/schema/BaseSchema.js#L15-L60) |
| PD-003 | M | 页面布局应支持固定页面头部、滚动内容区域和固定底部操作区；内容区域支持纵向排序和受控的有限嵌套，不要求任意坐标定位。 | 改动屏幕宽高时不遮住输入或确认按钮；滚动内容时底部 Action Bar 保持可操作；组件顺序可调整。 | Form Create 表单流画布与移动预览；Epage 递归 widget；eh_board 网格用于 dashboard，不适合 PDA。[Form Create canvas](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue#L134-L167)；[Epage item](https://github.com/epage-team/epage-vant/blob/dc1a4d17a9ce327f6ffd9ecd4d9958a78006de80/src/entry/item.vue) |
| PD-004 | M | Designer 应提供组件目录、页面结构树、手机比例画布、属性面板和配置/事件编辑入口；用户可选择节点、插入、排序、复制和删除节点。 | 从结构树可定位同一节点；拖放和树操作更新同一 JSON 节点；禁止把固定栏组件放进不支持区域。 | Form Create Designer 的 palette/tree/canvas 和节点工具；Epage 的 Widget Registry 与 Setting。[FcDesigner](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue#L53-L130)；[Epage StoreConf](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/store/StoreConf.js#L15-L102) |
| PD-005 | S | Designer 应支持当前页面编辑会话撤销、重做、即时预览、JSON 查看/导入/导出；导入配置必须经过相同验证。 | 撤销/重做可以恢复页面树和属性；预览的最终 JSON 与保存 JSON 一致。 | AMIS Editor undo/redo/save/preview 回调；Form Create JSON Preview。[AMIS Editor](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/component/Editor.tsx#L545-L580)；[FcDesigner](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue#L158-L211) |
| PD-006 | S | Designer 应提供页面组件/动作引用的兼容性校验；无法解析或已停用的 Registry key 不得静默呈现为空白组件。 | 运行前对插件缺失、版本不兼容、动作停用、属性不支持给出明确错误。 | AMIS 插件含 rendererName、$schema、schema 信息；eh_board 运行时按 registry key 解析组件。[AMIS Plugin](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L218-L249)；[eh_board resolver](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/static/src/board_item.js#L159-L162) |
| PD-007 | S | 系统可提供 Home、List、Operation、Form 四类 JSON 页面起始模板；模板是相同 Page Definition 的初始配置，不是独立业务页面实现。 | 创建模板后可在 Designer 改组件、绑定和动作；四种模板由同一 Runtime 运行；Operation 模板保留扫码焦点和固定操作栏。 | Form Create 提供表单设计和移动预览；Epage 区分 Editor 与移动 Renderer；TV 已有 ScanInput、RecordCardList、ActionBar 等组件。[Form Create Designer](https://github.com/xaboy/form-create-designer/blob/d5ef39661ee516d2e82400ecc8f679bffe1fa6a9/packages/vant/src/components/FcDesigner.vue#L134-L167)；[TV Components](../tv/pda_wms_builder_tv01/static/src/js/components.js) |

### 3.2 统一组件和插件元数据

| 候选编号 | 优先级 | 建议需求 | 验收重点 | 源码依据 |
|---|---:|---|---|---|
| PD-010 | M | 每个可在 Designer 中使用的组件/复合组件应公开唯一 key、名称、分类、说明、默认属性、属性类型与约束、事件名及事件参数、数据输入/输出、容器/区域规则和兼容版本。 | 新组件经 addon 注册并升级后，若其声明 metadata，可自动出现在 Designer 面板和属性/事件编辑器中；不新增 Runtime 核心分支。 | AMIS PluginInterface 包含 rendererName、regions、events、actions、panelControls；Epage widget 带 Schema/Setting。[AMIS Plugin fields](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L860-L908)；[Epage registration](https://github.com/epage-team/epage-core/blob/e80068593524db8b6ea1b6ee224d4c2b5a7bccf9/src/store/StoreConf.js#L55-L102) |
| PD-011 | M | Validator、Condition、Local Action、ORM Action、Merge Strategy、Barcode Parser 应沿用 TV Registry 的 key 与执行入口，并可声明 Designer 参数编辑用元数据。 | 独立 addon 增加插件后 Runtime 不改核心；参数控件、默认值和验证规则来自 metadata。 | TV-02 插件 key 与 metadata 已存在但分散在注册项；AMIS Actions 与 Editor Plugin 各有可发现定义。[TV wms_plugins.js](../tv/pda_wms_builder_tv02/static/src/js/wms_plugins.js)；[AMIS Action Registry](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/Action.ts#L162-L225) |
| PD-012 | S | 组件/插件元数据应包含默认值、参数必填/类型/选项/范围、可见条件、描述、文档、版本及废弃替代信息。 | 属性面板能依据 metadata 生成文本、数字、布尔、选择、绑定、对象等编辑控件；自定义属性编辑器可由插件声明。 | AMIS plugin 可生成 panel controls 或完整 panelBody；Form Create 组件 Rule/Config 更接近局部描述。[AMIS buildEditorPanel](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-editor-core/src/plugin.ts#L1171-L1244) |
| PD-013 | S | Designer 应通过当前用户可访问的服务端清单发现 ORM Action，并只提供已登记动作及其参数/返回描述；Executor 必须重新验证调用者权限。 | 被禁用/未授权动作不能由 JSON 绕过；参数 UI 与服务端 argument schema 一致。 | TV-01 Executor 通过受控 key 决定模型、方法、ACL 和参数限制；AMIS Action 参数从数据域映射。[TV action_registry.py](../tv/pda_wms_builder_tv01/models/action_registry.py)；[AMIS action mapping](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/Action.ts#L315-L367) |

### 3.3 变量、绑定和动态属性

| 候选编号 | 优先级 | 建议需求 | 验收重点 | 源码依据 |
|---|---:|---|---|---|
| PD-020 | M | 页面应提供明确的变量空间说明和路径绑定编辑器；绑定源应可引用 app、page、context、state、event、result 以及组件输出。 | Designer 能选择变量路径；页面 JSON 保存路径引用；Runtime 更新后所有绑定该路径的组件刷新。 | TV-01 已有六类变量与 $ref path；AMIS dataMapping / DataScope 给出数据域结构。[TV runtime bindings](../tv/pda_wms_builder_tv01/static/src/js/runtime.js)；[AMIS dataMapping](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/dataMapping.ts#L8-L99) |
| PD-021 | M | 可配置的组件属性至少应支持动态显示、隐藏、禁用、只读、必填、标题/提示文本、默认值及数据映射。条件计算应使用现有 Condition Registry 或受限表达式，不执行任意脚本。 | 三值变量切换时 UI 属性响应；条件编辑仅选择已登记的 Condition/组合条件。 | TV-01 condition supports all/any/not and registry; Form Create / Epage show reactive effects.[TV runtime](../tv/pda_wms_builder_tv01/static/src/js/runtime.js)；[Form Create effect](https://github.com/xaboy/form-create/blob/ac09bcc7e841a0dd129c5d93093a8d9fbbbc90c5/packages/core/src/handler/effect.js#L33-L104) |
| PD-022 | S | Designer 应根据字段来源标识敏感/只读数据，不允许把服务器授权状态伪装成用户可编辑变量。 | 系统上下文、Action 返回只读项与可编辑页面 state 有可识别边界。 | AMIS 有父子 DataScope；TV Executor 以 ORM 权限为最终准入。[DataScope](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/DataScope.ts#L13-L55)；[TV Executor](../tv/pda_wms_builder_tv01/models/action_registry.py) |

### 3.4 事件及动作配置

| 候选编号 | 优先级 | 建议需求 | 验收重点 | 源码依据 |
|---|---:|---|---|---|
| PD-030 | M | Designer 应允许为组件已声明事件设置 Validator、顺序动作、条件分支、参数绑定、结果赋值、提示消息、焦点变化和页面导航。 | 配置可表达 event → condition → validation → local/ORM action → result binding → message/navigation；保存后 Runtime 执行相同次序。 | TV-01 executeEvent 与 executeCalls；AMIS onEvent/actions 和有序 await 执行。[TV runtime](../tv/pda_wms_builder_tv01/static/src/js/runtime.js)；[AMIS events](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/utils/renderer-event.ts#L299-L378) |
| PD-031 | M | 异步动作执行时应显示忙碌/错误状态，并按已配置策略决定异常后是否停止后续动作；用户可见错误必须可理解且不得泄漏服务器敏感信息。 | ORM 拒绝或网络错误时状态复原、扫码输入恢复焦点，后续动作按配置停止/继续。 | AMIS runActions await action、处理错误/stop；TV Runtime finally 恢复忙碌状态和扫码焦点。[AMIS Action](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/Action.ts#L162-L225)；[TV runtime](../tv/pda_wms_builder_tv01/static/src/js/runtime.js) |
| PD-032 | S | Designer 应提供安全的事件测试/模拟数据入口，可用示例 event/result 验证数据映射与条件结果，不实际执行库存写入。 | 测试模式不会触发生产业务 Action；真实 ORM 调用须显式进入授权测试环境。 | AMIS Editor 的 preview callback 和 schema store；TV ORM Executor 是服务端入口。此项属于新需求建议，不是 AMIS/TV 已有完整沙箱预览。 |
| PD-033 | S | 事件配置界面限制流程复杂度：支持单事件有序动作、局部条件分支和明确结果赋值；首期不支持通用并行工作流、定时器、跨事件补偿事务和 BPMN。 | 用户可完成 PDA 操作编排，不出现无业务约束的工作流节点库。 | AMIS 动作数组提供局部有序编排；研究没有要求移入其整个工作流生态。 |

### 3.5 自定义 JS 治理

| 候选编号 | 优先级 | 建议需求 | 验收重点 | 源码依据 |
|---|---:|---|---|---|
| PD-040 | M | 自定义 JS 应由已审核、受权限控制的脚本记录引用；提供声明式输入/参数/输出；脚本不得直接接触 Odoo ORM、数据库事务或宿主页面对象。 | 正常、异常和超时有确定结果；脚本输出 JSON 化；写操作只能通过 Action Registry。 | AMIS CustomAction 和 Form Create FnEditor 使用 new Function；TV02 sandbox 已验证传入有限 JSON 和管理员审核可信脚本。[AMIS CustomAction](https://github.com/baidu/amis/blob/b07b9e53a69eacb5dc179b17f28fe8b7e86092c5/packages/amis-core/src/actions/CustomAction.ts#L38-L82)；[TV02安全结论](../tv/docs/tv02_supplementary_validation_report.md#6-自定义-js-隔离边界) |
| PD-041 | S | 脚本应支持参数定义、版本、审核人、状态、用途说明、输入样例/测试结果及引用关系检查；删除/停用被引用脚本时须阻止破坏已发布页面或提示影响。 | 可追溯脚本被哪些页面/事件引用；变更后可识别兼容影响。 | 源码研究发现四个参考项目的脚本编辑多依附页面/Rule，没有统一完善的脚本资产治理；此项是治理缺口建议，须经业务确认。 |
| PD-042 | M | 不得把 new Function、eval、Worker 或 opaque-origin iframe 单独描述为可运行任意恶意 JS 的安全边界。非可信脚本应禁止发布或转至独立安全执行服务设计。 | 安全需求和 UI 文案限定为审核可信脚本；进入正式发布前完成安全评审。 | AMIS、Form Create、Epage 的源码可见 Function/eval 路径；TV02 报告说明非进程级隔离。[研究报告脚本章节](BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md#35-form-create-designer轻量表单设计器)；[TV02安全边界](../tv/docs/tv02_supplementary_validation_report.md#6-自定义-js-隔离边界) |

### 3.6 应用、页面及配置生命周期

| 候选编号 | 优先级 | 建议需求 | 验收重点 | 源码依据 |
|---|---:|---|---|---|
| PD-050 | M | 应区分 PDA Application、页面定义和运行时动作授权；Page Designer 负责页面草稿，不隐含仓库/货主/项目业务授权。 | 页面绑定到 App/菜单的规则清楚；运行时根据当前业务记录与用户权限重新验证。 | AMIS Editor 把保存交给宿主；Epage 输出 schema；TV03 的真实 ORM 权限需以最终报告为准。 |
| PD-051 | S | 页面草稿应支持复制、导入导出与校验；导入时按稳定 key 重新绑定组件、插件和 Action，不依赖数据库内部 ID。 | 导入到另一项目或环境时报告缺失引用；不会静默绑定错误动作。 | eh_board portable JSON 使用 widget references 而非数据库 ID；AMEditor schema 外部保存。[eh_board portable](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_portable.py#L10-L41) |
| PD-052 | S | 发布功能如纳入本期，应定义草稿、待审核、已发布、停用状态、发布人/时间、目标范围、配置版本和回滚能力。 | 发布后仅目标 App/项目/环境加载该版本；回滚保留审计记录。 | eh_board 有布局版本快照与还原，但不等同多页面 App 发布；其他 Builder 将保存交给宿主。[eh_board layout history](https://github.com/rambolee200311/odoo18ce_dashboard/blob/f1679f5d5e857f5e1c629577264fa688b75f1926/eh_board/models/eh_board_dashboard.py#L1387-L1455) |
| PD-053 | L | 多环境晋级、多人协作锁、发布审批流和多版本差异合并可作为后续治理需求，不应先导入完整低代码平台级 Application Center。 | 业务在 SRS 阶段确认是否需要、用户角色和流程。 | 参考项目中 Page Editor 的保存/预览不证明它们自带生产发布治理；这是排期建议。 |

## 4. 建议补充或调整现有需求

| 主题 | 建议调整 | 原因及依据 |
|---|---|---|
| Component Registry | 将现有“注册 Component”补充为“运行组件 + 可选设计元数据 + 版本/兼容约束”；没有 metadata 的内部组件可运行但默认不出现在可视化组件面板。 | TV 的 registry 目前主要返回 OWL 类，AMIS/Epage/Form Create 将编辑器发现信息作为组件或插件契约一部分。 |
| Plugin Registry | 明确 Validator、Condition、Action、Parser、Merge Strategy 共享同一种 metadata 解释方式；运行接口各自不同，但 Designer 的描述字段采用共同可读模式。 | TV02 有分散元数据；AMIS 的 PluginInterface 有可消费事件、动作及面板定义。 |
| Page JSON | 增加页面与节点 stable id、Schema version、扩展 key 版本引用、未知字段策略和迁移要求。JSON 应是 Runtime 可直接消费的配置来源。 | Epage 按 key 构成稳定 Schema 树；AMIS Editor Store 管理 JSON Schema 并将变化交给宿主；当前 TV 未有完整迁移协议。 |
| 组件布局 | 用 named region + vertical order 表达 PDA Header / Content / ActionBar，不沿用 dashboard 的 x/y/w/h 网格；空间布局与组件顺序分开。 | eh_board 网格为 12 列 resize 看板；Form Create/Epage 更贴近纵向表单及嵌套。 |
| 表达式 | 把受限的 path / 条件 Registry 与自定义 JS 分开：简单变量和 Boolean 组合不用写代码；复杂无业务副作用转换才用审核 JS。 | AMIS 同时具有 dataMapping、公式与 JS；开源脚本路径使用 Function，不宜把所有逻辑都塞入 JS。 |
| Action | 确定 Action UI 只编辑已登记 Business Action 的 args/kwargs/record ids/result mapping；任何 model.method 注册由受权管理员控制，调用时服务端再校验。 | TV01 Executor 已实现受控 ORM 入口；开源 Action Registry 不能替代 BeeSmart 服务端权限。 |
| 预览 | 区分纯 UI preview 与业务动作测试。预览默认不提交库存写入，不允许误触真实 Validate；测试环境 Action 与生产 Action 分离。 | 参考 Designer 的 preview 通常是 Renderer 预览，不是仓库事务安全模拟器。 |
| 自定义组件 | 规定自定义组件属于 addon 代码交付与版本管理，不是数据库内注入 HTML/JS；部署后由 Registry 发现。 | TV02/TV03 已展示独立 addon 扩展 Registry 的方式；AMIS 动态插件仍是宿主加载 JS 类。 |
| 脚本 | 把脚本资产治理、安全审计和安全边界写入非功能/权限需求；不要仅将 JS 编辑框作为功能完成标准。 | 所研究框架均出现动态 JS 执行；TV02 也明确该能力限审核的可信脚本。 |

## 5. 不建议纳入本期 SRS 的内容

以下项目仅在有明确业务场景和授权决策后另行规划：

1. 任意像素画布、自由拖动/缩放、复杂栅格和设备独立 CSS 设计器。PDA 以持续扫码、列表滚动和底部确认作为主交互，任意定位增加测试矩阵。
2. React 或 Vue Runtime、AMIS/Form Create/Epage 的完整前端框架；会与已验证 OWL Runtime 重复。
3. 完整 BPMN/BPM 引擎、并行流程、定时器、补偿事务编排或跨单据长流程可视化设计器。
4. 普通 PDA 操作员任意写 JS、直接访问 DOM/网络/ORM 的脚本编辑器。
5. 用户任意导入第三方组件包、从数据库注入可执行组件类，或远程加载未审核前端 bundle。
6. 仅为追求功能对齐而实现 AMIS 全组件目录、表单 Designer 全部 UI 库或 Epage PC/H5 双端生成。
7. 自动发布到生产、复杂多环境 Promotion、多人实时协同和完整审批流程；业务未确认之前先只需求草稿保存/校验/预览。
8. 离线同步、冲突合并、生产配置远程热更新以及完整版本回滚，本研究不证明这些能力已被现有 TV 实现。

## 6. 待业务确认事项

1. Designer 使用者有哪些角色？业务管理员能否编辑页面，谁可以发布脚本或 ORM Action？
2. 本期对象是独立 Page Definition，还是必须交付 Application + Menu + Page 管理？App 是否按客户、项目、仓库、货主或仓库管理模式隔离？
3. PDA 页面是否允许多步骤向导和页面跳转，还是优先在一个 Operation Page 内完成作业？需要哪些标准模板：首页、List、Operation、Form 是否都属于首期？
4. 页面配置发布是否需要审批？是否必须支持版本比较和快速回滚？配置在不同测试/生产环境如何迁移？
5. 是否允许管理员编写并审核 JS？审核和发布主体是谁？对客户自行开发的 addon 插件采用何种升级/回退方式？
6. 哪些控件允许容器嵌套？Header 和 Action Bar 是否完全固定？是否允许在 Action Bar 放多个条件操作？
7. PDA 主要屏幕分辨率、横屏/竖屏、键盘枪/摄像头扫码的验收设备有哪些？是否要求 Designer 侧模拟输入法、硬件 Enter 和焦点变化？
8. 多语言、主题、自定义品牌色、无障碍/字号、暗色模式是否属于 PDA Builder 交付范围？
9. 配置变更与真实库存事务如何审计关联？是否需要保存执行时所用页面版本和 Action 定义版本？
10. TV-03 部分通过项（尤其真实业务锁/恢复及前端自动测试）应在进入正式 SRS 前补测还是作为独立后续验证条件？

## 7. 留待 TDD 决策的问题

- Registry metadata 存在 Python registry、JS module descriptor 还是服务端 RPC catalog；如何合并 addon 中的 OWL class 与 server-side Action schema。
- JSON 页面 Schema 校验采用 Odoo JSON field + 服务端 validator、自定义 JSON Schema，还是代码级 dataclass/zod；如何兼顾 OWL bundle 与 Odoo Python。
- 属性 Schema 是否采用有限 JSON Schema 子集，支持何种编辑控件/动态表达式；如何保持版本兼容和迁移。
- JSON Binding 是否继续用 TV 的 $ref path；如何引用列表迭代项、复合组件内部作用域和父级变量，如何避免任意表达式执行。
- Event Action DSL 的错误语义、事务边界、动作顺序、重试/幂等、消息展示和跳页/返回语义。
- Designer 预览如何屏蔽写类 Action、如何模拟真实数据但不调用生产库存方法。
- 自定义 JS 现有 Worker/opaque-origin sandbox 的 CSP/浏览器兼容与脚本签名、资源限制、审计事件；如果需求从可信脚本扩大到不可信作者，是否采用隔离服务而非网页沙箱。
- Undo/Redo 的命令模型及页面保存并发控制；JSON 大页面如何差量更新和避免拖拽重渲染。
- App/Menu/Page 数据模型、页面草稿发布/版本表、模板复制/导入和跨数据库 stable key 对照。
- 第三方组件如何声明 Odoo asset、版本和依赖；缺失依赖时如何阻止页面启用。
- 设计器面向平板/桌面后台使用还是必须在 PDA 端可配置；如何适配 Odoo 18 社区端 asset、权限和路由。

## 8. SRS 采纳建议顺序

1. 先确认 Section 2 的既有技术和安全边界不变。
2. 由业务方确认 Section 6 的 App/Page、角色、发布和设备范围。
3. 将 PD-001 至 PD-004、PD-010、PD-011、PD-020、PD-021、PD-030、PD-031、PD-040、PD-042 作为最小 Page Designer SRS 候选项评审。
4. 仅在业务确认之后加入 Undo/Redo、配置导入导出、版本/回滚和脚本资产治理的扩展需求。
5. 把 Section 7 的协议与实现问题交给 TDD；SRS 写可验收的用户能力和安全限制，不写未决技术实现。
6. 页面 Designer 的后续验证复用已有 Runtime 和 Registry，验收重点放在“元数据自动生成编辑能力、JSON 预览/保存一致、无 Runtime 专用分支”，不是重复证明 ORM Action 可调用。

## 9. 与研究报告和既有资料的关联

- 四套源码详细分析及各条证据：[BeeSmart PDA Builder 开源源码研究](BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md)
- 固定 Commit、package 版本和许可证：[参考源码清单](../references/open_source/README.md)
- 业务与运行时基线：[PDA WMS Builder Design Baseline](PDA_WMS_Builder_Design_Baseline_v1.0.md)
- Plan / Fact 设计：[Plan / Fact Design](PDA_WMS_Builder_Plan_Fact_Design_v1.1.md)
- TV-01 已验证范围：[TV-01 Report](../tv/docs/tv01_technical_validation_report.md)
- TV-02 组件、插件、JS 安全边界：[TV-02 Supplementary Report](../tv/docs/tv02_supplementary_validation_report.md)
- TV-03 真实业务集成状态：[TV-03 Report](../tv/docs/tv03_technical_validation_report.md)
