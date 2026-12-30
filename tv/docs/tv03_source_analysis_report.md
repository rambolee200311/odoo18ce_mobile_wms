# TV-03 源码分析报告

**日期**：2026-12-29  
**目标环境**：现有非生产 `pda_tv01`，`127.0.0.1:8071`。不创建新数据库；此前准备的 `pda_tv03` 已停止使用并保留。  
**基线**：[设计基线](../../docs/PDA_WMS_Builder_Design_Baseline_v1.0.md)、[Plan / Fact 设计 v1.1](../../docs/PDA_WMS_Builder_Plan_Fact_Design_v1.1.md)、[测试主数据](../../docs/PDA_WMS_TV_Master_Data_v1.0.md)、TV-01/TV-02 最终报告。

## 1. 边界修正与运行态

Runtime 与 WMS 业务依赖是两条不同边界：TV-01 Runtime Action Executor 不需要在核心包中依赖 `stock_barcode`；但真实 WMS addon 可以依赖它，本轮也允许安装真实集成所需模块。

在 pda_tv01 的 ORM 中查到 `stock_barcode`、`wd_barcode_lite_core`、`product_expiry`、`web_mobile`、`worlddepot` 均为 `installed`；`stock_barcode_lite` 尚为 `uninstalled`。因此不能再说官方模块被禁止或不可安装。已有扫码核心模型 `stock.barcode.lite.scan.service` 已注册。

对 `stock_barcode_lite` 曾有一次安装尝试，报 `Model 'wd.vas.outbound.palletization' does not exist in registry`。这与 `stock_barcode` 是否安装无关。按最新执行指令，本轮停止安装该旧 PDA addon，不继续追查它的依赖链，也不将其作为 TV-03 前置。早先为试装而临时安装的 `wd_warehouse_value_add` 已恢复为 `uninstalled`。本轮只使用既有 Registry 的 WorldDepot、stock 及 Barcode Lite Core；未注册的旧 PDA 方法不调用。

## 2. 业务模型与真实调用链

入库单模型是 `world.depot.inbound.order`，不是通用名 `inbound.order`。Plan 由其 `inbound_order_product_ids` 及下级 `inbound_order_product_pallet_ids` 表达，行数量按 `pallets × product-line.quantity` 汇总。

WorldDepot 提供以下已安装链路：

1. `world.depot.inbound.order.action_confirm()` 校验项目/货主、容器号、项目配置要求的来源文件、日期及产品行，然后将单据由 `new` 置为 `confirm`。源码：`addons/worlddepot/models/inbound_order.py`，`action_confirm`。
2. `action_create_stock_picking()` 要求订单已确认，创建关联订单、项目及货主的 `stock.picking`、`stock.move`、`stock.move.line` 和 package。订单计划可能预生成已装数量行、包装和 Lot/SN 占位行；它不是 PDA 扫描 Fact API。源码：`addons/worlddepot/models/inbound_order_create_piking.py`。
3. `stock.picking.button_validate()` 先经过 WorldDepot `_check_quantity()`，再进入标准 Odoo 过账；成功时更新关联入库订单状态/日期。源码：`addons/worlddepot/models/my_stock.py`。

TV-03 的实际 Fact 应落在 `stock.picking` 及其 `stock.move.line`；验证时再核对 `stock.quant`。WorldDepot 没有单独的 PDA 收货事实模型。

## 3. 扫码与托盘业务资产

`wd_barcode_lite_core` 已安装，声明 `stock.barcode` 的扫码业务服务 `stock.barcode.lite.scan.service.process_incoming_scan_barcode(code, picking_id=False, current_location_id=False, current_package_id=False, current_product_id=False)`。其返回对象通过 `build_scan_result` 包含 `success/type/barcode/message/next_step/current/action` 等信息。源码：`addons/wd_barcode_lite_core/models/stock_barcode_lite_scan_service.py`。此方法具备入库单、库位、package 及 serial 上下文扫描处理；它不是通用产品/LOT 收货持久化完整接口。产品数量、项目计划、记录规则仍需对应业务接口或窄适配处理。

同一核心服务对 package 位置扫描会检查 picking 类型/状态、内部库位及当前 picking 的 move lines，并将位置更新到 move lines；序列上下文会校验剩余 serial 数、重复标签及可识别 LOT。TV-03 Action 调用该现有服务处理支持的库位、package 和 serial 场景；产品/LOT 的收货事实写入用 TV-03 受控方法补齐，不另造通用扫码引擎。

`stock_barcode_lite` 磁盘源码包含入库验收及实际托盘绑定：`inbound_order.py` 中 actual inbound confirmation 方法；`inbound_unknown_pallet.py` 中 `world.depot.inbound.order.actual.pallet*` 模型、`process_actual_pallet_binding_scan/validate/edit/void`。这些代码尚未安装进入当前 Registry，不能作为本轮已调用 Method。其实际托盘工作流会在订单确认和 picking 创建前保存实际托盘、产品和 LOT/SN，并由订单级校验及创建 picking 方法继续执行；它与“已过账 Fact 后任意重写 move line”不是同一语义。

另有 `worlddepot/models/my_package_barcode.py` 对 `stock.package.destination` 的扩展和 package 条码端点，但它继承 `stock_barcode` 控制器并直接赋予 package；不能将它误称为 WorldDepot 的 Actual Pallet Binding 工作流。

## 4. 运行态证据与模块边界

本次 ORM 检查：`pda_tv01` 中 `worlddepot`、`stock_barcode`、`wd_barcode_lite_core`、`product_expiry`、`web_mobile` 已安装；`stock_barcode_lite` 未安装；TV-03 addon 已独立安装。早期依照之前范围试装时，Community/Enterprise addons 顺序不兼容经调整后，`stock_barcode_lite` 仍因缺失 `wd.vas.outbound.palletization` 基类失败。用户随后明确要求停止旧 PDA 安装及依赖追查，本轮不再试装；该失败只作为“未调用旧模块”的背景事实，不构成 TV-03 业务验证前置。

WorldDepot、`stock_barcode` 和 `wd_barcode_lite_core` 现有模块可以支撑本轮；旧 `stock_barcode_lite` 不再安装、不再追查依赖、不作为集成条件。本轮的实际托盘绑定由独立 TV-03 适配方法在真实 stock 记录上完成并核验。

## 5. Runtime 与适配边界

TV-01 的 `pda.runtime.action` 负责已注册方法的权限、参数 Schema 和受控 ORM 调用；TV-02 页面配置位于 `pda.tv02.page`。Runtime 不应为 inbound、pallet 或 barcode 加业务分支。

适配只允许把 WorldDepot/Picking 数据映射到 Runtime schema、校验作业所属项目/货主和当前单据、按真实业务流程编排已安装方法，并在现有业务接口确实缺少必要入口时执行事务内的窄补充。页面配置不得任意调用 `stock.move.line.create/write/unlink`。适配不能复制不可用的 Actual Pallet 算法或虚构它已经运行。

## 6. 当前结论

真实入库单确认、真实 picking 创建、Barcode Lite Core 扫码与标准库存 Validate 在当前 Registry 可用。WorldDepot 已安装，故本轮不创建同名 `inbound.order` / `outbound.order` 替代模型。WorldDepot 不提供本轮所需的 Actual Fact 编辑/托盘重绑 Method；TV-03 addon 以窄 ORM 服务实现真实 `stock.move.line` / `stock.quant.package` 更新，不建模拟 Fact 表，不改 Runtime 或现有 WMS 源码。实际浏览器和 ORM 证据、未验证范围见 [TV-03 最终报告](tv03_technical_validation_report.md)。
