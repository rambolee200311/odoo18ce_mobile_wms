# BeeSmart PDA Builder 技术设计文档（TDD）v1.1

| 属性 | 内容 |
|---|---|
| 状态 | 已批准基线；按 TD-039 作权限简化补充（不变更产品范围） |
| 版本 | 1.1 |
| 日期 | 2026-12-30 |
| 需求基线 | 冻结的 SRS v1.1 |
| 配套文档 | Technical Decision Log v1.1、Design Traceability v1.1 |
| 平台 | Odoo 18 CE / OWL |

本文在 v1.0 基础上按评审意见修订；权限管理边界再由已批准 TD-035 补充：Builder 使用单一管理组，PDA Application 使用权和业务 ORM 权限保持独立。该补充不改变 SRS 需求范围与编号。标记“TV 已验证”只表示 TV 报告覆盖的场景；“现有源码”表示仓库中存在相关实现；“新增”表示正式产品仍需开发；“TDD 建议”表示设计提议，不表示已实现。保留 v1.0 作为原评审稿。

## 1. 目标与边界

目标是以一个业务无关 OWL Runtime 运行不同 Application 和 WMS 页面；Designer 与 Runtime 使用唯一 Page Definition JSON；Registry 元数据驱动扩展发现与配置；ORM Method 保留业务权限、状态、事实写入及库存事务；Application 配置可独立发布和回滚，同时保护活跃作业。

坚持“能抽象的组件化，能配置的配置化，难以抽象的 JS 化，业务事务 ORM 化”。不建设 BPM、离线写入、统一 Plan/Fact 数据表、不可信脚本执行平台、自由坐标画布、AMIS/Vue/React Runtime 或多版本 addon 代码 Runtime。

## 2. 技术依据与资产状态

### 2.1 TV 原型

| 资产 | 已验证事实 | 尚缺能力 |
|---|---|---|
| TV-01 runtime.js、components.js、actions.js、barcode_runtime_base.js | OWL 根据 JSON 递归渲染组件；提供 app/page/context/state/event/result；配置事件、有序动作、条件、返回值赋值、消息、导航、扫码排队和焦点。浏览器基础冒烟四项通过，后端 9 项通过。 | 正式 Designer、稳定 JSON Schema、完整元数据驱动属性编辑、Application 生命周期、真实设备。 |
| TV-01 action_registry.py | 当时的实验原型以 DB action key 解析 Model/Method，并包含权限组、record IDs、结果限制；客户端不能选择任意 Model/Method。权限组属于 TV 原型实现，不纳入正式 Builder 权限模型。 | 正式 Action 管理 UI、引用视图、结果 Schema、正式配置版本绑定；正式权限边界以 TD-039 为准。 |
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

此为逻辑拆分建议，不要求为了边界重构现有业务模块。Integration addon 是可选的交付方式，不是修改业务接口的唯一位置：正式开发可复用、完善或新增现有业务 addon 中归属该领域的 ORM Method，也可在独立 Integration addon 中实现必要适配。物理 addon 清单和实施顺序留给 Implementation Plan。新增组件/插件通过独立 addon 注册，不改 Runtime/Designer 核心。

## 4. Odoo 数据模型建议

下列为逻辑模型，需在实现前核验 Odoo 18 字段与当前 addon 依赖。配置模型不是业务 Plan/Fact 表。

