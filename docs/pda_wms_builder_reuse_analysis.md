# PDA WMS Builder：现有代码可复用性分析

## 结论摘要

**技术上可行，但现有代码不能直接组成配置驱动的通用 PDA Runtime。** 当前资产可分成两类：

1. `wd_barcode_lite_core`、`stock_barcode_lite` 和 `blind_stock_count` 提供已有仓储业务规则及若干扫码链路；其中核心流程和数据响应大多以托盘/包裹为中心。
2. `eh_board` 提供 OWL 可视化编辑、组件注册、属性编辑、预览、JSON 布局/导入导出等可借鉴模式；它的数据模型和交互是图表 dashboard，不是 PDA 表单/动作页面。

托盘移位有明确、可调用、服务端校验完整的业务方法，适合做 TV-01-A。**在当前工作区可见代码里，没有找到能够完成“不扫描托盘，直接按产品/批次/序列号/数量做出入库或库存操作”的通用 custom 扫码业务链路。** `blind_stock_count` 看似支持产品、批次、序列号和数量，但其计数行必须挂在托盘记录下，不能当作非托盘场景。TV-01-B 可先选“无包裹入库（项目配置 `package_generation_mode=none`）”作为候选；但必须先从目标 Odoo 部署核实 `stock_barcode` 原生流程与服务端方法，因为这部分依赖代码不在本工作区。不能把它标成已实现或已验证。

建议建设一套独立的 PDA 定义模型、组件注册表、受限 Business Action Registry 与通用运行时。运行时的数据上下文应允许 `package/pallet` 为空，托盘仅是可选实体；业务规则、权限和库存提交继续由后端方法负责。配置层只决定呈现、绑定和调用哪个已注册动作。

## 1. 范围与证据边界

本次只分析工作区源码，未改业务代码、未重构、未开发模块，也未运行 Odoo 或测试。检查范围包括：

- `addons/eh_board`
- `addons/stock_barcode_lite`
- `addons/wd_barcode_lite_core`
- `addons/wd_project_profile`
- `addons/blind_stock_count`
- `stock_barcode`（只从 manifest 依赖和本地扩展代码确认其存在；Odoo 上游实现不在当前工作区，因此不推断其内部 API）

报告内每项现有能力均链接到对应源码文件和方法。诸如“Business Action Registry”“JSON 页面 schema”“统一 PDA 组件库”是目标架构建议，当前源码未实现，均会明确标记。

## 2. 现有架构与调用链

### 2.1 现有 PDA 前端结构

`stock_barcode_lite` 的 [`__manifest__.py`](../addons/stock_barcode_lite/__manifest__.py) 加载 backend JS、OWL/QWeb XML、SCSS；[`static/src/js/main.js`](../addons/stock_barcode_lite/static/src/js/main.js) 注册首页、实际收货确认、实际托盘绑定、实际出库确认等 client action。核心扫码页则由 [`wd_barcode_lite_core/static/src/js/main.js`](../addons/wd_barcode_lite_core/static/src/js/main.js) 注册入库、整托出库、拆零出库、内部调拨 action。

页面不是由 JSON 页面配置生成的。`InboundFlow`、`WholePalletOutboundPage`、`DisassemblyOutboundPage` 和 `InternalTransferPage` 各自有静态 JS 和 XML 模板；JS 决定 RPC 参数与交互，XML 决定业务页面结构。[`BaseBarcodePage`](../addons/wd_barcode_lite_core/static/src/js/base_barcode_page.js) 只提供公共基类能力。

### 2.2 现有项目“模式”不等于托盘/非托盘模式

[`wd_project_profile/models/project_project.py`](../addons/wd_project_profile/models/project_project.py) 有三组彼此独立的项目配置：

- `barcode_scan_mode`：`native` / `custom`
- `pallet_structure_mode`：`known` / `unknown`
- `package_generation_mode`：`inbound` / `picking` / `none`

它没有单一的 `pallet` / `non-pallet` 管理模式字段。`unknown` 托盘结构还被约束为只能搭配 `package_generation_mode=inbound`。因此 Builder 应在自己的 operation profile/config 中显式声明 handling mode，再选择仓库、项目及允许的业务动作；不能误把现有 `pallet_structure_mode` 当成新的双模式抽象。

### 2.3 逐场景调用链

