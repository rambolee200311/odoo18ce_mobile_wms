# BeeSmart PDA Builder 技术设计文档（TDD）v1.0

| 属性 | 内容 |
|---|---|
| 状态 | 草案，待评审 |
| 版本 | 1.0 |
| 日期 | 2026-12-30 |
| 需求基线 | 冻结的 SRS v1.1 |
| 配套文档 | Technical Decision Log v1.0、Design Traceability v1.0 |
| 平台 | Odoo 18 CE / OWL |

本文将冻结需求落实为技术方案，不改变 SRS 范围。标记“TV 已验证”只表示 TV 报告覆盖的场景；“现有源码”表示仓库中存在相关实现；“新增”表示正式产品仍需开发；“TDD 建议”表示本轮设计提议，不表示已实现。

## 1. 目标与边界

目标是以一个业务无关 OWL Runtime 运行不同 Application 和 WMS 页面；Designer 与 Runtime 使用唯一 Page Definition JSON；Registry 元数据驱动扩展发现与配置；ORM Method 保留业务权限、状态、事实写入及库存事务；Application 配置可独立发布和回滚，同时保护活跃作业。

坚持“能抽象的组件化，能配置的配置化，难以抽象的 JS 化，业务事务 ORM 化”。不建设 BPM、离线写入、统一 Plan/Fact 数据表、不可信脚本执行平台、自由坐标画布、AMIS/Vue/React Runtime 或多版本 addon 代码 Runtime。

## 2. 技术依据与资产状态

### 2.1 TV 原型

| 资产 | 已验证事实 | 尚缺能力 |
|---|---|---|
| TV-01 runtime.js、components.js、actions.js、barcode_runtime_base.js | OWL 根据 JSON 递归渲染组件；提供 app/page/context/state/event/result；配置事件、有序动作、条件、返回值赋值、消息、导航、扫码排队和焦点。浏览器基础冒烟四项通过，后端 9 项通过。 | 正式 Designer、稳定 JSON Schema、完整元数据驱动属性编辑、Application 生命周期、真实设备。 |
| TV-01 action_registry.py | DB action key 解析 Model/Method；配置调用方式、参数 schema、权限组、record IDs、结果限制；客户端不能选择任意 Model/Method。 | 正式 Action 管理 UI、引用视图、结果 Schema、正式配置版本绑定。 |
| TV-02 operation.py、wms_plugins.js、wms_components.js、custom_js_sandbox.js | 嵌套作用域、tracking、Plan/Fact、校验器/条件/本地动作/Parser/Merge、实验 Fact/锁和扩展 addon；后端 22 方法、Hoot 7/7。Worker 仅限受审可信脚本，非进程级安全沙箱。 | 可视 Designer；真实业务锁完整 E2E、实体设备未覆盖。 |
| TV-03 wms_integration.py、page_loader.py、JSON 配置 | Runtime 冻结下连接真实 WorldDepot 入库、stock.picking/stock.move.line、确认、托盘、双货主及标签差异；后端 27 方法通过并有浏览器业务证据。 | 真实出库、多步节点、真实业务锁恢复、Fact 删除浏览器验收、TV-03 Hoot 结果及实体设备。 |

证据详见 [TV-01](../../tv/docs/tv01_technical_validation_report.md)、[TV-02](../../tv/docs/tv02_technical_validation_report.md)、[TV-02 补充](../../tv/docs/tv02_supplementary_validation_report.md)、[TV-03](../../tv/docs/tv03_technical_validation_report.md)。TV 原型不等同正式产品通过验收。

### 2.2 开源及现有 WMS 依据

开源研究建议借鉴 AMIS 元数据和有序动作、Form Create 组件面板/树/属性面板、Epage Schema 与 Renderer 分离思想；用 OWL 重新实现，不引入其 Runtime。eh_board 仅作架构参考，OPL-1 代码未经许可审核不得复制。详细版本、源码路径、许可证和成本见 [开源研究报告](../BeeSmart_PDA_Builder_Open_Source_Research_v1.0.md)。

