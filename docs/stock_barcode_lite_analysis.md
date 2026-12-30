# `stock_barcode_lite` 模块代码分析

## 1. 分析范围

本文基于当前工作区中的 `addons/stock_barcode_lite`，并阅读了其关键依赖 `addons/wd_barcode_lite_core` 的扫码服务和页面基类。重点是说明模块如何组织 PDA 入库、出库和调拨流程，以及后端如何保证库存操作有效。

`stock_barcode_lite` 是一个面向特定仓库项目的业务扩展，不是通用的低代码页面构建器。PDA 页面由 OWL/JavaScript 模块预先编写；库存规则和状态变更主要由 Python 模型方法完成。

## 2. 模块在 Odoo 中的位置

清单见 [`__manifest__.py`](../addons/stock_barcode_lite/__manifest__.py)。模块版本为 `18.0.1.3.0`，直接依赖包括 `worlddepot`、`wd_barcode_lite_core`、`wd_project_profile`、`stock_barcode`、`wd_warehouse_value_add` 等。它扩展既有仓库订单、库存调拨和产品模型，并向 backend asset bundle 加入 PDA 页面和样式。

Python 加载入口在 [`__init__.py`](../addons/stock_barcode_lite/__init__.py)：加载 `controllers`、`models`、`wizard`、`reports`。模型文件由 [`models/__init__.py`](../addons/stock_barcode_lite/models/__init__.py) 显式导入，因此新建 Python 文件若未加入该入口，就不会注册到 Odoo。

```mermaid
flowchart LR
    Menu[views/menu.xml 客户端动作] --> OWL[OWL PDA 页面]
    OWL -->|orm.call| Service[stock.barcode.lite.scan.service]
    Service -->|读写/校验| Stock[stock.picking / stock.move.line / stock.quant.package]
    OWL -->|orm.call| Orders[world.depot.inbound.order / outbound.order]
    Orders --> Picking[创建或验证 stock.picking]
    API[Sunrise HTTP API] --> Orders
    Wizard[导入/实际收货向导] --> Orders
```

这张图表示主要代码边界：前端处理扫码输入、显示步骤与结果；服务模型判别条码和业务上下文；库存单据及其扩展模型执行持久化和最终校验。Sunrise 对接是另一条通过 HTTP controller 操作仓库订单的入口。

## 3. 核心代码分层

### 3.1 PDA 页面与导航

- [`static/src/js/main.js`](../addons/stock_barcode_lite/static/src/js/main.js) 注册本模块的首页、实际收货确认、实际托盘绑定、实际出库确认等 OWL client action。
- [`static/src/js/homepage.js`](../addons/stock_barcode_lite/static/src/js/homepage.js) 是 PDA 功能入口。按钮通过 `action` service 跳转到入库、整托出库、拆零出库、内部调拨和实际确认页面；内部调拨先调用 `stock.picking.action_create_pda_internal_transfer`。
- [`static/src/js/actual_inbound_confirmation.js`](../addons/stock_barcode_lite/static/src/js/actual_inbound_confirmation.js) 把扫码内容交给 `world.depot.inbound.order.action_open_actual_inbound_confirmation_wizard_by_barcode`，找到单据后打开后端 wizard。
- [`static/src/js/actual_pallet_binding.js`](../addons/stock_barcode_lite/static/src/js/actual_pallet_binding.js) 实现实际托盘、产品、批次/序列号和数量的逐步扫描交互；它将当前单据、托盘和产品上下文传给后端服务，再使用服务返回的 `next_step` 更新页面。
- [`static/src/js/actual_outbound_confirmation.js`](../addons/stock_barcode_lite/static/src/js/actual_outbound_confirmation.js) 维护出库二次确认、目的托盘扫描、散货处理和确认对话框状态。确认实际执行仍调用后端 `action_confirm_outbound_confirmation`。
- 页面结构在 `static/src/xml/`，布局样式在 `static/src/scss/`。例如 `actual_pallet_binding.xml` 用 QWeb/Owl 模板呈现状态提示、当前托盘、产品、批次和扫描结果。

核心 PDA 扫码页面基类实际位于依赖模块 [`wd_barcode_lite_core/static/src/js/base_barcode_page.js`](../addons/wd_barcode_lite_core/static/src/js/base_barcode_page.js)。它统一取得 `orm`、`action`、`notification` 服务，监听输入框的 Enter/换行事件，自动聚焦扫码框，提供错误格式化、消息提示、振动和页面退出行为。各具体页面继承 `BaseBarcodePage`，复用这一输入机制。

### 3.2 入库/出库扫描状态机