| 作业 | 当前调用链 | 现有能力 / 托盘依赖 |
|---|---|---|
| 自定义入库：托盘库位更新 | `InboundFlow.onBarcodeScanned` → `stock.barcode.lite.scan.service.process_incoming_scan_barcode` → picking / location / package 条码识别 → `apply_location_to_package` 更新移动行；点确认后 `stock.picking.button_validate` | [`inbound_flow.js`](../addons/wd_barcode_lite_core/static/src/js/inbound_flow.js)、[`stock_barcode_lite_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py)。入口只识别 picking、库位和 package；package 是库位更新的操作对象。 |
| 自定义入库：序列号 | 先扫描 picking、location、package；当 package 有待收序列号时调用 `process_incoming_serial_context_scan` → `process_incoming_serial_product_scan` → `process_incoming_serial_scan`，校验重复、需求量、现有库存与 operation type 的建 lot 权限，再写入移动行 | 同一 [`stock_barcode_lite_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py)。序列号逻辑要求 picking + location + package 上下文；源码显示该自定义链路支持 serial，不是通用的无托盘批次/数量收货器。 |
| 实际收货托盘绑定（未知结构） | `ActualPalletBinding.onBarcodeScanned` → `process_actual_pallet_binding_scan` → 入库单/实际托盘/产品/lot 或 serial/数量的绑定与计数；最后触发实际托盘校验/收货流程 | [`actual_pallet_binding.js`](../addons/stock_barcode_lite/static/src/js/actual_pallet_binding.js)、[`inbound_unknown_pallet.py`](../addons/stock_barcode_lite/models/inbound_unknown_pallet.py)。是一个明确的托盘结构建模业务，不可作为非托盘例子。 |
| 整托出库 | `WholePalletOutboundPage` → `process_outgoing_scan_barcode` → picking → location → pallet；确认调用 `stock.picking.button_validate` | [`whole_outbound.js`](../addons/wd_barcode_lite_core/static/src/js/whole_outbound.js)、[`stock_barcode_lite_outgoing_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py)。页面检查 `outbound_scan_mode=whole_pallet`，操作对象是 `stock.quant.package`。 |
| 拆零/部分托盘出库 | `DisassemblyOutboundPage` → 同一 `process_outgoing_scan_barcode`，延伸为 picking → location → pallet → product → lot/serial 或 quantity；按托盘库存/需求写入移动行，随后 `button_validate` | [`disassembly_outbound.js`](../addons/wd_barcode_lite_core/static/src/js/disassembly_outbound.js)、[`stock_barcode_lite_outgoing_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py)。虽处理产品和数量，仍先需要托盘；`process_outgoing_product_scan` 缺少 picking/package 时返回缺少上下文错误。 |
| PDA 内部移位 | `action_create_pda_internal_transfer` 创建专用 picking 并返回初始 scan data → `action_scan_pda_destination_location` → `action_scan_pda_package` → `action_validate_pda_internal_transfer` → 创建 package level、reserve、验证并完成 picking | [`pda_internal_transfer.py`](../addons/wd_barcode_lite_core/models/pda_internal_transfer.py)、[`internal_transfer.js`](../addons/wd_barcode_lite_core/static/src/js/internal_transfer.js)。强制移动整托：必须启用 `show_entire_packs`、至少扫描一个 package；检查同仓、单一来源库位、未预留、目标库位不同、package 类型及库存可用性。 |
| 盲盘/库存盘点 | `BlindStockCountScan` → 扫盘点库位 → `action_scan_package` → `classify_scan_value`（产品）→ 按 tracking 扫 serial、扫 lot 并录数量、或录普通数量 → `action_done` | [`blind_stock_count.js`](../addons/blind_stock_count/static/src/js/blind_stock_count.js)、[`blind_stock_count.py`](../addons/blind_stock_count/models/blind_stock_count.py)、[`blind_stock_count_line.py`](../addons/blind_stock_count/models/blind_stock_count_line.py)。盘点明细的 `blind_stock_count_pallet_id` 是 required；服务端完成盘点还要求至少一条 pallet 和一条产品行。所以它不是可复用的非托盘流程。 |

盘点的 `action_done` 只把 count 状态置为 done，不直接修改库存。后续 manager 可调用 [`blind_stock_count_receipt.py`](../addons/blind_stock_count/models/blind_stock_count_receipt.py) 的 `action_create_receipt` 异步生成入库 picking；`job_create_inbound_picking` 从盘点行创建 move/move line，并把 `result_package_id` 设为盘点托盘 package。故当前盘点模块是“按托盘记录实盘 → 后续生成带托盘的收货单”，不是通用无托盘 inventory adjustment。

### 2.4 扫码服务的参数、上下文和返回结构

入库主入口 `process_incoming_scan_barcode(code, picking_id=False, current_location_id=False, current_package_id=False, current_product_id=False)`；出库主入口 `process_outgoing_scan_barcode(code, picking_id=False, current_location_id=False, current_package_id=False, current_product_id=False, current_lot_id=False, pending_operation=False, quantity=False)`。前端传的是当前状态里的 record ID 和条码/数量，后端再识别、验证、更新记录。[入库定义](../addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py)、[出库定义](../addons/wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py)。

两套结果都包含 `success`、`type`、`barcode`、`barcode_type`、`message`、`next_step`、`current`、`action`、`scan_state`。出库额外携带 `lot_id`、`pending_operation` 和 `auto_whole_pallet_candidate`。`scan_state` 是页面可渲染快照，包含 picking/current location/current pallet/current product/current lot、summary、pallets、last_scan 等。出库 `get_outgoing_next_scan_step` 会根据上下文缺项和追踪方式产生 `scan_location`、`scan_pallet`、`scan_product`、`scan_lot`、`scan_serial` 或 `input_quantity`。入库状态则由 picking/location/包裹及 serial progress 决定。