| 模型 | 关键数据 | 约束/用途 |
|---|---|---|
| Application | stable_key、名称/图标、owner/适用范围、active、draft_definition_json、draft_revision、published_version_id。 | 单个规范草稿配置的唯一当前来源；服务端按当前用户过滤。 |
| Application Version | app、version_no、published_config_json、protocol_version、依赖版本摘要、checksum、previous_version_id、作者/发布时间。 | 每次发布保存一份不可变整应用快照；不另存版本化 Menu/Page 行副本。 |
| Menu / Page Definition | 位于 App 草稿 JSON 的菜单和页面节点，含 stable key、标题、排序、目标、区域、组件和事件。 | 作为 JSON 内部定义，不建立第二份可独立编辑的 Menu/Page 表结构。 |
| Extension Descriptor | 来自 addon Registry 的只读 key/kind/version/metadata/compatibility/origin。 | 数据库不能注入 OWL 类或任意插件代码。 |
| ORM Action Definition | key、Model、Method、可信 Method 引用、调用契约 revision、active、args/kwargs/record IDs schema、result schema。 | Builder Administrator 可 CRUD、复制、测试和看引用；Application 使用授权、Action/可信 Method 启用状态及当前 ORM 访问权每次实时检查，不冻结进 App 快照。 |
| Script Asset / Revision | key、inline/library、code、purpose、input/output schema、revision、审核状态、timeout、hash、作者/审核人。 | 两类脚本共用授权审核和执行边界。 |
| Derived Reference Index（可选缓存） | source kind/key/revision、target kind/key/revision/path。 | 从草稿 JSON 或发布快照派生，可丢弃重建；不独立编辑，不决定权限或可执行性。 |
| Audit Event | actor、动作、对象、from/to version、环境、结果、时间、脱敏诊断信息。 | 发布/回滚、Action/JS、Validate/Cancel、强制解锁等审计。 |
| Operation Lock（条件性） | model+record、user、token hash/generation、获取/释放状态。 | 仅业务模型没有现成锁时使用；非 Fact 模型。每次写入由业务 Method 校验会话代数。 |

数据关系采用单一写入来源：Application.draft_definition_json 是当前草稿的规范配置；发布成功时将该 JSON 复制一次到一个不可变 Application Version。发布快照包含 Menu 与 Page，不再同时复制成版本子表。Application 只保存草稿 revision 和当前 published_version_id，历史由 Version 记录保存。

JSON 内显式 references 是配置本身的一部分。引用索引仅是派生查询缓存：以来源配置 revision/checksum 标记；缓存缺失或 revision 不匹配时从规范 JSON 重建。保存草稿/发布时不运行双向同步，也不以索引作为发布校验事实；发布事务直接从待发布 JSON 校验引用，随后可重建索引。索引损坏可整表清空再生成，不影响 JSON、发布快照或授权。

发布快照固定页面结构、布局、Action key/调用契约 revision、脚本 revision 及扩展兼容要求；这只是配置可重复性，不冻结任何实时安全边界。每次执行仍检查当前用户的 Application 使用权、业务 ORM 访问权限、Action 与可信 Method 的 active 状态及当前安全策略。Action 定义若改变调用契约，创建新 contract revision 并执行兼容检查；旧发布配置不能绕过新的停用或权限变化。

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

统一 validator 执行 JSON 语法与根 schema、节点 ID/属性/区域、变量读写类型、事件/action 输入输出、导航、插件和版本兼容等检查。可视化保存、高级 JSON 保存、导入、预览、发布及 Runtime 加载使用相同规则；服务端重复校验。未知组件/插件、不可兼容主版本或未登记/未启用/未被当前发布页引用的 Action fail closed。迁移生成新草稿，不静默改写已发布快照。

## 6. Component/Plugin Registry 和元数据

OWL Registry 承载可执行组件/插件；服务端只读目录汇总已安装 addon 声明的元数据。客户端 Registry 与服务端目录使用相同稳定 key、版本和描述契约。Designer 的目录过滤只改善编辑体验，保存、发布、Action 执行仍在服务端校验。

元数据至少描述：key/kind/version、分组/翻译 label/description、defaultProps、属性名/类型/约束/选项/绑定类型、事件及参数、输入输出、容器子项限制、区域兼容、权限提示、文档链接和兼容 API。常见属性由元数据表单生成；特殊组件可注册自定义 OWL 属性编辑器，但仍修改同一 JSON 节点，不能进入 Designer 核心硬编码分支。

首批通用组件：PageHeader、ScanInput、TextInput、NumberInput、SelectionInput、RecordCardList、StatusMessage、ActionButton、ActionBar、Container/Section。WMS 扩展组件：ProductTrackingInput、OperationSummary、RecordEditor、PlanFactBoard、SourceTargetContext、PalletContent。复合件封装可复用 UI/校验/焦点，不负责库存事务。