现有 WMS/PDA 源码中可检查 wd_barcode_lite_core 的 BaseBarcodePage、扫描服务和业务 ORM Method，但其 manifest 依赖 stock_barcode。Builder Runtime 本身不依赖 stock_barcode；如果独立业务 addon 自身声明该依赖，则按业务模块依赖关系处理。不得把旧页面基类或 XML 页面当成共享 Runtime。

TV-03 的 WorldDepot 真实入库主单模型是 world.depot.inbound.order；Fact 核对涉及 stock.picking、stock.move.line。SRS 的 inbound.order / stock.picking 是典型 Plan/Fact 业务适配示例，不代表所有 WMS 使用相同模型。

### 2.3 源码索引与复用边界

| 源码 | 类/方法 | 实际作用与本设计使用方式 |
|---|---|---|
| tv/pda_wms_builder_tv01/static/src/js/runtime.js | PdaRuntime：loadPage、resolvePath/Value、writePath、handleScan、executeEvent、executeCalls、runValidators | TV Runtime 的通用渲染/变量/事件原型；正式 Designer/Runtime 复用统一协议思想及已验证行为，不直接声称已有正式版本化配置。 |
| tv/pda_wms_builder_tv01/static/src/js/components.js | RuntimeWidget；PageHeader、ScanInput、TextInput、NumberInput、RecordCardList、StatusMessage、ActionButton、ActionBar | OWL Registry 动态组件和基础交互原型；新增正式元数据编辑机制。 |
| tv/pda_wms_builder_tv01/models/action_registry.py | PdaRuntimeAction；PdaRuntimeExecutor.execute_action | DB Action key、Model/Method、call_mode、ACL、参数验证与安全结果限制的原型；正式产品扩展后台管理/引用/版本 UI。 |
| tv/pda_wms_builder_tv02/static/src/js/wms_plugins.js | Condition、Validator、Merge、Action、Barcode Parser 注册 | 插件可插拔和参数元数据范例；正式产品还需统一 server/client metadata contract。 |
| tv/pda_wms_builder_tv02/models/operation.py | PdaTv02Operation.action_resolve_barcode、action_capture_fact、action_capture_batch_serials、action_update_fact、action_delete_fact、action_validate、action_force_unlock | TV 实验作业模型上的业务/锁行为范例，只用于了解约束，不作为生产 WMS 模型或统一 Fact 模型。 |
| tv/pda_wms_builder_tv02/static/src/js/custom_js_sandbox.js | runDatabaseScript | 受控 JSON 输入、Worker/CSP、异常与 timeout 的原型；其威胁边界仍是受审可信脚本。 |
| tv/pda_wms_builder_tv03_extension/models/wms_integration.py | Tv03WmsIntegration.action_open_inbound、action_get_inbound_snapshot、action_process_inbound_scan、action_save_inbound_fact、action_capture_serial_batch、action_update/delete_inbound_fact、action_bind_inbound_product_to_package、action_validate_inbound | 真实 WorldDepot/库存集成适配及浏览器验证来源；属于实验 integration addon，不自动成为正式业务通用接口。 |
| addons/wd_barcode_lite_core/static/src/js/base_barcode_page.js | BaseBarcodePage 的扫码监听、_focusBarcodeInput、showMessage、定时器清理 | 旧 OWL 扫码页面的焦点/消息处理参考；不复用旧页面专属状态机。 |
| addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py | StockBarcodeLiteScanService.process_incoming_scan_barcode、build_scan_result、get_next_scan_step、location/package/product 解析方法 | 现有入库扫码服务的输入/返回/next_step 及仓储对象流程参考；直接调用前按 Model 方法、权限、stock_barcode 依赖和业务语义重新核验。 |
| addons/worlddepot/models/inbound_order.py、inbound_order_create_piking.py、my_stock.py | world.depot.inbound.order.action_confirm、action_create_stock_picking、stock.picking.button_validate override | 源码链路为入库订单确认 → 创建 picking/move/move line/package → 检查数量后走标准 Validate；订单确认不是库存过账。TV-03 对真实链路有集成证据。 |
| addons/worlddepot/models/outbound_order.py、outbound_order_status.py | world.depot.outbound.order.action_confirm/action_cancel/action_unconfirm；status methods 如 action_set_status_to_confirmed、action_set_status_to_pick_finished | 订单状态和部分同步动作存在。文件中带 _old 后缀的 picking 方法不能仅凭存在就作为现行 Builder 接口。当前 TDD 不声称完整 outbound 生成/拣选/复核/离仓链路已确认；AT-09 前需核查可执行调用链及库存节点。 |
| addons/worlddepot/models/transfer_order_create_picking.py | transfer order action_create_stock_picking | 内部移位模型有独立业务创建接口；按实际模型权限、调用链和确认状态配置，不归 Runtime 固定。 |