**共性**：扫码状态保留在前端，以 ID 作为当前上下文；每次事件由服务端处理；后端提供 `next_step`、消息和刷新状态，前端消费结果。

**差异**：入库当前服务基本以 `picking/location/package` 推进，普通 package 扫描将 destination location 写到相关 move line；产品条码仅在托盘 serial 上下文中进入明确分支。出库进一步支持产品/lot/serial/数量操作码及多种 outbound mode，但产品扫描同样受 package 上下文约束。返回 `current` 字段只是服务参数上下文的序列化，不是跨业务统一的 entity contract。

`next_step` 是已有业务状态的协议值，不只是前端提示：服务端校验与扫描上下文会据此续接。通用 Runtime 应把它作为状态显示/条件渲染输入，不在前端重新实现“何时允许确认、数量是否足够、托盘是否完成”等业务规则。

### 2.5 内部移位的完整服务端保护

`action_scan_pda_destination_location` 验证内部库位是否唯一、位于调拨仓库并且在已有扫描前确定；`action_scan_pda_package` 验证 package 唯一、当前 picking 为 draft、已有目标库位、package 有正数内部库存、库存位于单一来源库位、未预留且目标库位不同。`stock.picking.package.scan` 还有 `(picking_id, package_id)` SQL 唯一约束，并限制 scan line 只能经指定 context 创建/删除。[`pda_internal_transfer.py`](../addons/wd_barcode_lite_core/models/pda_internal_transfer.py)。

`action_validate_pda_internal_transfer` 再次核对状态、移位类型、目标库位、非空扫描行及每个 package 的实时库存/来源；创建 package level、确认和分配库存，检查全部 move 已 reserve 且原 package 保留，之后才调用 `button_validate`。即使前端绕过按钮或提交旧数据，也会经过服务端校验。TV 应复用这些现存方法，不在 Runtime 层复制规则。

此外，[`stock_barcode_lite/models/stock_picking_inherit.py`](../addons/stock_barcode_lite/models/stock_picking_inherit.py) 扩展 `stock.picking.button_validate`，在原生验证前依次检查 custom 入库 package 位置是否完整、Sunrise 出库 package 行的扫描数量、未知托盘出库累计数量及 custom serial tracking 条件，然后调用父类验证。Runtime 必须最终走现有 `button_validate` 路径，不能将这些检查搬到只在 UI 执行的条件表达式。

## 3. 代码资产分类

| 分类 | 代码资产 | 复用方式及依据 |
|---|---|---|
| **可直接复用（业务方法）** | `stock.picking.action_create_pda_internal_transfer`、`action_scan_pda_destination_location`、`action_scan_pda_package`、`get_pda_internal_transfer_scan_data`、`action_validate_pda_internal_transfer` | 作为 TV-01-A 的底层业务方法，受限包装后由 Runtime 调用。方法已持久化 scan rows 并做库存状态校验。[`pda_internal_transfer.py`](../addons/wd_barcode_lite_core/models/pda_internal_transfer.py) |
| **可直接复用（模型/数据）** | Odoo `stock.picking`、`stock.move.line`、`stock.quant`、`stock.quant.package`、`stock.location`、`stock.lot`；项目字段 `barcode_scan_mode` / `pallet_structure_mode` / `package_generation_mode` | 这些模型是现有业务事实来源；不要在 Runtime 另造 stock state。[项目扩展](../addons/wd_project_profile/models/project_project.py)、[条码模块 manifest](../addons/stock_barcode_lite/__manifest__.py) |
| **需要适配** | [`BaseBarcodePage`](../addons/wd_barcode_lite_core/static/src/js/base_barcode_page.js) | 可保留扫码枪 Enter/换行监听、焦点维护、卸载清理、安全 timer、消息提示、error formatting、vibration；拆出无业务耦合的 `ScanInput`/scanner hook 和 Runtime controller。基类的 `exit()` 固定回到旧 homepage action，state shape 和隐藏 input ref 也要求子类配合，不应原样作为 Runtime 全局控制器。 |
| **需要适配** | `get_incoming_scan_state` / `build_scan_result`、`get_outgoing_scan_state` / `build_outgoing_scan_result` | 状态服务可继续由旧 UI 使用；Runtime 侧需要 adapter 将不同业务响应规范化为可选实体的通用 view model。保留业务专有 `scan_state` 原样做 adapter 输入，不强迫现有业务层改成一套大而全的全局格式。 |
| **需要抽取** | 旧 XML/SCSS 中重复的 header、在线/状态条、上下文块、scanner prompt、消息提示、记录卡片、固定底部按钮区 | 这些是静态模板内的 markup/CSS，目前没有一个独立注册的 PDA 公共组件库。抽为共用 OWL 组件前先统一 props 和响应式布局。[核心 XML 示例](../addons/wd_barcode_lite_core/static/src/xml/inbound.xml)、[内部移位 XML](../addons/wd_barcode_lite_core/static/src/xml/internal_transfer.xml)、[实际确认 XML](../addons/stock_barcode_lite/static/src/xml/actual_outbound_confirmation.xml) |
| **需要新增** | `pda.operation`/版本化 JSON 页面定义、发布/草稿、仓库/项目/模式适用范围 | 当前没有 PDA page schema/model。建议版本化，并在服务端验证 page/component/action schema；灰度发布和回滚不复用 dashboard layout record。 |
| **需要新增** | `pda_components` registry + Home/List/Operation/Form 原子组件 | `eh_board_items` 注册的是图表/数据组件，组件 props 与扫码输入事件无关。可复用“按 key 查组件，不堆 switch”的方法，不能拿现有图表 widget 当 PDA 控件。[eh_board registry](../addons/eh_board/static/src/registry.js) |
| **需要新增** | Business Action Registry 与后端 action adapters | 当前 JS 对业务模型/方法名是硬编码的 `orm.call(...)`；没有统一 allowlist、动作参数 schema、返回 schema、支持模式、权限元数据或调用版本。必须新增受控注册层，避免 JSON 任意指定 model/method 或写任意库存字段。 |
| **需要新增** | 非托盘的 custom 扫描动作链路（若 TV-01-B 使用自有 Runtime） | 在当前可见模块中未发现无需 package 的入库/出库扫码状态机。`blind_stock_count` 明确要求 pallet。需先核对原生 `stock_barcode` 的可调用后端业务接口；不能以 `package_generation_mode=none` 字段存在，就推断 custom service 已支持无包裹产品操作。 |
| **应保持不变** | Odoo 库存提交、reservation、tracking 和模型约束 | 最终库存更新仍由 `stock.picking.button_validate`、`stock.move` / `stock.move.line`、`stock.package_level` 和现有业务方法处理。不能让 JSON 前端直接写 quant/move line 来取代规则。 |
| **应保持不变** | `next_step` 背后的服务端状态机和校验 | Builder 只渲染状态、提示和按钮条件；真正的允许扫描项、是否允许确认、数量/lot/serial/库存正确性继续以后端为准。 |