Plugin Registry 支持 Validator、Condition（all/any/not 组合）、Local Action、ORM Action、Barcode Parser、Merge Strategy、Compare Strategy。插件参数/default/input/output 元数据供 Designer 自动配置。Parser 仅解析/标准化，Merge/Compare 仅作用于页面数据，业务合法性仍由 ORM Method 裁定。

### 6.1 五类典型作业模式与组件复用映射

以下类别来自 Plan / Fact Design v1.1，只用于起始模板和复用指导。模式彼此可组合，也可由新页面定义新的步骤组合；不得作为数据库枚举、Runtime 分支或独立作业引擎。

| 典型交互模式 | 作业示例 | 可复用组件组合 | 配置/业务边界 |
|---|---|---|---|
| 数据采集型 | 入库验收、出库检查、盘点 | OperationSelector、OperationSummary、UniversalScanner、ProductSelector、ProductTrackingInput、OperationDetailEditor、PlanFactBoard、OperationActionBar | 是否使用 Plan/Fact、差异能否确认由配置和业务 Method 决定；盘点可按自身规则允许差异。 |
| 货物绑定型 | 托盘货物绑定、组托 | PackageSelector、UniversalScanner、SourceTargetSelector、ProductTrackingInput、PackageContentViewer、OperationDetailEditor、PlanFactBoard | 目标托盘和来源货物关系、数量守恒及 LOT/SN 归属由业务 Method 事务处理。 |
| 空间转移型 | 上架、库内移动、跨仓移库 | LocationSelector、PackageSelector（可选）、UniversalScanner、SourceTargetSelector、OperationSummary、OperationDetailEditor、PlanFactBoard、OperationActionBar | 源/目标空间和是否有托盘由页面配置；实际库存转移和确认节点由业务 Method 处理。 |
| 货物提取型 | 拣货、拆托、报废 | LocationSelector/PackageContentViewer（按需）、ProductSelector、ProductTrackingInput、NumberInput、SourceTargetSelector、OperationDetailEditor、PlanFactBoard | 可从多个来源取货或部分数量；可选校验和最终库存/单据状态由业务 Method 决定。 |
| 交接确认型 | 出库发运 | OperationSelector、OperationSummary、UniversalScanner、RecordCardList/OperationDetailEditor、StatusMessage、OperationActionBar | 扫描交接对象、核对和离仓确认按业务节点配置；页面导航不得替代实际业务确认。 |

组件列表是复用建议，不要求每种模式都使用全部组件。具体货主可替换 Plan/Fact 和 Action，页面步骤可重排；五类模式不会增加固定产品分类。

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
| 授权环境真实业务测试 | 使用测试环境中经 Application 授权的 ORM Action | 由服务端 environment profile 识别；显示环境身份、保留当前 ORM 用户的业务权限检查，生产 Designer 预览不得触发 Validate/库存写入。 |

不能仅信任浏览器预览参数；服务端生成模式凭证和环境信息。无经授权测试环境时禁用真实测试入口。

## 8. Runtime 事件与扫码

### 8.1 事件管线

事件进入后串行执行 busy 控制、输入校验、条件、异步动作、结果映射、配置路由、消息/反馈、焦点恢复或导航。错误使用受控 message/code/correlation id，不返回 traceback。写入动作不得自动重试；需由业务 Method 支持幂等 request key。

Runtime 只处理通用事件及 state；业务状态机属于 ORM Method。按钮禁用、前端校验和 Plan/Fact 差异显示不是安全边界。

### 8.2 扫码和 scope

ScanInput 支持手输、Enter 和扫码枪键盘输入；Parser Registry 按页面配置顺序解析，未命中后按配置调用 ORM 识别方法。Runtime 不硬编码货位/托盘/产品类型，路由依据 Parser/ORM 返回数据及配置条件。

ProductTrackingInput 属于 WMS 复合组件：serial 显示 SN、数量固定 1；lot 显示 LOT 和数量；none 隐藏 LOT/SN 并显示数量。换产品也是作业对象切换，必须先通过统一 guard：存在任何未确认输入时，禁止切换并保留原输入；用户确认并成功保存，或主动清除后，才可选择新产品。切换成功后清空旧产品的暂存追踪输入，不影响任何已保存 Fact。未知码只有在当前产品适用 tracking 上下文中才可作为 LOT/SN 候选。