实验 addon 中的 PdaTv02Operation/Tv03WmsIntegration 不替代对应真实业务对象。实际生产接入的 Plan/Fact 和 Method 以目标业务 addon 源码为准。

## 3. 总体架构与逻辑模块

~~~mermaid
flowchart TB
  AB[Application Builder] --> MB[Menu Builder]
  MB --> PB[Page Builder + JSON 编辑器]
  PB --> JD[唯一 Page Definition JSON]
  JD --> DES[OWL Designer / 预览]
  JD --> RT[共享 OWL Runtime]
  DES --> META[组件 / 插件 / Action 元数据目录]
  RT --> CR[OWL Component Registry]
  RT --> PR[Plugin Registry]
  RT --> SVC[受权 Runtime Service]
  SVC --> EX[ORM Action Executor]
  EX --> ORM[现有业务 Method / 窄 Adapter]
  ORM --> DB[(真实 Odoo 业务数据)]
  AM[ORM Action 管理] --> EX
  JS[受审内嵌 JS / Library] --> RT
~~~

建议逻辑模块：

| 模块 | 职责与依赖 |
|---|---|
| PDA Builder Core | Application、版本、Menu、Page、权限、发布/回滚、引用检查、审计和服务端配置 Service；不依赖具体 WMS 或 stock_barcode。 |
| PDA Builder Web | OWL Runtime、Designer、共享协议与 Schema validator、三种预览、客户端 Registry。 |
| PDA Builder WMS Components | tracking、作业摘要、Plan/Fact、明细编辑、托盘内容等复合组件和辅助插件；不得拥有库存事务。 |
| Integration addon | 仅在需要时提供具体 WMS 适配 Method、扩展组件或 Parser；依赖真实业务 addon，不反向污染 Core。 |
| 现有 WMS addon | 权限、单据、库存规则及事务的唯一业务责任方。 |

此为逻辑拆分建议，不要求为了边界重构现有业务模块。物理 addon 清单和实施顺序留给 Implementation Plan。新增组件/插件通过独立 addon 注册，不改 Runtime/Designer 核心。

## 4. Odoo 数据模型建议

下列为逻辑模型，需在实现前核验 Odoo 18 字段与当前 addon 依赖。配置模型不是业务 Plan/Fact 表。