### UI 抽取候选及当前实现状态

| UI 模块 | 当前证据 | 建议 |
|---|---|---|
| Home Page 功能入口 | `stock_barcode_lite/static/src/xml/homepage.xml`、`homepage.js` 使用独立作业按钮；`blind_stock_count` 也有独立 PDA home action | 抽成配置驱动的 `HomeTile`，由发布配置及访问权限生成；入口权限由服务端动作/菜单同步控制。 |
| List Page 订单/作业列表 | `blind_stock_count` 有独立 count/check PDA list action；Vas PDA 有自己的 `vas_pda_order_list.js` | 抽 `RecordList` / `RecordCard`，配置列、状态、筛选和选中动作；列表数据仍从有权限的后端 action 取。 |
| Operation Page 扫码作业 | core 里按 inbound/whole outbound/disassembly/transfer 分别实现；PDA 屏幕 UI 均在专用 XML | 抽扫码输入、当前作业上下文、状态提示、动态明细卡、确认动作、固定底栏；将作业页面结构从业务 JS/XML 移到 JSON。 |
| Form Page 录入/确认 | [`vas_pda_action.js/xml`](../addons/stock_barcode_lite/static/src/js/vas_pda_action.js) 为专门的作业订单表单；实际收货使用 Odoo modal wizard | 抽输入字段、关系选择、只读字段、附件/照片和确认组件。不能把 VAS 具体字段直接当通用 PDA 表单模型。 |
| 消息提示 / 扫描焦点 | `BaseBarcodePage.showMessage`、`formatError`、`_focusBarcodeInput`、`_onBarcodeKeydown`、`_onBarcodeInput` | 可提取为统一 hook/component，并支持硬件扫码、相机扫码和软键盘；现有工作区未见跨页面 camera scan 通用组件或离线 sync/cache 层。 |
| 底部固定操作区 | `internal_transfer.xml`、入库/出库 XML 使用各自 `.o_sbl_footer`；Mobile WMS 参考图展示固定底部验证/相机工具栏 | 抽 `ActionBar` 和 `ScanToolbar`，使用 safe-area/小屏断点；不把任一操作页的按钮内容固定在 Runtime。 |

## 4. `eh_board` 可复用性

### 可借鉴的设计器机制

