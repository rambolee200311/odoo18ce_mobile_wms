# BeeSmart PDA Builder CC-04 自动化测试报告（ATR）v1.0

| 属性 | 内容 |
|---|---|
| 状态 | **CLOSED — PASS** |
| CC | CC-04 — ORM Action Management and Controlled Executor |
| 环境 | 本机 Odoo 18；PostgreSQL `127.0.0.1:5555`；数据库 `pda_tv01`；HTTP `127.0.0.1:8071` |
| 模块 | `pda_wms_builder` `18.0.1.0.6`；依赖 addon `pda_wms_builder_wms` 随 Odoo 模块加载，不属于本次新增业务依赖 |
| 权限决策 | 按已批准 TD-039：单一 PDA Builder Administrator 管理 Builder；Runtime 保留 Application 使用授权；业务记录权限走当前 ORM 用户、ACL、Record Rules 和业务 Method |
| 执行日期 | 2026-12-31 |

## 1. 验收范围

按已批准 CC-04 Work Package 验证既有 Action Definition 管理、可信 Method 目录、服务端 Executor、Runtime 通用 `orm` handler、参数及结果契约、当前用户权限、已发布页面实际引用校验、回滚边界和后台管理视图。权限简化决策已同步至 SRS、TDD、Technical Decision Log、Design Traceability、Implementation Plan、CC-04 Work Package 及 `AGENTS.md`。

本 CC 验证技术集成，不执行真实库存或 WorldDepot 业务 Action；不代替 CC-09 完整 HVR 或 UAT。

## 2. 实际执行记录

### 2.1 Odoo 后端测试与升级

实际命令：

```sh
/Users/lijianqiang/Documents/odoo-18.0/odoo-bin \
  -c '/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf' \
  -d pda_tv01 -u pda_wms_builder --test-enable \
  --test-tags /pda_wms_builder --stop-after-init --max-cron-threads=0 \
  --log-level=test \
  --logfile=/private/tmp/pda-builder-cc04-tests-permission-simplification-r2.log
```

实际日志结论：退出码 `0`；测试结果行是 `0 failed, 0 error(s) of 32 tests`；日志中 `Starting Test` 记录为 32 条。Odoo 的 `odoo.tests.stats` 行显示 `pda_wms_builder: 42 tests`。已核对本机 Odoo 源码：`odoo/tests/suite.py` 会把每个测试类的 `setUpClass` 与 `tearDownClass` 也写入统计，`odoo/tests/result.py` 再把这些统计条目计入该行的 `tests` 数。此次 5 个测试类对应 10 个类生命周期统计条目，因此 32 个实际测试 + 10 个统计条目 = 42；最终结果行和 `Starting Test` 的 32 是实际测试数。

测试覆盖包括：

- Action Definition 的稳定 key、契约 revision、复制/停用、不可物理删除、可信 Method 来源和参数/结果 Schema 校验。
- 查询型 Model 调用、Recordset 写入型调用、返回 JSON-safe 校验失败后的写入回滚。
- Runtime 只接受当前已授权 Application 和当前发布 Page JSON 中实际引用的 Action；其他页面或草稿的引用不授权本次调用。
- Builder Administrator 仍须另行获得 Application 使用授权；普通用户不能管理 Action catalog；未登记 Method、未获 Application 使用权的用户被拒绝。
- Action Test 使用独立管理员入口及服务端测试 profile，成功/失败均不保留本次业务写入。
- Trusted Method 目标与来源原子更新、Application 发布/回滚/引用索引、视图和菜单载入回归。

### 2.2 OWL / Hoot 浏览器测试

在现有 Odoo 浏览器访问 `/web/tests?debug=assets&filter=@pda_wms_builder/runtime_queue`，实际点击 Run。页面结果为 **14 tests completed，14 passed**。覆盖组件动态注册、基础组件挂载与事件路由、统一 ORM handler 的绑定和结果赋值、事件队列 FIFO、异步 Parser 串行、异常后队列恢复、旧页面卸载/切换后的迟到结果隔离。

### 2.3 浏览器管理界面检查

在同一 Odoo 8071 会话打开 ORM Actions 管理页并检查新建表单。页面显示 Name、Stable Key、Trusted Method、Model/Method、Invocation Style、Contract Revision、Call Contract 和 Configuration References，以及 Args/Kwargs/Record IDs/Result Schema 区域。关闭时丢弃未保存的新建表单；没有通过该浏览器操作创建 Action 记录或业务数据。该检查是 Builder 管理界面的浏览器冒烟，不等同于真实业务 Action 端到端写入验证。

## 3. 静态检查

| 检查 | 结果 |
|---|---|
| `python3 -m compileall -q addons/pda_wms_builder` | PASS |
| 解析 `addons/pda_wms_builder` 下全部 XML | PASS |
| `git diff --check` | PASS |
| 当前 Odoo 配置核验 | `db_host=127.0.0.1`、`db_port=5555`、`db_user=odoo`、`db_name=pda_tv01`、`http_port=8071`；密码未输出；data_dir 为 `~/Library/Application Support/Odoo/pda_tv01_5555` |
| Odoo 恢复状态 | 现有配置启动后，进程监听 `*:8071`；未启动 PostgreSQL 实例或创建数据库 |

## 4. 失败与复测历史

- 权限简化后的首次完整运行 `/private/tmp/pda-builder-cc04-tests-permission-simplification-r1.log` 有 1 项测试失败，0 项错误。失败是测试对 Action Test 拒绝结果的断言预期不符：服务端按设计返回脱敏失败结果，而不是向调用者抛出该异常。测试断言已改为检查服务端失败结果；随后 r2 完整重跑通过 32 项、0 失败、0 错误。
- Odoo 升级日志确认移除先前 CC-04 草案实现中的 `authorized_group_ids` 与 `allowed_company_ids` 字段定义，落实 TD-039 不建立 Action 级组/公司授权矩阵；改为 Application 使用授权与当前 ORM 访问边界。
- 日志中出现既有 WorldDepot 字段参数/未知 comodel 和旧式 create override 警告；它们来自既有业务 addon，不是 CC-04 测试异常。对本轮测试结论无阻断。

## 5. 未覆盖项与边界

- 未调用真实 WMS `model.method` 执行入库、出库或库存写入；未验证真实仓储事务，这些归后续真实业务集成与 CC-09 HVR。
- 未实现 Designer 的 Action 选择器、完整可视化参数/返回绑定面板、预览模式及调试器；这些按 Implementation Plan 属于后续 CC。
- 未完成设备扫码枪、摄像头、实体 PDA 或业务用户 UAT 验收。
- Odoo 测试统计行 42 与实际测试 32 的差异已由本机 Odoo 18 的统计实现解释：42 包含 5 个测试类的 setUpClass/tearDownClass 共 10 个计时统计桶。Odoo 最终结果行确认实际运行的 32 项全部通过。

## 6. 结论

CC-04 Work Package 范围内的自动化、组件集成、静态检查和浏览器管理界面冒烟均通过。新增 Action 可由后台配置调用已登记 Method，不需要每条 Action 新增 Runtime 或 Registry 代码；权限边界按 TD-039 收敛，Runtime 与业务数据访问仍分别由 Application 授权和当前 Odoo ORM 机制控制。

**技术结论：PASS。CC 状态：经用户关闭评审确认，CLOSED — PASS。**