| 模型 | 关键数据 | 约束/用途 |
|---|---|---|
| Application | stable_key、名称/图标、owner、公司/项目/仓库/用户/组范围、active、draft_version、published_version。 | 服务端按当前用户过滤；稳定 key 唯一。 |
| Application Version | app、version_no、state、JSON snapshot、protocol_version、依赖清单、checksum、前序版本、作者/发布时间。 | 发布快照不可变；配置回滚只改发布指针。 |
| Menu Item | version、stable_key、parent、sequence、翻译标题/图标、target_type/key、visible condition。 | 页面或受控动作入口，不用跨库数字 ID。 |
| Page Definition | version、page_key、翻译标题、JSON、schema_version、template_key、revision。 | 唯一 Designer/Runtime 定义。 |
| Extension Descriptor | 来自 addon Registry 的只读 key/kind/version/metadata/compatibility/origin。 | 数据库不能注入 OWL 类或任意插件代码。 |
| ORM Action Definition | key、Model、Method、call mode、ACL/组/范围、args/kwargs/record IDs schema、result schema、active、revision。 | 授权管理员可 CRUD、复制、测试和看引用；新增行无需改 Registry 源码。 |
| Script Asset / Revision | key、inline/library、code、purpose、input/output schema、revision、审核状态、timeout、hash、作者/审核人。 | 两类脚本共用授权审核和执行边界。 |
| Reference Index | source type/key/version/path、target kind/key/version。 | 供发布、停用和升级时影响分析；引用索引不是权限真相，可从 JSON 重建。 |
| Audit Event | actor、动作、对象、from/to version、环境、结果、时间、脱敏诊断信息。 | 发布/回滚、Action/JS、Validate/Cancel、强制解锁等审计。 |
| Operation Lock（条件性） | model+record、user、token hash/epoch、获取/过期/释放状态。 | 仅业务模型没有现成锁时使用；非 Fact 模型。每次写入由业务 Method 校验锁 token/epoch。 |

建议关系：Application 1:N Version；Version 1:N Menu/Page；Page JSON 引用 Components/Plugins/Actions/Scripts；这些依赖通过 key/revision 锁定，Audit 指向对象及版本。不要把 Plan、Fact 或库存行复制进配置快照。

发布版本应固定 Page/菜单、Schema 版本、Script revision 及扩展兼容范围。ORM Action 定义变更建议形成 revision 并在发布依赖中固定参数/返回契约摘要，避免运行中签名静默漂移。

## 5. 统一 Page Definition JSON

### 5.1 结构设计

协议根建议含 protocolVersion、page、variables、events、navigation、references。页面含可选 header、content、actionBar 三个受控区域。以下仅示范拟议结构，最终字段需在实现前落为可校验 Schema：

~~~json
{
  "protocolVersion": "1.0",
  "page": {
    "key": "receiving",
    "title": {"en_US": "Receive"},
    "template": "operation",
    "regions": {"header": [], "content": [], "actionBar": []}
  },
  "variables": {"initial": {"state": {"records": [], "pending": {}}}},
  "events": {},
  "navigation": {"back": "home"},
  "references": {"components": [], "plugins": [], "actions": [], "scripts": []}
}
~~~

组件节点有稳定唯一 id、type、componentVersion、props、bindings、events、children。容器/区域允许哪些节点由元数据限制。删除节点移除其子树和引用；复制后重新生成 ID。布局表达顺序、方向、网格及间距，不表达自由绝对坐标。

### 5.2 绑定和运行时变量

支持固定 JSON 值和受限引用操作符，例如 $bind、$event、$result、$condition。禁止 eval 任意字符串表达式，不允许写入 app/context。变量根严格为：

| 变量 | 用途 | 写入范围 |
|---|---|---|
| app | 当前授权应用概要 | 只读 |
| page | 当前页 key、标题和模板 | 只读 |
| context | 服务端下发的有限作业上下文 | 默认只读 |
| state | 页面显示数据、当前选择、未确认输入 | 可写白名单路径 |
| event | 当前事件 payload/request key | 每次事件替换 |
| result | 最近 Action/Parser/脚本结果 | 受控赋值 |

绑定可作用于 value、label、visible、disabled、required、readonly、placeholder、options 和组件输出。页面状态不作为已确认 Fact；确认后的事实从 ORM 重新加载。

### 5.3 结构、引用和兼容性校验