- [`eh_board/static/src/registry.js`](../addons/eh_board/static/src/registry.js) 用 Odoo registry category `eh_board_items` 按 key 注册 OWL chart/item 组件；[`board_item.js`](../addons/eh_board/static/src/board_item.js) 按服务端返回的 `meta.component/type` 解析组件。可沿用 key-based registry 模式。
- [`eh_board/lib/registry.py`](../addons/eh_board/lib/registry.py) 用 `BoardItemType` strategy + `register_item_type` 注册后端 item 行为；前后端 registry 双侧协作。可借鉴“策略接口、稳定 key、校验/序列化分离”。
- [`eh_board/static/src/add_item_dialog.js`](../addons/eh_board/static/src/add_item_dialog.js) 是数据/显示/动作分 tab 的属性编辑器，有字段选择、配置校验和预览；[`authoring_dialog.js`](../addons/eh_board/static/src/authoring_dialog.js) 展示未保存提案的预览/确认流程。
- [`eh_board/static/src/grid.js`](../addons/eh_board/static/src/grid.js) 支持 pointer 拖放和 resize；`BoardAction` 管理编辑态、保存与撤销。可借鉴“builder draft state -> preview -> server save”的流程与交互模式。
- [`eh_board/models/eh_board_layout_version.py`](../addons/eh_board/models/eh_board_layout_version.py) 把 grid geometry 存入 JSON，并带版本/公司/parent 关系；`EhBoardDashboard.save_layout` 在服务端清理和约束 grid。可参考 JSON schema versioning 和服务端清洗。
- dashboard template/portable JSON 可以导入导出 dashboard 定义；可借鉴 portable schema、引用 ID 转换与导入校验，PDA config 需独立定义格式和权限边界。

### 不能直接复用的能力

`eh_board` 的配置实体是 `eh.board.dashboard`、`eh.board.item`、datasource、measure、filter 和 layout。Item 的可配置行为是选 chart type、数据源/模型、measure、dimension、样式以及受限的 `click_action`（records/drill/dashboard/action）。其 JSON 字段包括 chart options、conditional rules、layout grid 等，并没有 PDA 的任意控件树、表单 field binding、扫描事件或业务动作参数配置。[`eh_board_item.py`](../addons/eh_board/models/eh_board_item.py)、[`eh_board_dashboard.py`](../addons/eh_board/models/eh_board_dashboard.py)。

因此分类为：**复用组件注册/策略注册/属性编辑/预览/版本化 JSON 的工程模式；不复用 dashboard 的业务模型、query engine、grid 作为 PDA runtime；新建 PDA schema 和交互组件。** Builder 的拖拽应支持“步骤/组件排序”及 canvas 预览，而不一定复用 12 栅格 dashboard 布局算法。

## 5. 目标架构建议

```mermaid
flowchart TB
  Builder[OWL PDA Builder] -->|save draft / validate / publish| Config[(Versioned PDA JSON Config)]
  Config --> Runtime[Single PDA Runtime]
  Runtime --> Registry[Component Registry]
  Runtime --> Bindings[Safe Binding Resolver]
  Runtime --> ActionRegistry[Business Action Registry]
  ActionRegistry --> Adapters[Server Business Action Adapters]
  Adapters --> Existing[Existing stock / warehouse methods]
  Existing --> Models[stock.picking / move.line / quant / lot / package]
  Runtime --> Device[Scanner / camera / keyboard]
```

### 5.1 JSON 定义建议

配置应 schema versioned，区分 operation metadata、页面/导航、components、bindings 和 events。例子是结构示意，并非现存格式：

```json
{
  "schema_version": 1,
  "operation": {"key": "pallet_transfer", "handling_mode": "pallet"},
  "pages": [{
    "key": "operate",
    "type": "operation",
    "components": [
      {"id": "scan", "type": "scan_input", "props": {"prompt": "Scan destination location"},
       "events": {"submit": {"action": "pda.scan_transfer_destination"}}},
      {"id": "rows", "type": "record_list", "bindings": {"records": "context.package_scan_lines"}},
      {"id": "confirm", "type": "action_button", "props": {"label": "Confirm"},
       "events": {"click": {"action": "pda.validate_transfer"}, "visible_when": "context.package_count > 0"}}
    ]
  }]
}
```

推荐运行时流程：

1. Server 根据用户、仓库、project、`handling_mode` 和 config 发布版本检索可用作业；检查该用户可用的业务入口。
2. Component Registry 将受支持的 `type` 映射到 OWL 组件；未知组件、未知 prop、非法 event 在 publish 时拒绝。
3. Binding Resolver 只读取一个限定的 context/result path，如 `context.picking.name`、`result.records`、`result.summary.pending`；不执行 JS、Python、safe_eval 或任意域表达式。
4. Event 只能引用 Action Registry 中的稳定 key；服务端校验输入 schema、访问权、record/company/warehouse scope，再调用相应 adapter。
5. Adapter 把不同老接口参数及返回形状转换为稳定结果：`message`、`success`、`business_state`、`next_step`、`context`、`records`、`summary`、`navigation`。业务错误保留可读消息。
6. UI 可用 `visible_when` 做纯显示层条件，但提交时后端仍重新检查全部业务条件。

### 5.2 两种模式的共同运行时契约

建议统一 context，不假设 package 必定存在：

```text
operation_id, warehouse_id, project_id, picking_id,
location_id, product_id, lot_id, serial_value, quantity,
package_id (optional), records[], summary{}, business_state, next_step
```

