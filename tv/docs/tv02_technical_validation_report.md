# PDA WMS Builder — TV-02 最终技术验证报告

**日期**：2026-12-29  
**环境**：隔离 Odoo 18 CE，数据库 `pda_tv01`（非生产）  
**基线**：[设计基线 v1.0](../../docs/PDA_WMS_Builder_Design_Baseline_v1.0.md)、[测试主数据 v1.0](../../docs/PDA_WMS_TV_Master_Data_v1.0.md)

## 1. 结论

托盘与非托盘两套作业的 TV-02 主验证，以及后续补充技术验证，现均已完成。核心验收通过：独立 addon 在不修改冻结 Runtime 核心的前提下，提供新的盘点页面组件和 Registry 插件；数据库 JSON 实际组合 UI、事件路由、脚本校验及 ORM Method；真实 Odoo 浏览器完成 Fact 保存和双用户作业锁验证；后端实际执行 22 个测试方法、Hoot 7/7 通过。Odoo 模块级 `tests.stats` 的 11/10/7 是包含子用例的统计口径，不能相加当作方法总数；详情见 [TV-02 补充技术验证报告](tv02_supplementary_validation_report.md)。

本报告此前标记为未完成的插件入口、JS 行为、双用户浏览器锁、Fact 删除与截图归档均在本轮补充验证中处理。自定义脚本只证明了受限执行能力，不能作为抵御任意恶意脚本的进程级安全沙箱；数据库脚本仅应由管理员审查发布。实验页面仍不操作真实库存。

补充验证的最终详细结论、每项依据和限制见 [TV-02 补充技术验证报告](tv02_supplementary_validation_report.md)。

## 2. 验收状态

| 能力 | 状态 | 验证依据 |
| --- | --- | --- |
| 两份 JSON 共用一个通用 Runtime、基础组件 Registry | 已验证 | TV-01 OWL Runtime 加载数据库页面定义；Pallet / Non-pallet 两页在同一 `action-358/359` Runtime 入口运行。 |
| JSON 事件调用受控 ORM Method、返回绑定并刷新 | 已验证 | 操作事件使用服务端注册动作 key；浏览器可见即时 Plan/Fact 更新；最终 Odoo 自动化回归 22 项通过。 |
| 托盘与非托盘模式共用运行时；非托盘无 package | 已验证 | P01 使用 A01/A02 与 P001–P004；N01 只使用 B01/B02。ORM `package_id` 可空，没有模式字段或 Runtime 模式分支。 |
| 三种 tracking 联动、扫码、焦点与持续作业 | 已验证 / 部分 | 浏览器采集 serial、lot、none；serial 单件即存，lot / none 输入数量；未知码在数量商品下被拒绝。实体扫码器、物理焦点、页面内扩展焦点插件未覆盖。 |
| 多层对象匹配、重入和未确认输入拦截 | 已验证 | 浏览器重入原货位、托盘和 LOT；LOT 重入恢复并累加本次确认数量；脏输入时切换对象被阻止。 |
| Plan/Fact、实时编辑、差异标红和 Validate 阻断 | 已验证 | 浏览器将 Fact 改为 14，差异为 1 并禁用 Validate；恢复 Plan 数后差异清零并完成 Validate。 |
| 删除 Fact | 已验证 | ORM 用例及补充浏览器删除操作均通过，列表刷新后该 Fact 消失。 |
| 服务端锁、正常解锁、恢复、主管后台解锁、旧 token 拒绝 | 已验证 | ORM 自动化及 A/B/Admin 多会话浏览器操作均覆盖；失效会话提交由服务端拒绝且 Fact 不变。 |
| GS1 GTIN/批次及客户多 SN 编码 | 已验证 | 浏览器提交 AI(01)/AI(10) 复合码；多 SN JSON 成功提交。含已采集 SN 的重复批次整体被拒绝，Fact 未增长。 |
| 整票 Validate / 整票 Cancel | 已验证 | P01 状态 `done`；N01 状态 `cancelled`。取消后实验 Fact 保留作为验证记录，符合当前实现的审计保留方式；没有真实库存动作。 |
| 自定义 JS 校验正常路径 | 已验证（页面作业路径） | 页面加载数据库插件 `tv02_positive_quantity`、`tv02_clean_lot`；正常数量和批次作业成功。 |
| 自定义 JS 隔离、网络/DOM 拒绝、异常、超时 | 能力已验证、威胁模型受限 | Hoot 验证隔离 Worker/CSP 边界与异常恢复、超时；不能等同操作系统进程隔离或对抗浏览器漏洞。 |
| Component / Validator / Condition / Action / Parser 可插拔，无 Runtime 核心改动 | 已验证 | 独立 addon 注册并从组件入口加载；Hoot 及 TV-CC-02 页面 JSON 实际调用，冻结哈希无变化。 |
| 前端自动化测试 | 已实现并通过 | Odoo Hoot 测试 7/7。 |
| 浏览器截图文件 | 已归档 | 两张实际浏览器截图保存在 `tv/docs/screenshots/`，链接见 [E2E 验收记录](tv02_e2e_validation_record.md)。 |