统一 validator 执行 JSON 语法与根 schema、节点 ID/属性/区域、变量读写类型、事件/action 输入输出、导航、插件和版本兼容、权限可见性等检查。可视化保存、高级 JSON 保存、导入、预览、发布及 Runtime 加载使用相同规则；服务端重复校验。未知组件/插件、不可兼容主版本或未授权 Action fail closed。迁移生成新草稿，不静默改写已发布快照。

## 6. Component/Plugin Registry 和元数据

OWL Registry 承载可执行组件/插件；服务端只读目录汇总已安装 addon 声明的元数据。客户端 Registry 与服务端目录使用相同稳定 key、版本和描述契约。Designer 的目录过滤只改善编辑体验，保存、发布、Action 执行仍在服务端校验。

元数据至少描述：key/kind/version、分组/翻译 label/description、defaultProps、属性名/类型/约束/选项/绑定类型、事件及参数、输入输出、容器子项限制、区域兼容、权限提示、文档链接和兼容 API。常见属性由元数据表单生成；特殊组件可注册自定义 OWL 属性编辑器，但仍修改同一 JSON 节点，不能进入 Designer 核心硬编码分支。

首批通用组件：PageHeader、ScanInput、TextInput、NumberInput、SelectionInput、RecordCardList、StatusMessage、ActionButton、ActionBar、Container/Section。WMS 扩展组件：ProductTrackingInput、OperationSummary、RecordEditor、PlanFactBoard、SourceTargetContext、PalletContent。复合件封装可复用 UI/校验/焦点，不负责库存事务。

Plugin Registry 支持 Validator、Condition（all/any/not 组合）、Local Action、ORM Action、Barcode Parser、Merge Strategy、Compare Strategy。插件参数/default/input/output 元数据供 Designer 自动配置。Parser 仅解析/标准化，Merge/Compare 仅作用于页面数据，业务合法性仍由 ORM Method 裁定。

## 7. Designer 与三种预览

### 7.1 Designer

桌面编辑界面采用组件面板、手机比例画布、结构树、属性/数据面板和事件面板。画布布局为固定 Header、滚动 Content、固定 Action Bar；Content 支持纵向流、横向排列、卡片网格和受限嵌套，不支持 x/y 自由定位。

支持组件添加/插入/排序/复制/删除/选择、属性/事件配置、结构树、撤销/重做、实时预览、高级 JSON。撤销栈是编辑会话状态，不等同 Application 发布历史。Home/List/Operation/Form 是初始可编辑模板，不是 Runtime 分支。

默认属性编辑器根据 metadata schema 生成；事件编辑区以有序步骤表示 Validator、Condition route、Local Action、Script、ORM Action、结果映射、状态提示、焦点和导航。脚本编辑器不提供绕过统一审核的发布入口。任何视觉操作最终写入 Page Definition JSON。

### 7.2 隔离的预览类型

| 模式 | 执行能力 | 副作用策略 |
|---|---|---|
| 纯 UI 预览 | 实际 OWL 组件、样例变量、布局/显示/输入反馈 | 不下发业务执行凭证；禁止 ORM、Validate、Cancel 及其他真实副作用。 |
| 模拟动作测试 | 同一 Runtime 事件链，动作返回值由测试者提供 Mock | 不发真实 ORM/RPC，页面显著标识模拟结果。 |
| 授权环境真实业务测试 | 使用测试环境中当前用户实际授权的 ORM Action | 由服务端 environment profile 识别；显示环境身份、保留真实权限检查，生产 Designer 预览不得触发 Validate/库存写入。 |

不能仅信任浏览器预览参数；服务端生成模式凭证和环境信息。无经授权测试环境时禁用真实测试入口。

## 8. Runtime 事件与扫码

### 8.1 事件管线

事件进入后串行执行 busy 控制、输入校验、条件、异步动作、结果映射、配置路由、消息/反馈、焦点恢复或导航。错误使用受控 message/code/correlation id，不返回 traceback。写入动作不得自动重试；需由业务 Method 支持幂等 request key。

