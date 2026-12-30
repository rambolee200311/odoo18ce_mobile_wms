# TV-02 补充浏览器 E2E 记录

## 环境

- Odoo 18 CE，非生产数据库 `pda_tv01`，本地 HTTP `127.0.0.1:8071`。
- 本轮使用三个权限角色：PDA 操作员 A、PDA 操作员 B、后台授权管理员。账号标识和临时密码不写入报告或仓库。
- 盘点实验票使用初始化后的 Odoo 产品、批次、序列号、货位和托盘；Fact 写入只操作 `pda.tv02.count.*` 实验模型，不调整 `stock.quant`。

## 第三个页面：盘点票 `TV-CC-02`

测试票由幂等初始化逻辑生成：22 条 Plan、数量总计 136。该票采用数据库 JSON 页面 `tv02_cycle_count`，不新增盘点专用页面 JS/XML。

| 操作 | 浏览器结果 |
| --- | --- |
| 选择 `TV-CC-02` | 页面获取独占锁并读取 Plan / Fact。 |
| 扫描货位 `TV-LOC-A01` | 进入货位作用域并显示该货位 Plan。 |
| 扫描托盘 `TV-P001` | 页面进入托盘作用域。 |
| 扫描产品 `TV-BC-LOT01` | 识别为 LOT 跟踪产品，显示批次和数量采集区域。 |
| 扫描批次 `TV-LA-01`，录入数量 2 | 页面显示 Lot 及 projected total 2。 |
| 首次点击保存 | 前端提示 `Validator 'tv02_isolated_js' is not registered`，未写入 Fact。排查确认数据库 bundle 有扩展插件代码，但组件入口没有显式依赖其注册模块。 |
| 修复独立 addon 入口并刷新 | `CycleCountCapture` 模块显式导入 `cycle_count_plugins.js`；Hoot 测试移除对插件文件的直接导入，以验证真实组件入口能发现插件。Hoot 7/7 通过。 |
| 重新进入并重复上述采集 | 数据库配置的 `tv02_isolated_js` 执行通过，页面提示 `Count fact saved`，Plan 136、Fact 2。 |
| 退出作业 | 页面提示 `Count lock released`。 |

最终 ORM 只读核对：票状态 `in_progress`，22 条 Plan / 1 条 Fact，Fact 为货位 `TVRT/Stock/PAL-A01`、托盘 `TV-P001`、产品 `[TV-LOT01] TV Lot Product A`、批次 `TV-LA-01`、数量 2。锁 `active=false`、`user_id=false`、token 为空；测试商品 `stock.quant` 查询结果 0。

## 双用户锁与 Fact 删除补验

下列步骤在两个独立登录会话及授权管理员会话中完成，确认页面和数据库状态对应：

1. A 进入 `TV-CC-01` 并取得锁；B 进入同票时页面拒绝并提示锁占用。
2. A 使用页面正常退出后，B 成功进入，并从数据库 Fact 恢复原作业事实。
3. 后台管理员强制解锁后，B 用原会话提交；页面报告会话失效，服务端拒绝写入。操作前后数据库 Fact 数量不变。
4. A 重新进入，能读取现有 Fact 并继续作业；管理员解锁后锁的 active/user/token 均清空。
5. 在盘点 UI 删除一条可恢复的 Fact，Plan/Fact 列表刷新且该行消失；之后重新采集验证可继续累计。

已有截图：

- [盘点完成与差异高亮](screenshots/cycle_count_confirmed_variance.jpg)
- [失效会话写入被拒绝](screenshots/cycle_count_stale_rejected.jpg)

它们是实际浏览器截图文件，保存在项目目录 `tv/docs/screenshots/`；测试账号凭据没有包含在截图路径、报告或图片中。

## 插件与自定义 JS 浏览器测试

- 在 Odoo `/web/tests` Hoot 页面筛选 `@pda_wms_builder_tv02_extension` 并运行，显示 **7/7 passed**。
- 四个自定义脚本用例验证跨配置复用、JSON 参数与返回值、抛错后的下一次运行、无限循环超时、宿主 DOM/parent/odoo/Runtime 上下文不可见，以及 CSP 下网络请求被拒绝。
- 三个扩展用例验证由独立组件入口注册组件/插件、调用 Validator/Condition/Parser/Local Action/Merge Strategy、复合组件绑定及事件发出。
- Hoot 真实调用扩展 `tv02_isolated_js` Validator 与 `tv02_script` Local Action。实际盘点 JSON 页使用 `tv02_isolated_js` Validator、`cycle_count` Local Action 及 `ext.count.*` ORM Action。

自定义脚本通过 sandboxed opaque-origin iframe 中的 Worker 执行，使用 CSP 禁止连接及资源加载，并由宿主超时清理。该方案验证了受控执行边界，不等于对抗任意恶意脚本或浏览器漏洞的进程级安全沙箱；仅允许管理员审查并发布的可信脚本。
