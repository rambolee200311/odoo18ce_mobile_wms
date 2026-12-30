# TV-03 真实业务集成验证计划

**状态**：已完成执行；结论及未覆盖项见 [最终报告](tv03_technical_validation_report.md)。  
**环境**：复用现有非生产 Odoo 数据库 `pda_tv01`，HTTP `127.0.0.1:8071`。不创建或删除数据库。此前生成的 `pda_tv03` 保留但停止使用。  
**边界**：可安装真实业务流程所需模块及依赖；Runtime 核心本身不依赖 `stock_barcode`。不修改既有 WMS addon 源码，不连接生产库。

执行记录补充：一次回归命令误用本机 PostgreSQL `5555`，在另一实例创建了空的同名 `pda_tv01` 后因 addon path 不全而退出。发现后立即停止使用且未删除；本轮最终自动化、数据库核对及浏览器结果全部来自原 Odoo 实例的 PostgreSQL `55432`。

## 1. 执行原则

- 复用现有 `pda_tv01` 的 WorldDepot、TV-01/02、用户、仓库、产品、货位及跟踪主数据；只补本轮专用测试单据/数据，初始化脚本必须幂等。
- 先通过源码和实际 ORM Registry 确认方法、字段、模块状态，再配置 Action。对未安装或运行时不存在的方法不宣称复用。
- Plan 使用 `world.depot.inbound.order`；实际收货 Fact 使用 `stock.picking` / `stock.move.line`；不新建统一 Plan/Fact 仓储模型。
- Business Method 由受控 Registry 调用。只有真实业务接口缺失时才在 TV-03 addon 中加窄适配，并保留 Odoo 事务、ACL、记录规则及原生业务约束。
- 不重跑已通过且未受本轮改动影响的 TV-01/TV-02 完整场景；本轮修改触及 Runtime 前端或 Action Executor 时才针对性回归。

## 2. 当前环境基线（已检查）

| 项目 | 当前观察 |
| --- | --- |
| 数据库 / 服务 | `pda_tv01`，8071 正在运行 |
| 已安装业务/条码模块 | `worlddepot`、`stock_barcode`、`web_mobile`、`product_expiry`、`wd_barcode_lite_core`；TV-03 直接使用这些现有模块 |
| WorldDepot 测试资产 | 复用 TV-02 仓库、产品、用户；已通过幂等脚本补充两个 owner/project 及 TV-03 入库单 |
| `stock_barcode_lite` | 未安装；按最新范围不再尝试安装、不追查依赖链、不作为 TV-03 前置 |
| 适配策略 | WorldDepot 没有本轮所需的 PDA Fact 编辑/托盘重绑入口时，由 TV-03 实验模块新增窄 ORM Method，写真实 `stock.move.line` 与 `stock.quant.package`，并保留标准 `button_validate()` 库存过账 |

详见 [源码分析报告](tv03_source_analysis_report.md) 和 [Method 映射](tv03_business_method_mapping.md)。模块安装结果以最终记录为准。

## 3. 实施步骤