统一 guard 覆盖扫描到新货位、托盘、产品、批次或其他作业对象的所有事件。用户主动清除是有意的显式事件，不得因扫描另一对象而隐式丢弃 pending 值。上级切换成功后只重置其下未确认的临时上下文，不删除已确认 Fact。重入既有对象恢复业务上下文但不自动加量。LOT/数量只在确认成功后由 ORM Method 累加；重复 SN 一律拒绝。计划外 SN 仅在计划明示清单且要求一致时拒绝。多 SN Parser 可返回批量结果；重复/有效性校验及全成全败写入由一次 ORM transaction 负责。

扫码请求串行化并使用有界队列；忙碌、满队列或异常明确提示。成功、异常后恢复可用焦点；高频设备行为仍须在正式设备上验收。

## 9. ORM Action 管理与 Executor

Builder Administrator 在 Odoo 后台创建、编辑、复制、停用、测试 ORM Action，并定义 stable key、已登记可信 Method、调用方式、参数、返回说明/Schema、限制和引用关系。Action 不维护额外用户组或公司权限矩阵；新 DB Action 不要求修改 Registry 源码。

服务端拒绝未登记/已停用 Method、非法 schema 和无效记录。Runtime 先验证当前用户对 Application 的使用授权及当前 Page JSON 对该 Action 的实际引用；然后以当前操作用户的 ORM 环境调用。默认不 sudo；业务记录访问由 Odoo ACL、Record Rules 和业务 Method 自身检查。平台不另建 Action 级用户组/公司权限引擎，也不复制业务 Method 的记录权限判断。ORM Action 不应成为任意 CRUD 的逃逸通道；通用 CRUD/管理 Method 不作为可信业务入口。

页面只声明 action key、record IDs、args/kwargs 映射和返回绑定，不能声明 Model/Method。发布版本可固定 Action 调用契约 revision 和参数/返回映射，但不固定授权策略。每次调用都读取当前 Application 授权、当前 Page 实际 Action 引用、Action/trusted Method active 状态、当前 Odoo 用户权限和业务 Method 校验。Action 停用立即拒绝所有旧发布版本的后续调用；版本固定不得绕过安全停用。Executor 校验参数类型/必填/长度/深度/record IDs；以当前用户 env 调用；写入由业务 Method 在 transaction 中检查锁、状态、幂等和归属；结果安全化后映射绑定并审计异常。

Get Plan、Get Fact、Save/Update/Delete Fact、Validate、Cancel、Lock/Unlock、Resume 和识别可各作为独立 Action；不强制统一接口或 Plan/Fact 持久化模型。ORM 返回描述驱动 Designer 参数表单和绑定选择。

## 10. 自定义 JS

支持事件/页面内嵌 JS 与独立 JS Library revision，两者共用权限、审核、测试、版本引用和安全策略。内嵌脚本适合短小特殊逻辑，Library 适合跨页面复用。Input、params、有限 context、output 均声明 Schema；发布配置引用已审核不可变 revision。

TV-02 已验证 opaque-origin iframe/Worker、CSP、JSON 化数据、异常捕获及超时；不能称作进程级或抗恶意代码沙箱。Builder Administrator 可统一创建、审核并发布可信脚本，不为作者和审核者分别建设 Builder 角色。脚本无 ORM、DOM、宿主 Runtime、Odoo RPC、任意网络和 localStorage。只返回结构化结果；宿主核验允许的 state 路径和已登记 Action 后才应用。限制代码长度、payload、嵌套和时间。失败使当前动作失败，Runtime 恢复；不自动重放写入。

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

集成必须先查 addon manifest、模型字段、ACL、方法实现、调用链和事务；直接绑定可用 Method。若真实业务入口缺失或不适配，可在最合适的现有业务模块中完善/新增 Method，或在独立 Integration addon 中新增窄 Adapter，按业务所有权及依赖决定放置位置。Runtime 核心保持业务无关不限制对业务模块的必要修改。真实出库/多步节点、真实锁恢复等未验收项不得由入库或模拟事实代替。

## 12. Application 版本、发布、复制和回滚