托盘场景绑定 package、托盘内库存和托盘位置；非托盘场景绑定产品/lot/serial/quantity/location 和库存明细。共同组件面向抽象的 `records[]` 和 `summary`，业务 action 对应各自领域数据。这样 Home/List/Operation/Form、扫描输入、明细卡片、消息和底栏共用一套 UI，但不能要求每个 operation 都产生 pallet list。

### 5.3 职责边界与权限

- **业务状态机归服务端**：识别/校验条码、当前状态转换、数量与 tracking、库存预留、权限和确认提交。现有 `next_step` 和 error result 已提供可用契约线索。
- **页面交互状态归 Runtime**：输入焦点、正在加载、弹窗、当前页面、展开卡片、相机可用性、提示 UI。不得生成第二套 picking 状态机。
- **显示条件不等于业务约束**：按钮灰掉是 UX；服务端方法仍要阻止无效确认。
- **Action Registry 必须 allowlist**：不要把 JSON 的 `model`/`method` 直接传给 `orm.call`，也不要让配置作者填 arbitrary ORM write。现有一些扫码方法内部使用 `sudo()`，所以 registry adapter 还须核对 Odoo ACL/record rules、用户组、company、warehouse 和 record state，不能把“已有 Python 方法”误当成对任意调用者天然安全。
- **配置权限**：作者/发布者权限和 PDA 运行用户权限分开。已发布 config 只读、带版本；运行时按 user/group/project/warehouse 过滤。

## 6. PDA UI 模板可行性

以用户给出的 Mobile WMS 截图为视觉参考：Home 为大块作业入口；Operation 页把单据/当前库位/扫描提示/进度/记录卡片和确认固定区放在小屏内；收货/拣货卡片展示产品、库位、已处理数量和应处理数量。三种样式在现有 OWL/QWeb/CSS 体系可实现，但目前页面是专用模板，未形成可组合组件库。

| 标准页面 | JSON/OWL 结构建议 | 现有代码可借鉴 | 主要缺口 |
|---|---|---|---|
| **Home Page** | 顶栏仓库/用户/在线状态；`home_tile[]` 入口，按权限及适用模式显示 | `stock_barcode_lite/static/src/xml/homepage.xml`、`homepage.js`；盲盘也有 home action | 当前入口静态且 action tag 与 core 注册名称有不一致点（详见风险）；无离线状态/同步组件。 |
| **List Page** | 搜索/筛选、`record_card` 列表、状态标签、选中后导航 | `blind_stock_count` count list/check list；`vas_pda_order_list.js/xml` | 都是固定业务列表；未发现通用列表定义/列绑定组件。 |
| **Operation Page** | 统一 `ScanInput`、作业上下文、步骤 prompt、summary、可选 records/cards、错误/成功反馈、sticky `ActionBar` | `BaseBarcodePage`、`inbound.xml`、`outbound_disassembly.xml`、`internal_transfer.xml`；现有 footer/card 有模式可提取 | 页面状态与托盘列表硬耦合，scanner 输入有多个实现，没有 JSON renderer。 |
| **Form Page** | 由 input/text/number/select/relational/photo/note/read-only 控件组成；底部保存/确认 | `vas_pda_action.js/xml` 和入库向导；`ImagePreviewComponent` 上传附件 | 业务字段和保存动作仍具体绑定 VAS/向导；无通用 field schema / validation adapter。 |

固定底部区应支持 `safe-area-inset-bottom`、小屏滚动内容预留、主次按钮和不同页面动作；扫描工具栏与业务动作按钮分开。图片里的 camera、online 和 cached data 只代表视觉线索；当前可见源码没有足够证据表明 `stock_barcode_lite` 已有 offline queue、cache sync 或通用 camera scanner，这些均属待新增/待核实能力。

## 7. 最小技术验证方案 TV-01

### TV-01-A：托盘管理模式的托盘移位

**场景**：以现有 `stock.picking` PDA 内部调拨为后端业务，配置 JSON 定义“扫描目标库位 → 扫描托盘 → 展示托盘/来源库位明细 → 确认移位”。

**动作映射（新 registry key -> 现有方法）**：

| Registry key（建议） | 服务端目标 | 用途 |
|---|---|---|
| `pda.transfer.create` | `stock.picking.action_create_pda_internal_transfer` | 创建调拨，拿 `picking_id`、`picking_data` |
| `pda.transfer.load` | `stock.picking.get_pda_internal_transfer_scan_data` | 恢复页面上下文/明细 |
| `pda.transfer.scan_destination` | `stock.picking.action_scan_pda_destination_location` | 提交库位条码 |
| `pda.transfer.scan_package` | `stock.picking.action_scan_pda_package` | 提交托盘条码 |
| `pda.transfer.confirm` | `stock.picking.action_validate_pda_internal_transfer` | 使用现存服务端完整移位校验并完成库存移动 |

上表 registry key、adapter 和 Runtime 均是拟验证设计，**当前不存在**。目标业务方法已经存在于 [`pda_internal_transfer.py`](../addons/wd_barcode_lite_core/models/pda_internal_transfer.py)。