Runtime 只处理通用事件及 state；业务状态机属于 ORM Method。按钮禁用、前端校验和 Plan/Fact 差异显示不是安全边界。

### 8.2 扫码和 scope

ScanInput 支持手输、Enter 和扫码枪键盘输入；Parser Registry 按页面配置顺序解析，未命中后按配置调用 ORM 识别方法。Runtime 不硬编码货位/托盘/产品类型，路由依据 Parser/ORM 返回数据及配置条件。

ProductTrackingInput 属于 WMS 复合组件：serial 显示 SN、数量固定 1；lot 显示 LOT 和数量；none 隐藏 LOT/SN 并显示数量。产品切换清空未确认值，保留 Fact。未知码只有在当前产品适用 tracking 上下文中才可作为 LOT/SN 候选。

当前有 dirty/unconfirmed 输入时，切换对象 guard 拒绝切换并保留当前输入；确认持久化成功或主动清除后才允许切换。切换上级对象重置下级临时上下文，不删除已确认 Fact。重入既有对象恢复业务上下文但不自动加量。LOT/数量只在确认成功后由 ORM Method 累加；重复 SN 一律拒绝。计划外 SN 仅在计划明示清单且要求一致时拒绝。多 SN Parser 可返回批量结果；重复/有效性校验及全成全败写入由一次 ORM transaction 负责。

扫码请求串行化并使用有界队列；忙碌、满队列或异常明确提示。成功、异常后恢复可用焦点；高频设备行为仍须在正式设备上验收。

## 9. ORM Action 管理与 Executor

授权管理员在 Odoo 后台创建、编辑、复制、停用、测试 ORM Action，并定义 stable key、Model、Method、调用方式、权限组/范围、参数、返回说明/Schema、限制和引用关系。新 DB Action 不要求修改 Registry 源码。

服务端拒绝私有/不存在方法、未授权组、非法 schema 和无效记录。默认不 sudo；保留 Odoo ACL、record rules 和业务 Method 自身检查。ORM Action 不应成为任意 CRUD 的逃逸通道；敏感/通用 Model Method 应受限或拒绝。Method-managed 权限必须在方法内部重新校验业务归属和状态。

页面只声明 action key、record IDs、args/kwargs 映射和返回绑定，不能声明 Model/Method。Executor 检查 App/Page/版本、Action key、环境和用户组；校验参数类型/必填/长度/深度/record IDs/超时；以当前用户 env 调用；写入由业务 Method 在 transaction 中检查锁、状态、幂等和归属；结果安全化后映射绑定并审计异常。

Get Plan、Get Fact、Save/Update/Delete Fact、Validate、Cancel、Lock/Unlock、Resume 和识别可各作为独立 Action；不强制统一接口或 Plan/Fact 持久化模型。ORM 返回描述驱动 Designer 参数表单和绑定选择。

## 10. 自定义 JS

支持事件/页面内嵌 JS 与独立 JS Library revision，两者共用权限、审核、测试、版本引用和安全策略。内嵌脚本适合短小特殊逻辑，Library 适合跨页面复用。Input、params、有限 context、output 均声明 Schema；发布配置引用已审核不可变 revision。

TV-02 已验证 opaque-origin iframe/Worker、CSP、JSON 化数据、异常捕获及超时；不能称作进程级或抗恶意代码沙箱。正式边界仅允许授权人员编写并审核发布的可信脚本。脚本无 ORM、DOM、宿主 Runtime、Odoo RPC、任意网络和 localStorage。只返回结构化结果；宿主核验允许的 state 路径和已登记 Action 后才应用。限制代码长度、payload、嵌套和时间。失败使当前动作失败，Runtime 恢复；不自动重放写入。

如果安全威胁模型要求抵抗授权脚本作者恶意行为，Worker 不满足，必须另行评审隔离执行服务/进程或禁用该类脚本；不得扩大当前安全承诺。Debug/Test 显示输入输出摘要、耗时和错误，按权限脱敏。