建议 Draft → Validated → Published → Archived。单个 Application 的 draft_definition_json 是唯一草稿来源；保存仅更新此 JSON 和 revision。发布前从该草稿直接校验结构、依赖、Action 契约、JS 审核和扩展兼容；事务内保存一份不可变整应用 JSON snapshot，写审计，再原子切换该 Application 的 published pointer。Published snapshot 包含全部菜单和页面，不额外复制 Menu/Page 表。引用索引从草稿/快照计算，是可重建查询缓存；不参与双向同步、不能成为授权/发布真相。每个货主/应用互相隔离。

运行作业会话固定 app_version_id 和调用契约/扩展依赖签名，新发布不会覆写现有会话；每次请求仍按当前用户重新检查 Application 使用授权、业务对象 ORM 权限、Action 引用和安全停用状态。已撤销的用户/Application 使用权或 Action 停用立即生效，即使作业会话仍引用旧配置版本。业务方法依据当前 ORM 用户重新检查记录和业务规则。旧会话恢复时需兼容检查并重新从 ORM 取已确认 Fact。应用回滚只将配置指针指向历史快照，不回滚 OWL/Plugin/Python addon 软件版本；发布/回滚不得删改活跃作业或业务事实。若旧配置依赖已不兼容扩展则安全停止并提供处理路径，不降低业务校验。

成熟 App 通过 Application 复制机制作为模板：生成独立 App/页面键，保留许可的共享扩展/Action 引用，不复制业务数据。导入导出包用稳定 key 和协议版本，不含数据库数字 ID、业务数据或凭证；导入作为草稿运行相同 validator。

多语言菜单、标题、标签、按钮、提示用翻译 key/可翻译字段；按用户语言显示，缺失回退源语言。应用选择按授权 App 数：多个则选择，恰有一个则直达。

## 13. 权限、作业锁、异常与恢复

Builder 管理统一使用一个可信 `PDA Builder Administrator` Odoo 组，覆盖 Application/Menu/Page、可配置扩展元数据、ORM Action、JS Library、审核和发布。该组只控制 Builder 工作台，不自动授予 Runtime Application 使用权。PDA 用户仍须获当前 Application 授权；访问真实业务记录由当前 Odoo ORM ACL、Record Rules 和业务 Method 负责。平台不按组件或 Action 再拆 Builder 角色，不建立 Action 级用户组/公司权限矩阵。客户端菜单/条件不是权限；Executor 只接受已登记且被当前发布 Page 实际引用的 Action，并在当前用户 ORM 环境执行。App 版本和 Action 调用契约 revision 不缓存或冻结授权。Application 使用权、业务 ACL/Record Rules、Method 约束及 Action 停用实时生效。仅返回用户可见字段，日志脱敏。发布、回滚、强制解锁、Validate/Cancel 和敏感失败可审计。

### 13.1 作业锁生命周期

优先调用真实业务模型已有的互斥机制。没有可用机制时，才采用通用锁索引；锁键为真实业务资源的 model + record ID，不引入统一作业事实模型。锁操作使用数据库事务和行锁/唯一约束保证原子竞争；锁记录保留 owner、token hash、generation、operation 状态和时间。

| 生命周期事件 | 服务端处理 | 会话/事实结果 |
|---|---|---|
| Enter / Acquire | 先检查当前用户/App/单据访问；原子争锁并校验单据状态；创建 active generation 和随机 session token，仅将 token 返回当前授权会话。 | 第二个用户取得锁失败；已保存 Fact 不改动。 |
| 每个写请求 | 在业务 Method transaction 中锁定目标 operation/lock 行；重验当前用户授权、资源归属、锁 owner、token generation、单据状态和幂等 request key 后才改 Fact。 | 过期/被撤销 token 不得写入；校验和事实写入在同一事务。 |
| 正常 Exit | 客户端先等待当前动作结束；服务器再次校验 token 并原子释放锁。页面卸载事件仅作尽力调用，不能作为唯一释放机制。 | 已保存 Fact 保留；退出成功后其他授权人可进入。 |
| 异常断开/浏览器崩溃 | 不因客户端消失自动释放锁；锁保持可恢复，避免请求提交结果未知时被另一用户并行接管。 | 同一用户重新认证后可走 Resume；无法恢复时由授权主管强制解锁。 |
| Refresh / Resume | 服务端要求当前认证身份与锁 owner 一致，实时重验 App、业务权限和 operation 状态；读取 ORM Fact/Plan；原子轮换 token 并递增 generation，旧页面 token 立即失效。 | 恢复已保存事实和有效上下文；未确认输入不冒充 Fact。 |
| Supervisor Force Unlock | 强制解锁权限和原因必填；事务内更新锁状态并递增 generation，记审计。 | 所有旧 token 永久拒绝；已保存 Fact 保留。 |
| Validate 成功 | 在锁/业务记录同一事务内重新读 Plan/Fact、执行最终业务校验和 Validate；业务状态成功后释放锁并提交。 | 仅成功提交后释放。校验/库存异常回滚时，保留锁和已确认 Fact 以便修复。 |
| Cancel 成功 | 调用取消业务 Method，按业务定义取消整票；取消成功与释放锁同事务提交。 | 已确认记录的保留/冲销遵循业务 Method 规则；失败回滚且锁仍有效。 |

