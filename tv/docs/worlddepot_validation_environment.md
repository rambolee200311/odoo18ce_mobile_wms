# World Depot PDA 验证环境准备记录

## 环境

- Odoo 18 Community，非生产数据库 `pda_tv01`。
- 安装 `worlddepot` 及其声明的 Community 可用依赖。
- `stock_barcode` 未安装；World Depot manifest 中已移除该依赖。
- `worlddepot/models/my_package_barcode.py` 是依赖官方 Barcode Controller 的可选扩展，已从模型导入入口停用。PDA Builder 使用自己的 Runtime 扫码入口。

## Inventory 设置

| Inventory 功能 | Odoo 设置字段 | 状态 |
| --- | --- | --- |
| 库位（Storage Locations） | `group_stock_multi_locations` | 已启用 |
| 多步路线（Multi-Step Routes） | `group_stock_adv_location` | 已启用 |
| Packages | `group_stock_tracking_lot` | 已启用 |
| Lots & Serial Numbers | `group_stock_production_lot` | 已启用 |
| Product Packagings | `group_stock_packaging` | 已启用 |
| 计量单位（Units of Measure） | `group_uom` | 已启用 |

## 测试仓库与 Project

- 仓库：`PDA WMS Validation Warehouse`（ID 6），代码 `PDAW`。
- 入库路线：三步 `Receipts → Quality Control → Internal Transfers`（供应商到 Input、Input 到 QC、QC 到 Stock）。
- 出库路线：三步 `Pick → Pack → Delivery Orders`。
- Project：`PDA WMS Business Integration Test`（ID 3），使用测试货主 `TV Pallet Customer`、测试商品类别、该专用仓库及对应第一步入库/出库 picking type。
- Project 扫码模式设为 `custom`，允许 TV-02 的 PDA 操作员 A、B 和主管测试用户访问。
- 尚未创建入库/出库单，也未 Validate 任何库存操作；测试商品库存保持未动。
- Odoo Web 已恢复运行：`http://127.0.0.1:8071/web/login` 返回 HTTP 200。

环境由幂等脚本 [`setup_worlddepot_test_project.py`](../scripts/setup_worlddepot_test_project.py) 准备。

## 已知安装限制

World Depot 安装成功，但 Odoo 记录了代码兼容性警告，其中 `world.depot.outbound.order.pack.product.lot_id` 声明的 comodel `stock.production.lot` 在当前 Odoo 18 registry 中不存在（当前模型为 `stock.lot`）。这不阻止模块安装，但后续验证出库包装明细时应先确认该字段功能；本次准备没有改写仓储业务逻辑。