## 11. Plan / Fact、WMS 适配及业务边界

| 层 | 责任 | 不承担 |
|---|---|---|
| Runtime | OWL 渲染、变量、事件、局部 scope、焦点、导航、错误显示。 | WMS 对象分支、库存状态机、业务事实保存。 |
| WMS 组件/插件 | 追踪输入、摘要、明细列表、Plan/Fact 展示、解析与通用 UI 校验。 | 业务授权、真实库存写入、最终合法性。 |
| Page JSON | 配置显示、事件、调用参数、条件、绑定、Plan/Fact Action 组合。 | 任意 ORM 调用或独立业务事务。 |
| ORM Method | 权限、单据/货主归属、锁、Plan/Fact 查询和写入、Validate/Cancel、库存事务与幂等。 | Designer/页面布局。 |

Page 可独立绑定 Plan、Fact、Compare、Validate；Plan/Fact 可来自不同模型、不同粒度。Compare 可按产品聚合，亦可含 Lot/SN 维度；详情和聚合分别显示。页面刷新后重新读取数据库。Validate 的最终规则始终在 ORM Method 重验。

| 作业 | Plan | Fact | 备注 |
|---|---|---|---|
| 入库验收 | inbound.order | stock.picking | SRS 业务适配示例；TV-03 实际 WorldDepot 订单模型为 world.depot.inbound.order，并以 stock.picking/stock.move.line 核对。 |
| 托盘货物绑定 | stock.picking | 由业务 Method 重写的 stock.move.line | 页面不能直接 CRUD 库存明细；托盘/package 关系由 ORM 业务方法维护。 |

集成必须先查 addon manifest、模型字段、ACL、方法实现、调用链和事务；直接绑定可用 Method，缺接口才添加独立窄 Adapter。真实出库/多步节点、真实锁恢复等未验收项不得由入库或模拟事实代替。

## 12. Application 版本、发布、复制和回滚

建议 Draft → Validated → Published → Archived。保存草稿不影响 published pointer；发布前统一校验 JSON、依赖、Action、JS 审核、兼容和授权。发布事务内写不可变 snapshot、审计，再原子切换该 Application 的 published pointer。每个货主/应用互相隔离。

运行作业会话固定 app_version_id 和依赖签名，新发布不会覆写现有会话；旧会话恢复时需兼容检查并重新从 ORM 取已确认 Fact。应用回滚只将配置指针指向历史快照，不回滚 OWL/Plugin/Python addon 软件版本；发布/回滚不得删改活跃作业或业务事实。若旧配置依赖已不兼容扩展则安全停止并提供处理路径，不降低业务校验。

成熟 App 通过 Application 复制机制作为模板：生成独立 App/页面键，保留许可的共享扩展/Action 引用，不复制业务数据。导入导出包用稳定 key 和协议版本，不含数据库数字 ID、业务数据或凭证；导入作为草稿运行相同 validator。

多语言菜单、标题、标签、按钮、提示用翻译 key/可翻译字段；按用户语言显示，缺失回退源语言。应用选择按授权 App 数：多个则选择，恰有一个则直达。

## 13. 权限、作业锁、异常与恢复

应用/page 设计、JS 编写/审核、Action 管理、发布/回滚、主管解锁分权。客户端菜单/条件不是权限；服务端重新校验 App、公司、项目、仓库、业务记录及 Action 权限。仅返回用户可见字段，日志脱敏。发布、回滚、强制解锁、Validate/Cancel 和敏感失败可审计。

作业锁优先复用目标业务 Model 已有锁。没有可用锁时可提供独立的通用锁登记服务，以真实 model+record 为键，原子获取；token/epoch 不可猜。每个写入业务 Method 验证 owner/token/epoch。后台解锁提升 epoch，旧会话即失效。锁不是 Fact，也不能代替事务。Facts 在刷新、退出和重进后从 ORM 恢复。使用幂等 key、DB 约束和 transaction 处理重复/并发请求。

