# BeeSmart PDA Builder CC-05 ATR v1.0

| 项目 | 结果 |
|---|---|
| CC | CC-05 — Builder Workspace、Application Designer、Page Designer |
| 基线 | Approved CC-05 Work Package v1.0；批准的 UI/UX Design v1.0；冻结 SRS/TDD v1.1 |
| 模块 | `pda_wms_builder`，manifest 版本 `18.0.1.0.16` |
| 环境 | 本机 Odoo 18 CE `http://127.0.0.1:8071`；PostgreSQL `127.0.0.1:5555`；数据库 `pda_tv01` |
| 验收状态 | **CLOSED — PASS**（关闭评审通过；CC-05 技术及 Builder 工具 HVR 范围） |
| 边界 | 未执行真实仓库业务 Action、业务 Validate 或库存写入；这不是 CC-09 业务 HVR 或 UAT |

## 1. 验收范围

本轮验证 Builder 工作台及其共享 JSON/OWL Renderer 集成：Application 创建、菜单和页面编辑、组件发现及拖拽、属性/变量/事件/ORM Action 配置、草稿保存和重新打开、独立纯 UI Preview、配置校验、发布、复制。纯 UI Preview 不执行配置 Action、插件、Condition 或业务 Validate。

## 2. 自动化与组件集成测试

| 验证 | 实际执行 | 结果 |
|---|---|---|
| Odoo Python 测试 | `python3 /Users/lijianqiang/Documents/odoo-18.0/odoo-bin -c '/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf' -d pda_tv01 -u pda_wms_builder --test-enable --test-tags /pda_wms_builder --stop-after-init --max-cron-threads=0 --log-level=test --logfile=/private/tmp/pda-builder-cc05-tests-final.log` | **33 个测试方法**，0 failed，0 error（`odoo.tests.result`）。日志 `odoo.tests.stats` 的 43 是性能计时条目：33 个测试方法加 5 个测试类各自的 `setUpClass`/`tearDownClass` 计时，共 10 条；不是额外的测试方法。覆盖 Application/页面定义校验、菜单和跨页引用、组件 Descriptor/OWL 注册契约及授权运行配置等。 |
| OWL/Hoot | 内置 Odoo 浏览器打开 `/web/tests?debug=assets&filter=%40pda_wms_builder`，在最终 CSS 修订和模块升级后重新加载测试 | **37/37 passed**。其中 `pda_wms_builder` 18、TV-02 扩展 7、TV-03 扩展 2、WMS 扩展 10；页面截图见 HVR。 |
| Runtime 事件/异步回归 | 已包含在相同 Hoot 过滤结果中，相关 runtime queue 用例按已有 Hoot suite 执行 | 既有事件队列和 Runtime 回归通过；本 CC 未改 Runtime 核心。 |
| XML / Python 静态检查 | `xmllint --noout` 检查 Descriptor、后台视图、Builder OWL 模板；`python3 -m py_compile addons/pda_wms_builder/tests/test_definition_runtime.py` | 通过。 |
| Patch 检查 | `git diff --check` | 通过，无空白错误。 |
| 模块升级 | 使用核验过的 5555 / `pda_tv01` 配置执行 `-u pda_wms_builder --stop-after-init`；最终纯 UI Preview 样式修复后再次升级 | 两次升级均 exit code 0；服务已在 8071 恢复。 |

Odoo 加载既有仓库相关模块时记录了若干未知字段参数及个别未加载模型警告；日志未报告 CC-05 测试失败。这些既有业务模块未在本 CC 修改。

## 3. 浏览器 HVR 与 ORM 交叉核对

Codex 使用内置浏览器在实际 `8071 / pda_tv01` 会话中完成工作台验收。完整操作步骤、可见结果和截图见 [`CC-05 HVR`](../hvr/cc05/BeeSmart_PDA_Builder_CC-05_HVR_v1.0.md)。

Odoo ORM 核对结果：

- Application `CC-05 HVR — Builder Walkthrough`（记录 297）：草稿修订 4，发布版本 v1；定义含 2 个菜单和 2 个页面。发布版本引用 Action `orm_55092303e25e4313a25e6c9f1bd22199`，引用路径为 `$.pages[1].page.regions.content[1].events.scan.calls[0]`。
- 复制的 Application `CC-05 HVR — Builder Walkthrough (Copy)`（记录 351）：独立 stable key，草稿修订 1，仍为 Draft，无继承发布版本；复制后草稿含原应用的 2 个菜单和 2 个页面。
- 测试 ORM Action `CC-05 HVR — User Name Search`（记录 164）：已登记为 `res.users.name_search`，有可信 Method 和参数/返回契约。Page Designer 配置将 `event.value` 绑定到 `name` 参数，将返回值绑定到 `state.userSearchResults`。
- HVR 中输入测试字符串并按 Enter 后，Preview 只显示 `UI Preview — configured actions are disabled.`；界面没有呈现 Action 结果，Action 不曾执行。自动化 Preview 用例也验证 Renderer 加载 Descriptor 时未发起 Action RPC。没有触发 WMS、库存或 Validate 操作。

数据核对通过 Odoo ORM 完成，未使用 `psql`、原始 SQL 或直接数据库连接。

## 4. 缺陷与修复记录

1. 首次浏览器 Preview 暴露旧模板继承 XPath 无法定位运行时返回按钮的问题。将模板锚点改为实际稳定的 `.o_pda_builder_back` 按钮后，Preview 可打开并返回 Designer。
2. 截图审查发现 Builder 外层 `.o_pda_builder_shell` 样式误命中了 Renderer 内层同名节点，导致 Preview 被排成双列。将工作台布局规则收窄到直接子节点；浏览器计算样式确认 Runtime shell 为 `display:flex`、宽 620px，页头白字在深色背景上可读。修复后重新升级模块、重跑 Hoot 37/37 并重新截图。
3. Hoot 页面首次加载遇到临时资产加载状态；刷新后测试完成。最终结果以最后一次真实浏览器运行的 37/37 为准。

## 5. 未覆盖及责任边界

- 不验证真实入库、出库、托盘作业、业务锁或库存影响；无真实业务 Action/Validate 被执行。
- 不验证 Mock Action、授权业务测试、JS 编辑/执行/调试，这些属于 CC-06。
- 不验证真实 PDA、实体扫码设备、摄像头、声音或振动。
- 不覆盖正式业务用户 UAT；最终完整业务 HVR 仍由 CC-09 负责。

## 6. 结论

CC-05 的自动化、组件集成、服务升级和规定的 Builder 工具浏览器 HVR 均通过。纯 UI Preview 复用共享 OWL Renderer，禁止执行配置业务动作，并在修正 CSS 作用域问题后完成浏览器复测。关闭评审已通过，正式结论为 **CLOSED — PASS**。