SRS 未定义自动超时解锁时长，因此本设计不因心跳过期或页面关闭自动转交锁；异常占锁由同一操作员恢复或主管处理。若后续确定租约/自动回收值，应新增经评审的技术决策，并保证回收时原子递增 generation、使旧写请求失效。

### 13.2 并发和事务保护

锁验证不能只发生在进入页面。每个写入、Update/Delete、Validate/Cancel 都在 Odoo transaction 内对锁/业务资源行进行序列化并复查当前 generation。Force Unlock 与写入竞争同一锁记录：先提交者完成，后执行者看到新 generation 后拒绝。

数量累加采用服务器端原子更新或行锁读取后写回，并以 request key 对重试幂等；不得用客户端旧数量覆盖并发新数量。SN 保存对批内及已持久化记录做唯一性检查/约束；一个批次任一 SN 不合法则整批 transaction 回滚。真实业务 Model 无法复用此锁时，Adapter 仍需在业务记录/关键 move lines 上执行等价的并发保护，不能只锁一个与事实更新无关的影子行。

### 13.3 异常与恢复

网络超时后先查询服务端 request/operation 状态再恢复，不猜测提交结果，不自动重放写入；AccessError/旧 generation 终止当前动作；业务错误给安全消息；未知配置引用 fail closed；脚本错误不污染后续 Runtime。刷新/重新进入后从 ORM 恢复已确认 Fact；未确认表单必须经确认或显式清除，不能自动丢弃或伪装持久化事实。

## 14. 调试与设备反馈

授权调试视图可看变量快照、事件 payload、Action key/脱敏 args、返回摘要、JS 错误和耗时。不可显示 session token、凭证和越权业务数据；调试不绕过预览模式或权限。

操作结果按 success/warning/error 配置视觉、声音及振动反馈。设备/API 不支持声音或振动时降级为视觉消息；反馈异常不改变 Action 结果。指定 PDA 型号、OS/浏览器、键盘扫码枪/相机及性能基线由 SRS NFR-009/010 的待定输入决定。

## 15. 测试策略与验收

| 测试层 | 重点 |
|---|---|
| Python 模型/服务 | ACL、参数与引用校验、Action Definition、发布/回滚原子性、版本保护、锁 epoch、transaction、幂等、审计。 |
| OWL/Hoot | 组件递归、metadata 面板、Designer/JSON roundtrip、条件联动、事件路由、焦点、错误、预览拦截、扩展发现。 |
| JSON Contract | Schema、稳定 ID、绑定合法性、compatibility、导入/发布共用 validator 和显式迁移。 |
| Integration | Action 到真实 Method、不同 Plan/Fact 结构、Application 授权拒绝、当前用户 ORM ACL/Record Rules、返回映射、真实记录与库存核对。 |
| 浏览器 E2E | SRS AT-01..14，证明真实 Builder/Runtime/UI 行为并查询 ORM 终态。 |
| 设备测试 | 确定设备后的连续扫码、焦点、声音/振动、屏幕布局和性能。 |

### 15.1 CC 测试安排