网络超时后先查服务端状态再恢复，不猜测提交结果；AccessError/旧锁终止写入，不自动重试；业务错误给出安全消息；未知配置引用 fail closed；脚本错误不污染后续 Runtime；已确认 Fact 永不依赖前端内存。

## 14. 调试与设备反馈

授权调试视图可看变量快照、事件 payload、Action key/脱敏 args、返回摘要、JS 错误和耗时。不可显示 session token、凭证和越权业务数据；调试不绕过预览模式或权限。

操作结果按 success/warning/error 配置视觉、声音及振动反馈。设备/API 不支持声音或振动时降级为视觉消息；反馈异常不改变 Action 结果。指定 PDA 型号、OS/浏览器、键盘扫码枪/相机及性能基线由 SRS NFR-009/010 的待定输入决定。

## 15. 测试策略与验收

| 测试层 | 重点 |
|---|---|
| Python 模型/服务 | ACL、参数与引用校验、Action Definition、发布/回滚原子性、版本保护、锁 epoch、transaction、幂等、审计。 |
| OWL/Hoot | 组件递归、metadata 面板、Designer/JSON roundtrip、条件联动、事件路由、焦点、错误、预览拦截、扩展发现。 |
| JSON Contract | Schema、稳定 ID、绑定合法性、compatibility、导入/发布共用 validator 和显式迁移。 |
| Integration | Action 到真实 Method、不同 Plan/Fact 结构、权限失败、返回映射、真实记录与库存核对。 |
| 浏览器 E2E | SRS AT-01..14，证明真实 Builder/Runtime/UI 行为并查询 ORM 终态。 |
| 设备测试 | 确定设备后的连续扫码、焦点、声音/振动、屏幕布局和性能。 |

必须覆盖：AT-01/02 App 隔离、模板复制、草稿/发布/回滚和同 JSON 编辑；AT-03/04 扩展发现和 ORM Action 后台治理；AT-05/06 两种作业模式、tracking、切换 guard、Fact CRUD、差异及 Validate；AT-07/08/09 标签原子写入、真实入库和多步出库；AT-10 锁/旧会话/恢复及发布中作业；AT-11/12 JS 边界与预览隔离；AT-13/14 App 选择、调试、多语言和设备反馈。需求逐条映射见配套追溯文档。

## 16. 风险与自审

| 议题 | 设计处理 |
|---|---|
| 真实出库/多步节点尚未验证 | 纳入 AT-09；必须连接真实业务方法和确认节点。 |
| 真实业务锁和恢复尚未验证 | AT-10 在真实单据验证旧 session 拒绝；不能用 TV-02 实验锁替代。 |
| TV-03 浏览器删除 Fact、Parser 自动化缺口 | 纳入产品级 E2E/OWL 自动化。 |
| 设备与响应基线 TBD | 保留 SRS NFR-009/010，评审提供目标设备后量化。 |
| JS 隔离 | 仅受审可信脚本；Worker 不对抗恶意作者。 |
| Action 配置过度开放 | 默认不 sudo，严格公开方法、组、schema、环境范围和业务 Method 校验。 |
| Action/扩展升级破坏已发布页 | 引用兼容范围和 revision，发布前检查，旧配置显式迁移。 |
| 开源许可证 | eh_board OPL-1 代码不复制，其他依赖按许可证及 NOTICE 管理。 |

自审结论：架构遵循冻结 SRS；118 条编号需求在 Design Traceability 逐项映射；新扩展可由 addon 提供、ORM Action 可由后台数据库定义增加，无需改 Runtime/Designer 核心。未引入 BPM、统一业务模型、自由画布或代码多版本 Runtime。TV 已验证与正式产品新增边界已区分。未发现必须改变冻结 SRS 才能实施的实质矛盾；NFR-009/010 仍待设备/性能输入。本文及配套文档完成后停止，待人工评审。
