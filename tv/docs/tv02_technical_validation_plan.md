# PDA WMS Builder — TV-02 技术验证方案

**基线**：`docs/PDA_WMS_Builder_Design_Baseline_v1.0.md`、`docs/PDA_WMS_TV_Master_Data_v1.0.md` 及本轮任务调整。遇到基线第 11、12 节与本轮 TV-01 / TV-02 顺序不一致时，以本轮调整为准：TV-01 已按四项 Runtime 冒烟标准结束，立即进入 TV-02。

## 1. 目标与判定原则

使用一个业务无关的 `PdaRuntime`，经两份数据库 JSON 配置完成完整的托盘和非托盘模拟作业。页面必须组合共享的基础组件、WMS 复合组件、可插拔插件和服务端 ORM Method；作业事实以数据库为唯一依据，整个验证不创建或改变 `stock.quant`。

以下内容不是通过依据：单次条码查询、孤立组件显示、前端暂存数量或只运行服务端测试。通过需要两条浏览器作业链走到整票 Validate / 整票取消，并以 ORM 查询核对 Plan、Fact、锁和终态。

## 2. 执行环境与主数据初始化

使用非生产 Odoo 18 CE 数据库 `pda_tv01`。先前置初始化脚本，再创建实验作业和计划：

```bash
PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin shell \
  --shell-interface=python -d pda_tv01 \
  --addons-path=../odoo-18.0/addons,addons,tv \
  --db_host=127.0.0.1 --db_port=55432 --db_user=lijianqiang \
  --no-http < tv/scripts/init_tv02_master_data.py
```

初始化脚本已在该库执行并复跑验证：首次创建 4 个联系人、6 个产品、2 个仓库、5 个内部货位、5 个空托盘、39 条 Lot / SN 和 3 个测试用户；第二次执行均识别为已存在，没有新增重复记录。产品、托盘和 SN 无库存量，执行后对测试产品执行了 `stock.quant` 空集断言。若已存在的保留编码字段冲突，脚本会回滚并报告，不覆盖记录。项目档案在基线中为可选，当前实验作业不依赖项目模型，故未创建。

主数据初始化程序：[`tv/scripts/init_tv02_master_data.py`](../scripts/init_tv02_master_data.py)。脚本创建的测试用户没有密码；登录凭据需在需要实际多用户浏览器操作时通过正常 Odoo 密码设置流程配置。报告不记录密码。

## 3. 模块及调用架构

- `tv/pda_wms_builder_tv01`：TV-01 Runtime、标准组件、服务端 Action Executor；TV-01 本轮仅保留冒烟范围。
- `tv/pda_wms_builder_tv02`：独立实验扩展 addon，依赖 TV-01 和 `stock`，复用相同 `PdaRuntime` action tag 和基础组件；注册 WMS 组件、插件及实验 ORM 模型，不依赖 `wd_barcode_lite_core` 或官方 `stock_barcode`。
- Runtime 核心新增/采用的扩展点只接受通用契约：Component、Action、Condition、Validator、Barcode Parser、Merge Strategy；核心不包含仓库对象名、托盘分支或仓储状态机。
- 两个页面的 JSON 作为数据库中的已发布配置记录读取；配置只选择登记过的插件 key、绑定路径及服务端 Action key。浏览器无权指定 ORM model.method。
- ORM Service 负责识别条码候选、校验当前会话、恢复树节点、写入/修改/删除事实、对比 Plan / Fact、抢占/释放锁、整票验证及取消。

## 4. 数据对象和一致性边界

TV-02 实验模型至少包括作业单、Plan 行、Fact 行、作业锁、数据库配置页面、自定义 JS 插件元数据。Plan / Fact 外键使用初始化的标准产品、货位、package、stock.lot；不扩展或修改真实库存方法。Fact 行支持可重复进入的层级键：

```text
work order + location + optional package + product + optional lot/serial
```

`package_id` 可空，因此非托盘路径没有托盘对象或字段依赖。层级导航状态是可恢复的 UI 上下文；确认后的数量、SN、Lot 归属只从 ORM 事实记录恢复。ORM 写入实施会话 token 检查、事务内重复检测、请求幂等键及并发锁。

