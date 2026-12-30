# TV-02 补充技术验证方案

## 目标

在冻结 TV-01 Runtime 的情况下，证明独立 Odoo addon 能新增基础组件、复合组件及 Validator / Condition / Local Action / Merge Strategy / Barcode Parser / ORM Action，并由数据库 JSON 页面组合为盘点作业。补验 JS 脚本隔离边界、双用户锁的真实浏览器路径、OWL 前端测试和截图归档。

## 环境和安全

- Odoo 18 CE 非生产数据库 `pda_tv01`，HTTP `127.0.0.1:8071`。
- 复用已初始化主数据；盘点实验模型只保存独立 count plan/fact/lock，不操作 `stock.quant`。
- 通过本地 Odoo shell 设置三个已有测试用户的临时密码：`tv.operator.a`、`tv.operator.b`、`tv.supervisor`。密码不进入仓库、测试代码、日志或报告。
- 双用户 UI 用两个不同浏览器站点会话，实际登录后进行竞争、释放、后台解锁、失效 token 拒写、重入恢复。

## Runtime 冻结

工作区不是 Git checkout（`git rev-parse`/`.git` 检查无仓库元数据），因此不存在可引用的提交 SHA。冻结基线改用 [`runtime_core_freeze_baseline.sha256`](runtime_core_freeze_baseline.sha256) 中记录的 TV-01 Runtime JS/XML 和受控 Action Registry SHA-256。独立 addon 开发前后对照文件哈希；只有发现通用扩展机制缺陷时才允许修改这些文件，并需重新生成冻结基线、重跑 TV-01 与独立 addon 验证。

## 实施设计

1. 新建 `pda_wms_builder_tv02_extension` addon，只依赖 TV-01、TV-02。
2. 由独立静态 JS/XML 注册组件及插件元数据；页面 JSON 保存在 `pda.tv02.page`，服务端注册 `ext.count.*` ORM Action。
3. 新建盘点 Ticket / Fact / Lock 实验模型。盘点 ORM 方法单独定义差异确认规则，可在存在差异时完成盘点；不调用收货/出库 Validate，也不写真实库存。
4. 用 JSON 组合 CountTicketPicker、CycleCountCapture、既有 PlanFactBoard、扫码输入及消息组件。
5. 自定义 JS 以实验代码评估 Worker 的能力；若 Worker 无法阻止不可信脚本越权，则改为 sandboxed opaque-origin iframe + CSP 做浏览器能力最小化验证，同时把安全边界限定为管理员审核的 trusted scripts。真正对抗任意恶意脚本仍要求独立 origin/process sandbox，不把浏览器 iframe 当作进程隔离。
6. 新增 Odoo Hoot 前端自动化用例，覆盖动态组件 Registry、插件调用/路由和绑定；另做真实浏览器 UI。

## 验收标准

- `tv02_extension` addon 独立安装并提供页面和所有所需组件/插件；Runtime 核心 hash 未变化。
- 盘点页通过统一扫码、ORM 保存、对象重入、累计、删除/修改、差异显示、退出恢复及整票确认/取消完成完整浏览器链。
- 数据库 JS 正常/跨配置复用/参数/返回/异常/无限循环超时/宿主 DOM、网络、ORM、Runtime 对象访问均有浏览器证据；报告区分 trusted 与不可信脚本边界。
- 独立浏览器会话 A/B/Admin 完成锁竞争/释放/强制解锁/token 失效/恢复，并用 ORM 检查 Fact、token、user 与锁状态。
- TV-01、TV-02 及 extension 的自动化套件全绿；盘点不改变测试产品 quant。
- 关键浏览器截图保存为工作区图片，最终报告说明所有未覆盖项。

## 执行命令

模块升级/测试沿用 TV-02 Odoo runner，增加 `pda_wms_builder_tv02_extension` 和 Hoot `/web/tests` 浏览器测试。每次实验结束查询盘点 Ticket、Fact、Lock、request idempotency 和测试产品 quant。

## 执行结果

- 已安装并实际运行独立 addon `pda_wms_builder_tv02_extension`；TV-02 盘点页面来自数据库 JSON `tv02_cycle_count`。
- 首次页面保存发现 Registry 插件模块没有从组件入口显式依赖的问题。修复仅修改扩展 addon 组件导入与测试导入方式；Runtime 冻结哈希未变化。
- 两个独立用户会话和管理员会话完成锁竞争、正常释放、强制解锁、失效 token 拒绝和 Fact 恢复；新建测试票完成经数据库 JSON Validator 校验的实际 Fact 保存。
- Hoot 7/7、Odoo 后端 22/22、静态语法检查均通过；Fact、lock 和 stock quant 的 ORM 结果见 [补充 E2E 记录](tv02_supplementary_e2e_record.md) 与 [补充验证报告](tv02_supplementary_validation_report.md)。
- TV-02 补充任务结束，等待评审，不启动 TV-03。
