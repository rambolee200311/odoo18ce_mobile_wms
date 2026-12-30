# TV-03 Business Method 映射

此表区分源码实现、当前 Registry 注册与本轮是否实际调用。数据库 `pda_tv01`，Odoo `127.0.0.1:8071`。`worlddepot`、`stock_barcode` 与 `wd_barcode_lite_core` 已安装；`stock_barcode_lite` 未安装且按当前指令不再尝试安装或追查。

| PDA 能力 | 业务模型 | 源码方法 / 调用 | 当前可执行 | 处理 |
| --- | --- | --- | --- | --- |
| Plan 读取 | `world.depot.inbound.order` 及其计划产品行 | 受控 ORM 只读映射；Order 产品按 `pallets × child.quantity` 汇总 | 是（admin ACL 需使用已授权操作账号核实） | 限定 project、owner、状态与当前用户权限；不任意暴露搜索域 |
| 来源单据确认 | `world.depot.inbound.order` | `action_confirm()` (`addons/worlddepot/models/inbound_order.py`) | 是 | 保留项目必填条件及原生校验；不是最终库存 Validate |
| 创建真实收货 | `world.depot.inbound.order` → `stock.picking` / `stock.move` / `stock.move.line` | `action_create_stock_picking()` (`addons/worlddepot/models/inbound_order_create_piking.py`) | 是 | 标准业务生成器；确认其预生成 package/quantity 行，不把其当作扫码验收 |
| 通用入库扫描 | `stock.barcode.lite.scan.service` | `process_incoming_scan_barcode(code, picking_id, current_location_id, current_package_id, current_product_id)` | 是，`wd_barcode_lite_core` 已安装 | TV-03 调用它处理现有 picking / location / package / serial 上下文，消费 `success/type/next_step/current/action` 返回；普通产品数量 Fact 仍使用受控业务入口 |
| 旧 PDA Actual Inbound 扫描/确认 | WorldDepot inbound order、`inbound.actual.*` | 源码可见但未安装的 `stock_barcode_lite` wizard/method | 否；本轮不调用 | 不作为 TV-03 前置、不恢复旧 PDA |
| 真实 Fact 读取 | `stock.picking` / `stock.move.line` / `stock.lot` / `stock.quant.package` | TV-03 授权只读 ORM 快照适配 | 是 | Fact 来源是真实业务记录；Plan/Fact 字段结构不同，比较投影按产品及 LOT/SN 维度计算 |
| 真实收货事实保存/编辑/删除 | `stock.move.line` | TV-03 受控 `pda.tv03.integration.action_save_inbound_fact/action_update_inbound_fact/action_delete_inbound_fact` | 已实现；后端 CRUD 测试通过，浏览器主流程覆盖保存/Validate | WorldDepot 未提供本轮所需 PDA Fact 编辑接口；页面不直接调用 CRUD；服务端限定 picking、计划产品、tracking、数量、LOT/SN 并在 ORM 事务内写真实 move line。浏览器删除本轮未单独验证 |
| 整票库存 Validate | `stock.picking` | `button_validate()`，WorldDepot override 调 `_check_quantity()` 后再调用 Odoo 标准流程 | 是 | 实际过账后核对 `stock.quant` 与入库单 status；若返回 wizard/action 则据业务规范处理，不伪造成功 |
| TV-03 托盘绑定 | `stock.move.line.result_package_id` / `stock.quant.package` | 新增 `pda.tv03.integration.action_bind_inbound_product_to_package` | 已实现；后端与浏览器、真实 quant 核验通过 | WorldDepot 已有入库单与计划 package 创建，但未提供 PDA 实际重绑 method。TV-03 方法检查未完成/无 LOT-SN 的事实、跨 picking package 及已有 quant 后，将事实绑定到真实 package；在收货 Validate 后 Odoo 18 move line write 同步真实 quant package。不使用模拟 Fact 模型 |
| Package 条码/位置更新 | `stock.quant.package` / `stock.move.line` | 已安装的 `wd_barcode_lite_core` 扫码服务；另有 WorldDepot `stock.package.destination.process()` / `update_pallet` 控制器代码 | 部分 | 后者是 stock_barcode 包装目标 UI 端点，不是 Actual Pallet 业务流程；只调用符合本轮数据语义的方法 |
| 货主 A/B 配置隔离 | `project.project.owner` / inbound order | 两个 JSON 配置使用独立 project/reference 参数，server adapter 再次核对 order.project 与 user access | 已通过浏览器验证 | 页面配置不是授权来源；服务端入口检查操作组、project allowed users 和记录权限 |
| 分离 / 复合 SN 标签 | 产品 / `stock.lot` / move line | A 页面逐项扫描；B 页面用 `tv03_product_sns` parser 解析复合码并调用注册 ORM 批量动作 | 浏览器验证通过；Hoot parser suite 本轮未运行 | Parser 只解析。服务端对产品、订单、序列、重复值与计划数量复核；多 SN 一批事务全成全败；非法混合批次不留下部分 Fact |
| 入库作业锁 | WorldDepot inbound order | TV-03 本轮未增加单据级独占 token / 锁方法 | 未验证 | Builder TV-02 的实验锁证据不等价于真实 WorldDepot 单据互斥锁 |

## 映射与复用规则

1. `model.method` 仅经 Action Registry 暴露；Registry 限定模型、方法、参数类型、允许组和输入/输出映射。
2. 直接复用已安装的 `action_confirm`、`action_create_stock_picking`、Barcode Lite Core `process_incoming_scan_barcode` 与 `stock.picking.button_validate`。
3. 需要真实写入但没有已安装业务扫描入口时，TV-03 可加窄服务 Method；不开放页面任意 ORM CRUD，不重建 Plan/Fact 数据模型。
4. `stock_barcode_lite` 旧 PDA 专有方法不安装、不调用、不作为完成前置；实际托盘绑定由 TV-03 独立 ORM 适配验证。
