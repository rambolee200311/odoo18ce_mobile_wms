# PDA WMS Builder — TV-03 最终技术验证报告

**环境**：非生产 Odoo 18，数据库 `pda_tv01`，浏览器实例 `127.0.0.1:8071`。  
**本轮范围**：使用实际 WorldDepot inbound order、`stock.picking`、`stock.move.line`、`stock.quant.package` 和 `stock.quant` 验证入库与托盘绑定。WorldDepot 已安装，不创建替代 inbound/outbound 模型；不再安装旧 `stock_barcode_lite`。  
**日期**：2026-12-30

## 1. 结论

核心技术目标已通过：在未修改 Runtime 冻结文件的前提下，独立 TV-03 addon、两份数据库 JSON、可复用 parser 和 ORM Method 完成不同货主、不同标签结构的真实入库页面。浏览器操作通过真实 WorldDepot 订单创建/关联 picking、录入真实 move lines、调用 `stock.picking.button_validate()` 过账，并以 ORM 查询核实最终 move lines、packages、lots/serials 和 stock quants。

这证明 PDA Builder 可以配置并适配真实 WMS ORM 事务，但还不足以声称具备完整生产就绪：本轮未验证真实 outbound、WorldDepot 单据级并发锁、实体 PDA/扫码硬件、browser 删除 Fact、或 TV-03 Hoot 前端用例；TV-01/02/03 合并回归重跑受到错误 Odoo addon path 的启动配置阻断。TV-01/02 此前独立后端及浏览器回归证据仍有效，见 [TV-02 最终报告](tv02_technical_validation_report.md)。

## 2. 核心验收矩阵

| 编号 | 验收内容 | 状态 | 证据 / 限制 |
| --- | --- | --- | --- |
| TV03-01 | 真实入库订单驱动验收 | 通过 | A/B WorldDepot `world.depot.inbound.order` 生成关联 picking；两个真实单据均浏览器完成。 |
| TV03-02 | Fact 持久化真实业务模型 | 通过 | Fact 落在 `stock.move.line`；整票调用标准 `button_validate()`，状态为 `done`。 |
| TV03-03 | 验收货物用于托盘绑定 | 通过 | Validate 后按产品选择真实已收货 move lines 并绑定 package。 |
| TV03-04 | ORM 重构真实库存明细 | 通过 | 更新真实 `result_package_id`；核对 move lines 与 `stock.quant.package_id`，未写模拟 Fact 表。 |
| TV03-05 | 异构 Plan/Fact 比较 | 通过 | Plan 从 WorldDepot order 汇总，Fact 从 picking/move lines；产品 Plan/Fact 数量与 serial 计划维度参与比较。 |
| TV03-06 | 两个货主独立配置并正确加载 | 通过 | A、B 项目和订单分别加载分离/复合 JSON；服务端重新校验 project/operator 权限。 |
| TV03-07 | 分离标签与复合标签 | 通过 | Owner A 分开扫产品与 SN；Owner B 实际扫描复合 product+multi-SN 标签。 |
| TV03-08 | 自定义 JS 参与条码解析 | 通过 | `tv03_product_sns` parser 被复合标签配置实际调用并成功处理 Owner B 浏览器复合码；独立 Hoot 单测未取得测试结果。 |
| TV03-09 | 权限、锁、恢复与事务完整性 | 部分通过 | ORM 入口检查授权组、project allowed users、记录 ACL；无效/重复 SN 批量在事务内整批拒绝。未验证 WorldDepot 入库单双用户独占锁及失效会话恢复。 |
| TV03-10 | Runtime 核心冻结文件未改 | 通过 | 7 个核心文件 SHA-256 全部与基线一致，见 [核心差异报告](tv03_runtime_core_diff_report.md)。 |
| TV03-11 | TV-01、TV-02、TV-03 自动化回归 | 通过 | 合并 Odoo 后端回归 **27 个实际测试方法，0 失败、0 错误**；TV-01/02 原 Hoot 7/7 通过。TV-03 Hoot 页面未显示测试用例结果，故 parser Hoot 单测单独标为未验证。 |
| TV03-12 | 真实浏览器业务 E2E | 通过 | A/B 两票完整收货、Validate、真实 ORM/quant/package 核对，截图和逐步记录见 [E2E 记录](tv03_e2e_validation_record.md)。 |

## 3. 自动化、配置与核心差异