## 3. 实施内容和代码边界

### TV-01 最终冒烟

TV-01 最小浏览器验证通过后停止扩展 Package Lookup / Product Lookup。Runtime 和受控 Action Executor 位于 [`pda_wms_builder_tv01`](../pda_wms_builder_tv01)。组件从 `pda_runtime_components` Registry 装配；通用状态空间为 `app/page/context/state/event/result`；JSON 事件可映射到已登记 ORM key。TV-01 manifest 仅依赖 `web` 和 `stock`。

### TV-02 实验模块

- [`pda_wms_builder_tv02`](../pda_wms_builder_tv02)：依赖 `web`、`stock`、TV-01；不依赖 `stock_barcode` 或 `wd_barcode_lite_core`。
- [`operation.py`](../pda_wms_builder_tv02/models/operation.py)：实验作业/计划/事实/请求/锁模型及 ORM 服务方法，负责服务器端对象归属、tracking、数量、幂等、SN 防重、批量原子保存、差异检查、整票完成/取消和锁。
- [`runtime_service.py`](../pda_wms_builder_tv02/models/runtime_service.py)：发布并读取两份数据库页面定义。
- [`plugin_script.py`](../pda_wms_builder_tv02/models/plugin_script.py)：数据库 JS 插件元数据、源长度、超时参数边界及授权读取。
- [`wms_plugins.js`](../pda_wms_builder_tv02/static/src/js/wms_plugins.js)：Condition / Validator / Action / Merge / Barcode Parser 注册。
- [`custom_js_sandbox.js`](../pda_wms_builder_tv02/static/src/js/custom_js_sandbox.js)：Worker 执行数据库配置脚本、限制 payload、捕捉异常、超时终止；补充 Hoot 已验证隔离边界，限制见最终报告。
- [`wms_components.js`](../pda_wms_builder_tv02/static/src/js/wms_components.js) 与 [`wms_components.xml`](../pda_wms_builder_tv02/static/src/xml/wms_components.xml)：OperationSummary、ProductTrackingInput、PlanFactBoard 复合 UI。
- [`pallet_operation.json`](../pda_wms_builder_tv02/data/pages/pallet_operation.json)、[`nonpallet_operation.json`](../pda_wms_builder_tv02/data/pages/nonpallet_operation.json)：两份配置驱动页面；没有场景专用页面 JS/XML。

TV-02 模块没有调用真实库存调整方法；实验 Fact 保存产品、Lot/SN、货位、可选 package 和数量，`package_id` 为空时表示非托盘作业。验证不修改已有 WMS 模块。

## 4. 主数据及作业结果

初始化程序 [`init_tv02_master_data.py`](../scripts/init_tv02_master_data.py) 可重复执行。已在 `pda_tv01` 创建测试联系人、6 个 serial/lot/none 商品、2 仓、5 货位、5 空 package、39 条 Lot/SN、三个测试账号、GS1 映射、插件和两份页面定义；重复执行检查既有记录及关键字段，没有创建重复主数据。账号没有由脚本设置密码。

最终浏览器操作后通过 Odoo ORM 做只读断言：

| 作业 | 状态 | Plan | Fact | Plan 行 / Fact 行 | 活跃锁 |
| --- | --- | ---: | ---: | ---: | --- |
| `TV-OP-P01` | `done` | 136 | 136 | 22 / 22 | 否 |
| `TV-OP-N01` | `cancelled` | 94 | 94 | 17 / 17 | 否 |