核心入库扫描服务是 [`wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py) 中的抽象模型 `stock.barcode.lite.scan.service`。`process_incoming_scan_barcode` 根据已有上下文依次识别入库单、库位、托盘、产品/批次/序列号；业务不允许继续时返回带 `success`、`action_name`、`next_step`、提示和记录 ID 的结果对象。入库包裹扫描会检查单据状态、内部库位和该托盘是否属于本次调拨，然后更新对应库存移动行的位置。

出库扫描服务在 [`wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py) 中，通过多次 `_inherit = "stock.barcode.lite.scan.service"` 扩充同一个服务。主要入口包括：

- `process_outgoing_scan_barcode`：根据当前状态分派到单据、库位、托盘、产品、批次、序列号或数量处理。
- `process_outgoing_picking_scan`、`process_outgoing_location_scan`、`process_outgoing_pallet_scan`：建立和校验出库上下文。
- `process_outgoing_product_scan`、`process_outgoing_lot_scan`、`process_outgoing_serial_scan`、`process_outgoing_quantity_scan`：校验货品身份和数量并写入扫描进度。
- `build_outgoing_scan_result`：将处理结果整理成统一的前端响应格式。

这种设计把一条复杂扫码流程建模为“当前上下文 + 输入条码 -> 后端识别/校验 -> 返回下一步”。前端无需复制库存计算规则，但必须理解并呈现服务所返回的状态。

### 3.3 `stock_barcode_lite` 自己的业务扩展

本模块大量通过 `_inherit` 扩展上游业务模型，而非重新实现仓库单据：

- [`models/inbound_order.py`](../addons/stock_barcode_lite/models/inbound_order.py)：扩展 `world.depot.inbound.order`。包含 Sunrise 入库字段和确认校验、打开实际入库 wizard、扫码条码解析、包裹生成/收货单创建等；同文件也扩展入库明细及托盘产品行。
- [`models/outbound_order_inherit.py`](../addons/stock_barcode_lite/models/outbound_order_inherit.py)：扩展 `world.depot.outbound.order`。包含 Sunrise 出库数据完整性检查、订单取消校验、出库调拨创建、出库产品规格处理等，属于体量较大的业务核心文件。
- [`models/inbound_unknown_pallet.py`](../addons/stock_barcode_lite/models/inbound_unknown_pallet.py)：处理未知托盘结构的实际托盘创建、商品绑定、批次/序列号/数量扫描、结构校验和差异确认；同时扩展扫码服务，提供 `process_actual_pallet_binding_scan` 等接口。
- [`models/stock_picking_inherit.py`](../addons/stock_barcode_lite/models/stock_picking_inherit.py)：扩展 `stock.picking` 的最终验证。在 `button_validate` 调用父方法前，检查自定义扫码模式下入库托盘库位是否已扫描、Sunrise 出库行是否扫描齐全、未知托盘实际扫描量是否满足要求、序列号追踪是否完整等。还阻止这类项目误用 Odoo 原生 Barcode 页面。
- [`models/automatic_pallet_outbound_picking.py`](../addons/stock_barcode_lite/models/automatic_pallet_outbound_picking.py)：为未知托盘结构创建自动出库 picking。基于可用库存 quant 按产品分配数量，并在库存不足或系统托盘条码缺失时中止。
- [`models/stock_barcode_lite_scan_service_inherit.py`](../addons/stock_barcode_lite/models/stock_barcode_lite_scan_service_inherit.py)：扩充条码到 picking 的查找逻辑，支持从入库订单号找到其收货 picking。
- [`models/pda_internal_transfer_setup.py`](../addons/stock_barcode_lite/models/pda_internal_transfer_setup.py) 与 `data/pda_internal_transfer_*.xml`：创建 PDA 内部调拨类型及相关定时设置。

最终库存状态转换依然交给 Odoo 的 `stock.picking` / `stock.move` / `stock.move.line`。例如自定义出库流程记录扫描数量，但 picking 验证前的服务端检查会阻止尚未扫描完整的包裹产品行通过 `button_validate`。

### 3.4 Sunrise 外部接口与数据导入

[`controllers/sunrise/`](../addons/stock_barcode_lite/controllers/sunrise) 暴露入库单/出库单创建和取消 API。`common.py` 提供请求解析、字段/日期/数量/箱规/批次校验和统一错误响应。入库/出库 controller 使用 token 校验和 API 日志装饰器，再创建或取消现有仓库订单。其余导入流程由 `models/sunrise_order_import.py`、`sunrise_product_master_import.py`、`sunrise_product_batch_specification_import.py` 和配套 wizard 处理。