**配置页面**：Operation Page 只配置通用 `ScanInput`、`WorkContext`、`RecordList`、`StatusMessage`、`ActionBar`；JSON 映射 bindings/events/visible condition。测试时不得增加该作业专用 JS/XML。

**步骤和边界**：

1. Runtime create action 得到 picking 和初始 scan data，初始化 context。
2. destination 输入调用 scan_destination，返回 `next_step=scan_package` 及 destination 上下文。
3. package 输入调用 scan_package，更新 records/summary。
4. 确认调用 `action_validate_pda_internal_transfer`；后端错误应原样成为 Runtime 错误提示；成功后转完成页或回 Home。

**验收标准**：同一个 Runtime + 同一基础组件库渲染；只改 JSON 可调换提示、组件顺序、绑定和确认按钮；可扫描有效库位/托盘并看到明细；重复 package、非本仓库位置、预留库存/多库位 package、目标=来源位置、空明细均被后端拒绝；通过确认后 picking done 且 package 随库存移动保留；直接绕过 UI 调用确认仍由服务端验证拦截；不新增每个作业的 JS/XML。

### TV-01-B：非托盘管理模式候选：无 package 入库

**候选场景**：项目配置 `barcode_scan_mode=native` 且 `package_generation_mode=none` 的收货 picking；页面目标为扫码产品、按 `product.tracking` 分支处理 lot/serial 或普通 quantity、展示 move line 进度、最后确认收货。项目字段/取值见 [`project_project.py`](../addons/wd_project_profile/models/project_project.py)。