中间 CC（开发迭代）以可重复的自动化测试和组件集成测试为主，不在每个迭代重复完整的人工业务旅程。组件集成测试需在 OWL 中将实际 Component Registry 元数据、Designer 编辑/JSON 输出、Runtime 绑定/事件、Plugin Registry 与受控测试 ORM Action 连起来验证；服务端同时覆盖参数、权限和事务边界。按改动运行相关后端单元/集成、JSON contract 和 Hoot 测试，并运行必要的自动回归。

最终集成 CC 在功能与业务适配集成后集中执行完整人工浏览器业务验证：覆盖 AT-01..14 中适用的货主、入库、出库及多步节点、托盘/非托盘、标签、锁恢复、发布隔离、多语言和反馈；对已提交业务动作使用 ORM 查询核对事实、状态及库存。最终 CC 同时运行完整自动化回归；目标 PDA/扫码设备在 NFR-010 输入确定后参加最终设备验收。此安排是正式开发的测试分层，不新增 TV 阶段。

必须覆盖：AT-01/02 App 隔离、模板复制、草稿/发布/回滚和同 JSON 编辑；AT-03/04 扩展发现和 ORM Action 后台治理；AT-05/06 两种作业模式、tracking、切换 guard、Fact CRUD、差异及 Validate；AT-07/08/09 标签原子写入、真实入库和多步出库；AT-10 锁/旧会话/恢复及发布中作业；AT-11/12 JS 边界与预览隔离；AT-13/14 App 选择、调试、多语言和设备反馈。需求逐条映射见配套追溯文档。

## 16. 风险与自审

| 议题 | 设计处理 |
|---|---|
| 真实出库/多步节点尚未验证 | 纳入 AT-09；必须连接真实业务方法和确认节点。 |
| 真实业务锁和恢复尚未验证 | AT-10 在真实单据验证旧 session 拒绝；不能用 TV-02 实验锁替代。 |
| TV-03 浏览器删除 Fact、Parser 自动化缺口 | 纳入产品级 E2E/OWL 自动化。 |
| 设备与响应基线 TBD | 保留 SRS NFR-009/010，评审提供目标设备后量化。 |
| JS 隔离 | 仅受审可信脚本；Worker 不对抗恶意作者。 |
| Action 配置过度开放 | 默认不 sudo；可信 Method 登记、实际 Page 引用、schema、Application 使用授权及业务 ORM 校验构成必要边界，不增加 Action 级用户授权引擎。 |
| Action/扩展升级破坏已发布页 | 引用兼容范围和 revision，发布前检查，旧配置显式迁移。 |
| 开源许可证 | eh_board OPL-1 代码不复制，其他依赖按许可证及 NOTICE 管理。 |

### 16.1 冻结 SRS 中仍待提供的输入

| 输入 | 当前状态与处理 |
|---|---|
| 普通网络下页面加载、扫码往返、Fact 保存/列表刷新响应目标 | 未确认；不在 TDD 设定 SLA，由产品/业务在发布基线前提供。 |
| PDA 型号、OS、浏览器、最小屏幕、扫码枪/摄像头矩阵 | 未确认；设备清单确定后形成真实硬件验收项。 |
| 配置、脚本、发布和作业审计的保留周期/导出要求 | 未确认具体数值；审计能力仍是 Must。 |
| Builder Administrator 组中应包含的可信管理员 | 具体人员由 Odoo 标准用户组配置；不再要求定义 Application、脚本、Action、发布等多层 Builder 角色映射。 |

以上对应 SRS 的 NFR-009/010 输入以及 §11.1 其余未量化组织/保留项；不是重新打开产品行为或业务规则。

### 16.2 自审结论

架构遵循冻结 SRS；118 条编号需求逐项映射，计数为 **114 Must、2 Should、2 TBD**。NFR-008 是 Should，保持可重复模拟验证但不提升为 Must；JS-008 是另一条 Should。新扩展可由 addon 提供、ORM Action 可由后台数据库定义增加，无需改 Runtime/Designer 核心。未引入 BPM、统一业务模型、自由画布或代码多版本 Runtime。TV 已验证与正式产品新增边界已区分。未发现必须改变冻结 SRS 才能实施的实质矛盾；上述四项输入在正式基线前待提供。本文及配套文档完成后停止，待人工评审。