这些接口/导入功能是外围集成，并非 PDA 扫码页面的主调用链。

## 4. 入库与出库典型流程

### 入库

1. PDA 通过 Odoo client action 打开入库页面，扫码输入由 `BaseBarcodePage` 收集。
2. 页面调用 `stock.barcode.lite.scan.service`，后端先识别入库 picking/订单，再按上下文要求扫描库位、托盘和商品追踪信息。
3. 后端更新 picking 的移动行或实际托盘绑定记录，返回当前结果和 `next_step`。
4. 操作员触发库存验证时，`stock.picking.button_validate` 执行本模块的服务端补充检查，再调用 Odoo 原生验证。

未知托盘结构会多一个实际托盘清点/绑定阶段：创建实际托盘，扫描托盘、产品及批次/序列号/数量，调用结构校验和差异确认，然后创建或验证入库 picking。具体业务主要在 `inbound_unknown_pallet.py`。

### 出库

1. 扫描出库 picking/订单，选择来源库位和托盘。
2. 根据商品追踪方式扫描产品、批次或序列号，必要时输入数量；后端同步记录实际扫描量。
3. 部分确认流程可先扫描目的托盘，再处理散货并确认批次；页面逻辑在 `actual_outbound_confirmation.js`，业务检查/写入位于扫码服务扩展和库存模型。
4. 验证 picking 前重新核对扫描数量和库存移动行，避免仅靠前端按钮状态保证完整性。

## 5. 数据模型与扩展方式总结

此模块的基本模式是：

1. 使用 `_inherit` 向 `world.depot.*`、`stock.picking`、`stock.move.line`、`stock.quant.package` 等既有模型添加字段和流程。
2. 用 AbstractModel 扫码服务承载可由 OWL RPC 调用的业务动作。服务处理状态机，页面根据返回值展示。
3. 用 client action tag + OWL component + QWeb 模板构造专用 PDA 页面。
4. 用 `button_validate` 等模型方法作为最终服务端安全边界。
5. 用 wizard 处理需要表单、附件或用户确认的离散步骤。

因此，现有设计的“可配置”主要体现在项目/仓库属性决定业务路径（如扫码模式、托盘结构、包裹生成模式、追踪方式），不是操作员通过组件拖拽生成页面和流程。

## 6. 与低代码 PDA 平台目标的关系

现有代码适合作为低代码平台的业务动作和库存规则参考，但不能直接当成可视化构建器。要支持类似截图的“组件面板、步骤编排、属性设置、PDA 预览”，还需要新增配置存储模型和编辑器/runtime。

平台设计建议沿用现有边界：

- 配置层保存页面组件、字段绑定、顺序、显示条件和业务动作标识。
- runtime 负责渲染配置并处理输入事件；扫码仍调用受控的服务端方法。
- 业务动作通过明确的 action registry 映射到模型方法，不把 Python 方法名、任意域表达式或任意 ORM 写入暴露给配置用户。
- `button_validate` 级别的库存校验继续留在服务端，不能依赖低代码页面的前端校验作为唯一约束。
- 组件可以逐步覆盖扫描输入、文本/数量输入、选择字段、明细、照片、确认、提示和页面跳转；具体动作需要复用或抽取现有服务端业务逻辑。
- 配置要包含操作类型、适用仓库/货主、启用状态与版本/发布状态，以便区分编辑草稿和 PDA 正式运行配置。

最适合先抽象的样板是扫码输入 -> 调用后端动作 -> 用 `next_step` 推进流程；最不适合直接配置化的是涉及多模型库存分配、产品批次规则和 picking 验证的 Python 业务逻辑，这些应以可复用的受控动作提供给 runtime。

## 7. 需要核实的代码点

### Client action tag 命名对不上

[`views/menu.xml`](../addons/stock_barcode_lite/views/menu.xml) 中的 action 使用 `stock_barcode_lite_inbound`、`stock_barcode_lite_outbound_whole`、`stock_barcode_lite_outbound_disassembly`、`stock_barcode_lite_internal_transfer` 等 tag。当前工作区中 [`wd_barcode_lite_core/static/src/js/main.js`](../addons/wd_barcode_lite_core/static/src/js/main.js) 注册的名称则是 `wd_barcode_lite_core_inbound`、`wd_barcode_lite_core_outbound_whole`、`wd_barcode_lite_core_outbound_disassembly`、`wd_barcode_lite_core_internal_transfer`。搜索当前 addons 后，没有找到前一组名称的 `registry.category("actions").add(...)` 注册。