1. 记录当前 Runtime 冻结文件 SHA-256；TV-03 只改实验 addon、测试脚本和报告。
2. 以 pda_tv01 Registry 和源码完成 WorldDepot、`stock.picking`、`wd_barcode_lite_core` 已注册方法映射；旧 `stock_barcode_lite` 不作为范围或前置。
3. 调用 pda_tv01 已安装的 WorldDepot、标准库存及 Barcode Lite Core 方法；缺口在 TV-03 独立 addon 中补充服务端适配。
4. 在 pda_tv01 运行幂等初始化脚本，复用主数据并增加 owner/project/订单与 tracking 测试值；库存变更只通过本轮真实 picking 的业务 Validate 发生，不直接创建/修改 `stock.quant`。
5. 安装/升级 TV-03 独立 addon；用两个数据库 JSON 配置加载货主 A 分离标签、货主 B 复合标签。调用已注册业务方法与 TV-03 适配方法；返回值映射到通用 Runtime。
6. 自动化验证有效入库 Fact、LOT/SN、批次 SN 全成全败、非法计划产品、数量上限、托盘 package 重绑、Validate 与 ORM 结果；任何库存过账均只针对本轮测试订单。
7. 用内置浏览器在 8071 完成可执行的真实 PDA 流程；保存截图并通过 ORM 再核对订单、picking、move line、package、lot、quant 与状态。
8. 对未在 Registry 的旧 PDA 服务不作调用或复用声明；不以模拟 Fact 或源码存在代替真实业务验证。
9. 完成 TV-03 后端 suite、真实浏览器 E2E、TV-01/02/03 合并后端回归及 Runtime SHA-256 复核。Hoot 测试资产 bundle 已修正并升级，但真实 Odoo `/web/tests` 页面未显示测试列表/执行结果，前端 parser 用例未记为通过。

## 4. 验证场景

### A. 真实入库验收

`world.depot.inbound.order.action_confirm()` → `action_create_stock_picking()` → Runtime 扫码/业务适配更新真实 `stock.move.line` → `stock.picking.button_validate()` → ORM 核对过账及 WorldDepot 入库状态。

先检查 `action_create_stock_picking()` 预建行的产品、数量、Lot 和 package 语义。若订单计划生成的 package/行无法表达实际扫码，TV-03 适配只能在真实 move line 上受控调整，并需确保原生 Odoo / WorldDepot Validate 接受；不把订单确认当作库存 Validate。

### B. 真实托盘绑定

WorldDepot 当前未提供本轮 PDA 托盘重绑 Method。TV-03 独立 addon 以真实 `stock.move.line` 的 `result_package_id` 和真实 `stock.quant.package` 实现受控重绑；序列/批次/数量必须已有有效 Fact，包裹不能属于另一单据或含无关库存。收货整票仍调用已安装的 `stock.picking.button_validate()`，由标准库存事务过账。Validate 后 package 归属通过真实 move lines/quants 核对。

### C. 货主与标签差异

分别以真实订单/项目参数加载两个数据库 JSON 配置。货主 A 用产品码后续扫码 SN；货主 B 通过已配置 parser 从复合标签取出产品与多 SN。Parser 只转换输入；授权、货主/订单范围、重复 SN、批量全成全败及持久化由服务端方法处理。

## 5. 验收证据

- 真实安装态、Registry 方法与 ACL / 记录规则核对。
- TV-03 addon、两份 JSON 配置、幂等初始化脚本、自动化测试和原始日志。
- 浏览器截图及完整操作记录；ORM 核对真实业务表与库存结果。
- 安装失败需记录精确异常、依赖树和源码依据；不得把源码检查/后端测试说成浏览器验收。
- Runtime SHA-256 前后对比；每项结论标为“通过 / 部分通过 / 阻断 / 未验证 / 失败”。

## 6. 执行结论

- 两个 owner 的分离/复合标签真实入库、整票 Validate、计划/事实对比及 package 重绑通过浏览器与 ORM 核验。
- TV-01/02/03 合并后端回归 27 个实际测试方法 0 failed / 0 errors；两份 JSON 和 Python 语法检查通过。
- Hoot bundle 改用 Odoo 18 `web.assets_unit_tests`，模块升级到 `18.0.1.0.10`；`/web/tests?debug=assets&module=pda_wms_builder_tv03_extension` 未显示任何测试结果，因此 parser Hoot 未验证。
- Runtime 7 个冻结文件 SHA-256 全部与基线相同。
- 本轮没有实现/验证 outbound；WorldDepot 可用，因此没有创建替代 `inbound.order` 或 `outbound.order` 模型。
- WorldDepot 单据级双用户锁、浏览器 Fact 删除和物理 PDA 扫码未完成，见最终报告；Hoot 页面未返回 parser 用例结果。