Plan 作业单：

| 单据 | 层级 | Plan 数量 |
| --- | --- | ---: |
| `TV-OP-P01` | 货位 → 托盘 → 产品 → LOT/SN/数量 | 136 |
| `TV-OP-N01` | 货位 → 产品 → LOT/SN/数量 | 94 |

Plan 行按主数据文档生成：serial 拆成每 SN 一行、数量 1；lot 使用 product+lot 作为计划键；tracking none 使用 product 和可选托盘/货位作为计划键。Plan 初始化不写库存。

## 5. 扫码、解析及路由

JSON 配置声明 parser 顺序、对象候选路由及当前追踪上下文的未知码处理策略。Barcode Parser 插件只返回标准化 token，不直接读 DOM 或写数据库。服务端识别方法返回候选对象及安全显示信息：库位条码、package name、产品 barcode / default_code、Lot / SN；配置对候选类型设定优先级。没有候选时，仅在存在已识别且 tracking 为 `lot` 或 `serial` 的当前产品时，才把码交给相应复合组件；tracking=`none`、无当前产品及无效产品归属时拒绝。

GS1 插件解析 AI(01)、AI(10) 和分隔符；客户 JSON 多 SN 插件解析基线中的 `product` / `sns` payload。解析得到的整批 SN 先在服务端同事务验证：二维码内互重、现有 Fact 重复、产品归属均通过才整批写入，否则整个事务拒绝且 Fact 不变。

## 6. 产品追踪复合组件

`ProductTrackingInput` 注册于 WMS 组件库，输出规范化 `{product_id, lot_id?, quantity, serials?}`。根据 `product.tracking` 切换输入：

| tracking | Lot/SN | 数量 | 确认策略 |
| --- | --- | --- | --- |
| `serial` | 显示 SN 输入 | 隐藏，固定 1 | 每个 SN 有效后立即服务端保存 |
| `lot` | 显示 Lot 输入 | 显示，必填正数 | 用户确认当前数量后保存/累加 |
| `none` | 隐藏 | 显示，必填正数 | 用户确认当前数量后保存/累加 |

产品切换清除未确认输入，但保留服务端已确认 Fact。组件切换焦点时遵循统一扫码输入管理器；重复 SN 和归属校验由服务端执行。

## 7. 连续作业、锁和状态迁移

- 扫描已有货位、托盘、产品或 Lot 会匹配并恢复对应 Scope；上级切换前必须确认/清除当前未完成输入，不能丢弃静默切换。
- Lot 和数量管理对象重复进入不改变 Fact；确认有效本次数量后由 ORM 以幂等方式累加。SN 重复拒绝。
- 每票一个原子独占锁；另一个用户不能进入。正常退出解锁；刷新/重新登录恢复事实并按会话策略重获锁；主管后台解锁使旧 token 失效。
- Plan/Fact 明细支持实时查询、数量修正和删除；修改后重新读取聚合事实。差异状态显示红色并禁止 Validate。
- Validate 在事务内比较整票 Plan/Fact；一致时整票完成并释放锁，不一致时返回差异、保持可处理状态。取消是整票取消，不能部分取消；模拟取消只处理实验数据并释放锁。

## 8. 插件及数据库 JS 安全验证

新增插件只通过对应 Registry 注册契约与元数据，不应需要改 Runtime 核心。测试将动态注册额外的非 WMS 示例 Component、Validator、Condition、Local Action、Merge Strategy、Parser，并由 JSON 组合验证注册机制。

数据库自定义 JS 仅用于可复用的校验和纯数据转换。执行器使用隔离、无 DOM / ORM / 网络能力的沙箱；由宿主设置时间上限、异常捕获和脚本大小限制。必须验证正常复用、抛错、超时以及尝试网络/DOM访问被拒。不得使用 Runtime 页面上下文中的任意 `eval`，也不得以浏览器校验替代 ORM 业务校验。

## 9. 浏览器 E2E 计划