六个测试商品的 `stock.quant` 查询结果为 **0 条**。最终两票没有差异；托盘验证曾将数量改错以产生差异并在恢复后 Validate。

## 5. 自动化测试与浏览器验证

最终回归命令：

```bash
PYTHONPATH=../odoo-18.0 python3 ../odoo-18.0/odoo-bin \
  --stop-after-init --test-enable -d pda_tv01 \
  -u pda_wms_builder_tv01,pda_wms_builder_tv02,pda_wms_builder_tv02_extension \
  --test-tags=/pda_wms_builder_tv01,/pda_wms_builder_tv02,/pda_wms_builder_tv02_extension \
  --addons-path=../odoo-18.0/addons,addons,tv \
  --db_host=127.0.0.1 --db_port=55432 --db_user=lijianqiang --no-http \
  --logfile=/private/tmp/pda_tv02_supplement_full_backend_final3.log
```

补充任务最终回归：Odoo 报告 **22 个实际测试方法，0 failed，0 errors**（TV-01 Action Executor 9、TV-02 作业状态及校验 8、独立 extension 5）；浏览器 Hoot **7/7 passed**。模块级统计行显示 11/10/7，是包含子用例的口径；以 `Starting Test...` 方法启动记录和 `22 post-tests` 总数核算为准。日志 `/private/tmp/pda_tv02_supplement_full_backend_final3.log`。测试覆盖既有 TV-01/02 行为、盘点 ORM 状态/锁/库存边界及扩展插件/脚本能力。

人工真实浏览器 E2E 经过两个 WMS JSON 页面并完成整票终态；补充盘点 JSON 页保存 Fact 并核对锁与库存边界。详细动作、断言和实际截图见 [TV-02 E2E 验收记录](tv02_e2e_validation_record.md) 与 [补充 E2E 记录](tv02_supplementary_e2e_record.md)。

## 6. 修复记录

验证过程中发现并修复：

1. Odoo 自动 `active_test` 隐藏已退出的 inactive lock，重新进入会尝试创建同一作业的第二把唯一锁。`_get_lock` 显式关闭该过滤后，刷新/退出后的恢复通过浏览器复测。
2. `PlanFactBoard` 行内数量编辑和 Delete 的 OWL 事件回调使用了不兼容的裸 `this` 表达式；改为箭头回调，重升级后浏览器修改 Fact 成功并触发差异 UI。
3. 批序列号 ORM 参数边界加入数组元素类型、非空和长度检查；自动化验证整批重复和非法参数不产生部分事实。
4. 页面 JS 插件 key 改为路径解析器可安全访问的标识；两页面加载插件后，Lot / 数量作业正常执行。
5. 补充验证在首次保存时发现扩展 Validator 没有可靠地从当前 Runtime 使用的组件入口注册。独立 addon 组件模块显式导入插件模块，Hoot 测试经组件入口断言注册，并在真实盘点页保存通过。TV-01 Runtime 冻结文件未改。

最终已升级实验模块并重跑 22 项 Odoo 回归和 7 项 Hoot 测试；ORM 核对和浏览器作业结果均通过。Python `compileall`、JS `node --check` 通过。

## 7. 风险、限制和进入下一阶段条件

1. **自定义 JavaScript 仅面向受审脚本。** Hoot 确认 iframe/Worker、CSP、JSON 上下文和超时边界，但不是进程级沙箱，不能声称对抗恶意脚本或浏览器漏洞。限制在管理员审核发布的可信脚本。
2. **本阶段事实属于实验数据。** 未调用真实收货、出库、移位或盘点库存调整方法；真实业务 Method 接入、生产权限/并发、硬件扫码、离线与发布治理尚未验证。

**最终阶段结论**：TV-02 补充验收通过，已具备评审真实 WMS Business Method 集成验证的技术条件；本实验不进入生产，也不启动 TV-03 或可视化设计器。自定义 JS 仅限管理员审核的可信脚本。详细证据和剩余限制以 [补充技术验证报告](tv02_supplementary_validation_report.md) 为准。