因此，这些菜单和首页导航最终是否能打开对应页面，需要在完整部署环境核实：可能存在当前目录之外的注册代码，也可能是旧 tag 遗留。平台继续开发前应先确认并统一 action tag；不要只按菜单 XML 的名称推断页面组件已接通。

### 模块文件集中、职责较多

`inbound_order.py`、`outbound_order_inherit.py`、`inbound_unknown_pallet.py` 都承载多类业务动作和校验。低代码改造时建议先抽出稳定的服务端动作接口并写清参数/返回值，避免 UI 配置直接耦合这些大文件内部实现。

### 外部继承模型决定安装依赖

模块引用多个自定义 addon 的模型、视图、组和前端组件。例如 `wd_warehouse_value_add` 的 VAS 前端被放入本模块的 asset bundle。部署时需要对照 manifest 依赖和运行环境 addons path，不能把 `stock_barcode_lite` 当成只依赖 Odoo 标准 `stock` 的独立模块。

## 8. 测试现状

当前目录含 Python 测试：

- `test_vas_order.py`
- `test_vas_concurrency.py`
- `test_vas_security.py`
- `test_vas_attachment.py`
- `test_vas_pda_integration.py`

另有 `static/tests/vas_pda_action_tests.js`。已看到的测试重点是 VAS PDA 订单状态与关联、并发、权限、附件和页面交互，并不等于覆盖了全部入库/出库扫码状态机。本文没有启动 Odoo 或运行测试；这里只记录测试文件和代码结构，不判断当前测试是否通过。

## 9. 阅读入口建议

要沿一条具体流程继续读代码，可以依次看：

1. 菜单和 action：`views/menu.xml`
2. client action 注册：`static/src/js/main.js` 及 `wd_barcode_lite_core/static/src/js/main.js`
3. 扫码输入与页面状态：`wd_barcode_lite_core/static/src/js/base_barcode_page.js`、相应页面 JS/XML
4. RPC 入口与状态机：`wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py` 或 `stock_barcode_lite_outgoing_scan_service.py`
5. 项目特定业务：`stock_barcode_lite/models/inbound_order.py`、`outbound_order_inherit.py`、`inbound_unknown_pallet.py`
6. 最终库存约束：`stock_barcode_lite/models/stock_picking_inherit.py`

## 10. 用户提供的 Mobile WMS 界面参考

以下截图用于理解目标产品的 PDA 运行端形态，与前文对 `stock_barcode_lite` 源码的分析是两类材料。截图中的仓库/公司名称、人员、商品、库位、批次、数量和缓存统计是示例内容，不作为本项目已经确认的业务规则。

### 作业首页

![Mobile WMS 作业首页示例](/Users/lijianqiang/Downloads/mobilewms.png)

首页以手机整屏为主要画布，使用大尺寸彩色入口呈现收货、上架、拣货、波次、打包发运、盘点、调拨、报废、查询、制造等常见仓库作业；同步和设置单独放在底部区域。顶部有仓库和在线状态，页脚显示当前用户及设备缓存概况。

### 收货作业

![Mobile WMS 收货操作示例](/Users/lijianqiang/Downloads/mobilewms1.png)

收货页在顶部展示单号、合作方及处理进度，中央持续提供“扫描产品”的操作提示；明细行同时显示产品、目标库位、已处理数量/需求数量，已完成行使用状态色区分。验证按钮固定在内容区底部，扫描入口位于设备底栏。

### 拣货作业

![Mobile WMS 拣货操作示例](/Users/lijianqiang/Downloads/mobilewms2.png)

拣货页突出当前来源库位和待扫描商品。明细卡片显示产品、来源库位、已拣数量/需求数量，当前行使用高亮边框；“装入包裹”和“验证”是并列的主要操作，底栏保留键盘/相机扫码和首页入口。

### 对低代码平台的启发

- 区分**配置端**和**PDA 运行端**：配置端负责定义入口、步骤、字段和动作；运行端要像截图一样适合单手操作、戴手套扫码和小屏阅读。
- 首页模块入口可以由已发布的作业配置生成；收货/拣货运行页则由步骤、明细卡片、状态和动作组件组成。
- 扫码输入应是页面主交互，摄像头扫码、硬件扫码枪输入和软键盘输入需要有清晰的切换/聚焦行为。
- 数量进度、当前位置、追踪批次/序列号、成功/待处理状态和验证按钮应通过组件属性与数据绑定呈现，而实际校验仍交由后端库存动作。
- 在线状态和本地缓存是截图展示的产品能力线索；是否需要离线操作、同步队列及冲突处理，仍需业务确认，不能仅凭视觉示例认定为已确定需求。

