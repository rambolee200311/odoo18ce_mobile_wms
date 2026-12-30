# TV-03 浏览器 E2E 与 ORM 核验记录

**环境**：非生产 `pda_tv01`，Odoo `127.0.0.1:8071`。复用原数据库和 WorldDepot，不新建数据库、不安装旧 PDA addon。  
**结果**：两个货主的真实入库收货、整票 Validate 及真实库存托盘重绑均在浏览器完成；随后通过 ORM 查询实际单据和库存明细核验。

## 1. 订单与配置

| 页面 / 货主 | WorldDepot 入库单 | 实际 Picking | 标签流程 | 状态 |
| --- | --- | --- | --- | --- |
| Owner A / `TV03-C001` | `TV03-REC-A-002` | `PDAW/IN/00019` | 产品码后分别扫描 SN | `done` |
| Owner B / `TV03-C002` | `TV03-REC-B-002` | `PDAW/IN/00018` | 复合标签一次包含产品码和多个 SN | `done` |

两页面均从数据库中的 TV-03 JSON 定义加载：`tv03_inbound_separate`、`tv03_inbound_composite`。实际计划来源是 `world.depot.inbound.order`，Fact 来源是其关联的 `stock.picking` / `stock.move.line`；没有创建模拟 Fact 表。

## 2. 浏览器操作记录

### Owner A：分离标签

1. 打开 `TV03-REC-A-002`，确认服务端返回的产品计划和三个 tracking 方式。
2. 扫描实际内部库位 `PDAWINPUT`，由已安装 `stock.barcode.lite.scan.service.process_incoming_scan_barcode` 识别库位并设置当前收货上下文。
3. 扫描产品 `TV-BC-SN01` 后分别扫描计划序列号 `TV-SNA-03`、`TV-SNA-04`；扫描不属于该单计划的 `TV-SNA-07` 被服务端拒绝。
4. 扫描 LOT 产品 `TV-BC-LOT01` 和批次 `TV-LA-02`，录入数量 5；扫描数量管理产品 `TV-BC-QTY01`，录入数量 3。
5. 托盘绑定后执行 Validate。界面显示实际产品、批次/序列、数量及托盘信息。
6. 重新打开已完成单据，分别选择 SN、LOT 和数量产品，将已过账货物重绑到三个实际 package；普通 Odoo 18 `stock.move.line.write(result_package_id)` 同步其真实 quant package 归属。

### Owner B：复合标签

1. 打开 `TV03-REC-B-002` 并扫描 `PDAWINPUT`。
2. 扫描复合码 `TV-BC-SN01|TV-SNA-05,TV-SNA-06`；配置 parser 解析产品及两条 SN，ORM 批量动作校验后一次性保存。
3. 复合码中包含未计划序列 `TV-SNA-07` 时整批拒绝；重复 SN 批次也被拒绝，已保存 Fact 保持不变。
4. 扫描 LOT 产品及 `TV-LA-04`，录入数量 5；录入数量管理产品 `TV-BC-QTY01` 数量 3。
5. 将本票实际货物绑定到 `TV03-UI-B-PALLET-01`，执行 Validate，并在真实 picking 完成后再次读取 Fact。

两个页面在 Runtime 中使用相同的组件/事件/ORM Action 执行机制。分离标签和复合标签差异由页面 JSON/parser 配置表达，没有场景专用 JS/XML 页面。

## 3. ORM 与库存核验

核验对象为 WorldDepot 入库单、关联 picking、move lines、package、lot 和 `stock.quant`：

| Picking | 实际产品事实 | Validate 后实际数量 | 最终 package 核验 |
| --- | --- | --- | --- |
| `PDAW/IN/00019` | SN 产品 `TV-SNA-03`、`TV-SNA-04` 各 1；LOT `TV-LA-02` 数量 5；数量管理产品数量 3 | SN 2 件、LOT 5 件、数量管理 3 件 | 三类产品分配至 `TV03-POST-E2E-A-PALLET-01/02/03`；move lines 与正库存 quants package 一致 |
| `PDAW/IN/00018` | SN 产品 `TV-SNA-05`、`TV-SNA-06` 各 1；LOT `TV-LA-04` 数量 5；数量管理产品数量 3 | SN 2 件、LOT 5 件、数量管理 3 件 | 已完成实际 package `TV03-UI-B-PALLET-01`；move lines 与正库存 quants package 一致 |

两票的 `stock.picking.state` 均为 `done`。Lot/SN 产品的实际 tracking 维度与 move lines 对应；Fact 明细同时保留库位、托盘、产品、LOT/SN 和数量。Plan 与 Fact 的产品数量汇总相符，序列维度没有漏项或计划外序列。批次全成全败用例另由自动化测试对 ORM 事务结果断言。

已完成浏览器删除的 TV-03 特定 Fact CRUD 回归在自动化测试中执行；本轮浏览器主流程的删除入口没有独立的交互验收步骤，因此“浏览器删除 Fact”标为未验证。

## 4. 页面截图

Owner A 完成收货、显示真实 Fact 的页面：

![Owner A 已完成入库页面](screenshots/tv03_customer_a_receipt_done.png)

Owner B 复合标签完成收货的页面：

![Owner B 已完成入库页面](screenshots/tv03_customer_b_receipt_done.png)

截图由本轮真实 Odoo 浏览器页面保存；较早的 `tv03_customer_b_receipt_done_pre_refresh.png` 为刷新 readonly 页面布局前的版本，不作为最终页面截图。

## 5. 覆盖边界

- 本轮没有调用真实出库订单或执行真实出库；TV-03 当前源分析及验证对象是已安装 WorldDepot 的真实入库模型和托盘绑定链路。WorldDepot 已安装，因此没有另建同名 inbound/outbound 替代业务模型。
- 本轮没有做不同 PDA 操作员的互斥锁竞争/失效 token 恢复。TV-02 已覆盖 Builder 实验作业锁，但它不等于已证明 WorldDepot 入库单的并发锁。
- UI 使用键盘输入扫码值并按 Enter；未连接实体 PDA、扫码枪或相机。
- 浏览器批量 SN 的全成全败、重复拒绝与计划外 SN 拒绝有实际 E2E 路径；数量守恒、真实 quant/package 对应由 ORM 读取核验。