**源码状态**：当前 custom 入库 `process_incoming_scan_barcode` 在 picking/location 后只识别 package；未知条码返回 `barcode_not_found`。它的序列号入口还需要 current package。当前 `BaseBarcodePage` 不是 Odoo `stock_barcode` 的入库执行引擎。可见代码未提供能让通用 Runtime 在不扫 package 时完成产品/批次/数量入库的 action contract。[`stock_barcode_lite_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py)。此外，`stock_barcode` 上游源代码和具体无 package 方法契约不在本工作区。

因此，此场景是**候选而非已确认可复用场景**。 TV-01-B 的前置验证是检查实际部署的 Odoo `stock_barcode`：找到现有 scan/validate 接口、确认 package 可为空、确认对 serial/lot/quantity 的服务端规则及 ACL。只有这些接口可通过通用 adapter 安全调用后，才用此场景执行 TV。若接口仅存在于原生专用 Barcode OWL 流程且没有稳定服务端 action，则在不新增专用页面 JS/XML 的前提下 TV-01-B 当前不能通过；需先新增通用无托盘业务 action/service，而不是错误复用盲盘。

**有条件的 Registry key 建议**：`pda.receipt.load`、`pda.receipt.scan_product`、`pda.receipt.scan_lot_or_serial`、`pda.receipt.set_quantity`、`pda.receipt.confirm`。只有完成上述部署源码核查后，才能绑定到确切 Odoo 方法，不在本报告中臆造方法名。

**验收标准**：同一个 TV-01-A Runtime 和相同 `ScanInput`/`RecordList`/`ActionBar`；JSON 定义产品扫描、条件 lot/serial 与数量组件、明细 bindings 和事件；没有 package scan/page condition；后端拒绝重复/不匹配 lot、序列号错误、超需求数量和无效 picking；确认通过后正常生成库存结果；无专用作业 JS/XML；运行时服务端权限与 `button_validate`/相应库存校验保持有效。前述后端接口核实未完成前，验收状态应记 **Blocked/Not verified**。

### TV-01 公共验收

| 检查项 | TV-01-A | TV-01-B |
|---|---|---|
| 单一 Runtime / 基础组件 | 必须 | 必须 |
| 手写 JSON 定义 page、binding、event | 必须 | 必须 |
| Business Action Registry allowlist | 必须；实现新基础 registry 后再跑 | 必须；依赖非托盘 backend contract 核实 |
| 每个作业单独 JS/XML | 不允许 | 不允许 |
| 后端库存校验/权限/事务 | 必须通过负例验证 | 必须通过负例验证 |
| 当前源码可直接闭环 | 业务链路具备；Runtime/registry 未有 | 否；需先核查 native barcode 接口 |

TV 阶段允许手工配置 JSON，Builder 的拖拽/属性编辑不属于验收前置。TV 的目的首先是证明两个实体模型可以通过同一个运行时/组件协议编排，而不是证明现有业务覆盖率已齐备。

## 8. 技术风险与待验证事项

1. **当前只有托盘链路闭环**：入库库位分配、出库、移位、盲盘的自定义作业大多以 package/pallet 为上下文；Builder 不能默认 `pallets[]` 存在。`stock_barcode_lite_scan_service.py`、outgoing service、内部移位和 blind count 模型都给出此证据。
2. **非托盘业务入口未确认**：native 模式字段存在，但本工作区未包含上游 `stock_barcode` 实现。需在部署 Odoo 源码与实际 picking/operation type 上核实其持久化接口，不能把原生 client action 当作可复用 server action。
3. **前后端 Action tag 命名不匹配**：`stock_barcode_lite/views/menu.xml` 里的 `stock_barcode_lite_inbound`、`stock_barcode_lite_outbound_whole` 等 tag 与 core `main.js` 注册的 `wd_barcode_lite_core_inbound`、`wd_barcode_lite_core_outbound_whole` 等不同；当前 addons 搜索未发现对应前一组注册。需部署环境核实是否有工作区外的注册代码，否则旧入口不通。[菜单](../addons/stock_barcode_lite/views/menu.xml)、[core 注册](../addons/wd_barcode_lite_core/static/src/js/main.js)。
4. **`sudo()` 与 allowlist**：若 runtime 能调用任意 Odoo model/method，用户可以通过配置越权读写。现有 service 中存在 sudo 搜索/读写；新 action adapter 必须在 sudo 前验证权限、当前用户、company/warehouse 和 record 归属，且每个 action key 独立声明 scope。
5. **结果协议差异**：入库、出库、内部移位、盲盘的返回字段和 `next_step` 命名不统一。先通过 adapter 归一化，不要大范围改已有服务造成回归。
6. **client action registry 不是 Business Action Registry**：Odoo `registry.category("actions")` 解决的是 action tag -> OWL 页面。它不校验 Python 方法调用；当前前端各自硬编码 `orm.call(model, method, args)`。两个 registry 概念必须分开。
7. **模式选择存在多轴**：项目的 native/custom、known/unknown、package generation 互相独立。配置选择器需明确 handling mode、项目模式适用性和兼容矩阵。
8. **离线/同步未被现有代码证明**：参考图片展示 online/cache/sync，但已读到的 PDA 代码是在线 ORM RPC；未发现跨操作通用离线队列/冲突解决能力。离线支持会牵涉暂存、幂等、版本冲突和回写，不纳入 TV-01 的默认为已有能力。
9. **性能和列表刷新**：`scan_state` 可包含 pallets/products 列表，每次扫码重建状态可能随单据明细膨胀；Runtime 应评估分页/局部 patch，但必须保留业务结果正确性。相关构造见 `get_incoming_scan_state`、`get_outgoing_scan_state`。
10. **action tag 问题之外仍需跑真实 TV**：静态阅读无法验证安装后的 asset 顺序、数据库 ACL、用户组、产品追踪配置、package policy、stock reservation 和设备扫码枪行为。报告没有运行测试，所有部署依赖结论需经 TV 验证。

## 9. 源码阅读清单

- 配置与页面入口：[`stock_barcode_lite/__manifest__.py`](../addons/stock_barcode_lite/__manifest__.py)、[`stock_barcode_lite/views/menu.xml`](../addons/stock_barcode_lite/views/menu.xml)、[`wd_barcode_lite_core/static/src/js/main.js`](../addons/wd_barcode_lite_core/static/src/js/main.js)
- 通用扫码基类：[`wd_barcode_lite_core/static/src/js/base_barcode_page.js`](../addons/wd_barcode_lite_core/static/src/js/base_barcode_page.js)
- 入库状态机：[`wd_barcode_lite_core/static/src/js/inbound_flow.js`](../addons/wd_barcode_lite_core/static/src/js/inbound_flow.js)、[`wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py)
- 出库状态机：[`wd_barcode_lite_core/static/src/js/whole_outbound.js`](../addons/wd_barcode_lite_core/static/src/js/whole_outbound.js)、[`wd_barcode_lite_core/static/src/js/disassembly_outbound.js`](../addons/wd_barcode_lite_core/static/src/js/disassembly_outbound.js)、[`wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py`](../addons/wd_barcode_lite_core/models/stock_barcode_lite_outgoing_scan_service.py)
- 内部移位：[`wd_barcode_lite_core/static/src/js/internal_transfer.js`](../addons/wd_barcode_lite_core/static/src/js/internal_transfer.js)、[`wd_barcode_lite_core/models/pda_internal_transfer.py`](../addons/wd_barcode_lite_core/models/pda_internal_transfer.py)
- 盲盘：[`blind_stock_count/static/src/js/blind_stock_count.js`](../addons/blind_stock_count/static/src/js/blind_stock_count.js)、[`blind_stock_count/models/blind_stock_count.py`](../addons/blind_stock_count/models/blind_stock_count.py)、[`blind_stock_count/models/blind_stock_count_line.py`](../addons/blind_stock_count/models/blind_stock_count_line.py)
- Builder 设计模式：[`eh_board/static/src/registry.js`](../addons/eh_board/static/src/registry.js)、[`eh_board/static/src/add_item_dialog.js`](../addons/eh_board/static/src/add_item_dialog.js)、[`eh_board/static/src/grid.js`](../addons/eh_board/static/src/grid.js)、[`eh_board/lib/registry.py`](../addons/eh_board/lib/registry.py)、[`eh_board/models/eh_board_layout_version.py`](../addons/eh_board/models/eh_board_layout_version.py)