浏览器用真实 Odoo 登录和初始化数据，逐步记录运行截图及 ORM 核对结果。

**托盘 `TV-OP-P01`**：扫描 A01/P001，采集同托盘的 SN、两个 Lot、数量管理产品；切换 P002 后再返回 P001；对既有 Lot 再确认数量后核对累加；SN 重复应拒绝；切换 A02/P003/P004，完成第二货位数据；用同一单据验证自定义多 SN 批量成功及一 SN 重复整批拒绝；修改/删除 Fact 产生 Plan 差异，确认 Validate 被阻断；恢复 Plan 后整票 Validate；另一个新会话用独立单据验证整票取消。

**非托盘 `TV-OP-N01`**：不扫描 package，B01/B02 直接采集 SN、LOT、数量产品；重入既有对象并核对恢复/累加；完成 Plan/Fact 差异、编辑/删除、Validate 阻断和修正后整票 Validate。额外验证两名操作用户锁竞争、正常解锁、主管后台解锁和旧 token 拒写。

E2E 最后使用 ORM 读取作业单、Fact、状态、锁 token/所有者和库存 quant，保存页面及错误状态截图。账户当前无密码；若需要用两个实际浏览器身份验证锁，先以用户接管完成测试用户凭据设置，再继续 E2E。其他方案、模块和自动化测试不依赖该步骤。

## 10. 自动化验收矩阵

| 分组 | 必须覆盖 |
| --- | --- |
| 插件扩展 | 注册新组件、校验器、条件、动作、合并器和解析器无需 Runtime 核心改动；JSON 可选中并执行。 |
| 配置与绑定 | 两页同一 runtime / registry；响应式显示、禁用、必填、默认值、标题、输入绑定、导航、事件结果分支。 |
| Scope / Match / Resume | location/package/product/lot 多层匹配、重复进入、局部重置、已确认 Fact 保留。 |
| Tracking | serial / lot / none 联动、焦点切换、清空未提交字段、非法数量拒绝。 |
| Fact | LOT 累加、数量修改/删除、SN 防重、请求幂等、批 SN 全成全败及归属校验。 |
| 生命周期 | 锁竞争、失效 token、正常释放、管理员解锁、恢复、Validate 差异阻断、整票完成/取消。 |
| Parser / JS | GS1 和 JSON 多 SN；自定义 JS 正常、跨页复用、异常、超时、无网络/DOM。 |
| 不改库存 | seed 前后及全流程对比测试产品相关 `stock.quant`，必须保持 0 条。 |

## 11. 实际执行状态与停止条件

1. 已完成：TV-01 四项浏览器冒烟，结束 TV-01 页面扩展；独立回归原有 9 个用例通过。最终合并回归再次覆盖 TV-01。
2. 已完成：在非生产库 `pda_tv01` 初始化并复跑主数据；初始化脚本幂等检查通过，测试产品没有 `stock.quant`。
3. 已完成：TV-02 实验模块、两份 JSON 配置、服务端动作及注册机制、后端自动化用例。
4. 已完成：托盘和非托盘作业页面的真实 Odoo 浏览器操作，分别完成整票 Validate 和整票 Cancel；关键结果以 ORM 只读查询核对。
5. 已完成：修复浏览器编辑 Fact 时的 OWL 事件绑定错误、退出后不能重入非活动锁记录的问题，以及序列号批量参数校验；重新升级模块并运行最终回归。
6. 部分完成：TV-02 核心作业可行性通过；数据库 JS Worker 的安全边界攻击测试、扩展 Registry 插件的自动化测试、双用户真实浏览器锁竞争及截图文件导出未完成。详细状态见 [`tv02_technical_validation_report.md`](tv02_technical_validation_report.md)。

核心作业链验证通过不等同 TV-02 所有安全与扩展性验收项通过；未覆盖项完成前，不将实验模块作为生产运行时，也不开始真实库存作业或可视化设计器阶段。

暂不开发可视化设计器、完整 BPM、离线同步或发布管理；不进入真实库存入库/出库/移位业务，也不修改既有 WMS 模块。