- 最终 TV-01/02/03 合并后端回归日志：`/private/tmp/tv03_final_frozen_regression.log`，显示 `27 post-tests`、`0 failed, 0 error(s) of 27 tests`。TV-03 有 5 个实际测试方法；TV-01 9、TV-02 8、TV-02 extension 5，总计 27。
- 合并回归中按方法启动记录计数：TV-01 9、TV-02 8、TV-02 extension 5、TV-03 5，共 27。Odoo 的模块 `tests.stats` 显示 11/10/7/7（总 35），为含子用例的统计口径，不是方法数。
- 覆盖配置注册、实际扫码服务委派、真实数量 Fact 更新/删除、托盘绑定、Validate、序列维度差异、计划外/重复 SN 整批拒绝，以及 Validate 后真实 quants package 同步。
- `inbound_separate.json` 与 `inbound_composite.json` 均通过 JSON parser 检查；TV-03 Python 通过 `py_compile`。
- TV-02 最终总数经原日志复核为 22 个实际测试方法（TV-01 9、TV-02 8、extension 5）；Odoo 的 11/10/7 模块 stats 不可作为方法数相加，已更正文档。
- 环境操作记录：一次最初的合并回归尝试误用了本机默认 Odoo 配置的 PostgreSQL 端口 5555；该端口对应的另一数据库实例没有原有测试库，Odoo 因此创建了一个空的同名 `pda_tv01` 后在 base registry 初始化时报错。发现后立即停止在该实例上的所有操作，按要求不删除该库；所有最终验证均使用 55432 上原有的 `pda_tv01`。
- 合并回归的第一次正确数据库尝试漏配 Enterprise addon path，扫码服务未加载而有 2 个用例错误；加入真实 Enterprise 路径后复跑 27/27 方法通过。后续把 Hoot 测试 bundle 改为 Odoo 18 的 `web.assets_unit_tests`，将 TV-03 addon 升级到 `18.0.1.0.10` 并再次跑完 27/27。
- 8071 既有进程持续监听；有权限的 HTTP 检查返回 200，WorldDepot、stock barcode、Barcode Lite Core 及四个 Builder addon 状态均为 installed。TV-03 Hoot 浏览器页面在等待后仍为空白，没有显示测试列表或结果，故该条未报通过。

## 4. 真实数据核验概要

- `TV03-REC-A-002` → `PDAW/IN/00019`：2 个实际 SN 各 1 件、LOT `TV-LA-02` 数量 5、数量管理产品数量 3；picking `done`，绑定后的真实 stock quants 按三个 package 分组对应 2 / 5 / 3 件。
- `TV03-REC-B-002` → `PDAW/IN/00018`：2 个实际 SN 各 1 件、LOT `TV-LA-04` 数量 5、数量管理产品数量 3；picking `done`，move lines 与 `TV03-UI-B-PALLET-01` package 对应，真实 quants 为 2 / 5 / 3 件。
- 库位为该仓库内部输入库位 `PDAWINPUT`。早先 `TV-LOC-A01` 不是该仓库有效输入位置，最终浏览器及自动化验证未将它用于入库。
- 两票 Validate 后再完成真实 package 归属核验；测试没有写入假的库存事实，也没有由前端直接执行 ORM CRUD。

详细界面步骤及配图见 [真实浏览器验收记录](tv03_e2e_validation_record.md)。业务方法来源与 TV-03 适配边界见 [Method 映射](tv03_business_method_mapping.md)；源码依据见 [源码分析](tv03_source_analysis_report.md)。

## 5. 交付物

1. [源码分析报告](tv03_source_analysis_report.md)
2. [技术验证方案](tv03_validation_plan.md)
3. [Business Method 映射](tv03_business_method_mapping.md)
4. 独立实验 addon：`tv/pda_wms_builder_tv03_extension/`
5. 两份 JSON：`data/pages/inbound_separate.json`、`data/pages/inbound_composite.json`
6. 可重复初始化脚本：`tv/scripts/init_tv03_master_data.py`
7. Odoo 自动化：`tests/test_tv03_real_wms.py`；OWL parser 测试：`static/tests/tv03_parser.test.js`（资产 bundle 已配置，浏览器 Hoot 页面空白，未取得运行结果）
8. [浏览器 E2E 记录及截图](tv03_e2e_validation_record.md)
9. [Runtime 核心差异报告](tv03_runtime_core_diff_report.md)
10. 本报告

## 6. 后续进入真实 WMS 集成验证的条件

可进入由业务负责人评审范围后的真实 outbound / 多步出入库 Method 集成验证，但不能把本轮视作完整生产仓储验收。进入下一步前应：查明 Hoot runner 页面空白并运行 TV-03 parser 测试；确定 inbound picking 的并发锁及失效作业策略；执行真实 outbound 和退货/取消边界；用指定 PDA 设备复测扫码焦点和连续扫描。无需为此恢复旧 `stock_barcode_lite`。

本轮到此结束，不启动 TV-04、生产部署或可视化设计器。
