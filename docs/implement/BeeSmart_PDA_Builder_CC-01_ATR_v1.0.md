# BeeSmart PDA Builder CC-01 自动化测试报告（ATR）v1.0

| 项目 | 结果 |
|---|---|
| 状态 | **CLOSED — PASS（用户于 2026-12-30 授权关闭）** |
| 执行日期 | 2026-12-30 |
| 工作包 | [CC-01 Work Package v1.0](BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md) |
| 实施记录 | [CC-01 IHR v1.0](BeeSmart_PDA_Builder_CC-01_IHR_v1.0.md) |
| 目标环境 | Odoo 18 CE / `pda_tv01` / PostgreSQL `127.0.0.1:5555` / HTTP `8071` |
| Addon | `pda_wms_builder`，版本 `18.0.1.0.1`，已安装 |
| 配置 | 仓库外 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`；报告不包含凭证 |

## 1. 验收范围

本报告只验证 CC-01：Application 配置与生命周期、不可变发布快照、发布/回滚委托契约、Action/Script 元数据、引用索引、审计、服务端访问控制和后台管理视图。页面协议本身、OWL Runtime、Action Executor、脚本执行和 Designer 属于后续 CC，不在本次通过范围内。

CC-01 的共享 Page Definition Validator 尚未由 CC-02 实现。生产代码使用 fail-closed contract，未安装真实 validator 时拒绝发布。测试只在自动化用例中用 `unittest.mock.patch` 替换 validator 方法，以验证委托和事务；没有加入生产可调用的绕过开关或 validator stub。

## 2. 测试执行

最终成功测试命令：

```bash
python3 /Users/lijianqiang/Documents/odoo-18.0/odoo-bin \
  -c '/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf' \
  --stop-after-init --test-enable --test-tags /pda_wms_builder \
  -u pda_wms_builder \
  --logfile '/Users/lijianqiang/Library/Application Support/Odoo/backups/pda_cc01_test_final_r3.log'
```

该 Odoo 测试模式会启动 HTTP 服务，即使指定 `--no-http` 仍会尝试监听。为不另开端口，执行前按授权正常停止当前 8071 服务，测试结束后使用相同目标配置恢复。最终 8071 进程使用授权配置运行，`/web/login` 返回 HTTP 200。

| 检查项 | 结果 |
|---|---|
| Odoo 自动化测试方法 | **16 个**；`0 failed, 0 error(s) of 16 tests` |
| Odoo 测试统计日志 | `pda_wms_builder: 22 tests, 0.25s, 644 queries`；此统计字段不是独立测试方法数，按测试运行器最终摘要和逐条 `Starting Test` 日志确认 16 个方法 |
| Python 编译 | PASS：`python3 -m compileall -q addons/pda_wms_builder` |
| XML 解析 | PASS：安全组 XML、管理视图 XML 均经 lxml 解析 |
| Git whitespace 检查 | PASS：`git diff --check` |
| Odoo 安装/升级 | PASS：目标 ORM 显示 `pda_wms_builder` 为 `installed`，版本 `18.0.1.0.1` |
| Odoo 管理视图 | PASS：Application、ORM Action、Script Asset 的 list/form 视图加载；菜单和 JSON 载荷边界测试通过 |
| 浏览器界面冒烟 | PARTIAL：以临时授权用户进入 PDA Builder 菜单，Applications 列表和新建表单可打开；未通过浏览器保存记录。空白表单出现必填提示后发现稳定键缺少 UI 默认值，已补默认值并由回归用例验证 `default_get`；本次未再进行第二轮浏览器保存验证 |

### 自动化用例覆盖

- Application：受控创建、稳定键/版本指针保护、草稿 JSON 序列化及大小限制、乐观修订号、共享 validator 缺失时拒绝发布、完整快照、引用索引、审计、配置回滚、复制为独立草稿、停用/范围实时授权；引用索引故障注入确认版本快照、发布指针及发布审计在事务回滚后均未残留。
- ORM Action 元数据：受权配置、契约修订、复制新键、停用、私有 Method 名称拒绝、引用索引重建。
- Script Asset 元数据：作者/审核员边界、审核状态、脚本修改后修订和审核状态重置、摘要、不可删除与审计不可变。
- 后台：菜单和 action、Application/Action/Script 视图、Menu/Page 继续处于 Application JSON 载荷内、必填只读稳定键具备表单默认值。

## 3. 失败和重跑历史

- 开发阶段发现并修复 Odoo 限制：`ir.model` 关系不支持 SQL `RESTRICT`，作用范围关系改为 `set null`；必填 Action Model 关系使用兼容的 `cascade`。
- 修复模型视图契约不匹配、审计事件参数映射及测试 fixture 缺失 Action key 等问题。
- 首次临时新建测试用户遇到已安装账户扩展要求额外字段。测试改为在 Odoo `TransactionCase` 中临时调整既有测试用户组，随事务回滚；没有永久改变原用户或基础权限。
- 浏览器临时用户完成界面冒烟后，通过 ORM 删除用户及其单独创建的联系人。最终校验两者均不存在，内部用户和联系人数量恢复为迁移基线。
- 一次测试启动尝试发生 `Address already in use`，原因是测试运行器仍试图监听正在工作的 8071；该次没有执行测试或修改目标数据。按既有授权停止服务、在唯一授权端口完成最终测试，再恢复服务并验证 HTTP 200。
- 最终成功运行记录为 `/Users/lijianqiang/Library/Application Support/Odoo/backups/pda_cc01_test_final_r3.log`。日志中存在既有 WorldDepot 字段参数警告及 spreadsheet 临时模型未加载信息；没有 ERROR、CRITICAL、Traceback、ParseError 或 AssertionError。早期临时日志留在授权备份目录，不作为最终通过依据。

## 4. 最终 ORM 核对

最终通过 Odoo ORM 从 `pda_tv01` 核对：

| 项目 | 数量/状态 | 对照 |
|---|---:|---|
| 内部用户 | 4 | 与迁移基线一致 |
| 联系人 | 11 | 与迁移基线一致 |
| 产品 / 仓库 / 库位 | 8 / 4 / 25 | 与迁移基线一致 |
| 库存量 / 库存移动 / 拣货单 / 移动明细 | 34 / 18 / 6 / 32 | 与迁移基线一致 |
| Package / LOT-SN | 26 / 45 | 与迁移基线一致 |
| 临时浏览器用户 / 临时联系人 | 0 / 0 | 已清理 |
| Application / Version / Action / Script / Reference / Audit 记录 | 0 | 测试事务回滚；没有创建持久配置 |
| WMS 业务写入 | 0 | CC-01 未创建、修改或确认库存业务单据 |

迁移期间数据库恢复和源数据保留结论见[测试环境迁移报告](BeeSmart_PDA_Builder_Test_Environment_Migration_Report_v1.0.md)。测试未使用 SQL、psql、psycopg2 或 `env.cr.execute()`；源码和配置未记录数据库凭证。

## 5. 结论与边界

CC-01 范围内模型、安全、配置生命周期、审计、引用索引与后台视图自动化测试通过，模块已在指定测试库安装升级。当前服务使用 8071，目标数据库主数据基线未被永久改动。

以下能力**未在 CC-01 实现或验收**：唯一 Page Definition 协议及真实 Validator、Runtime 动态渲染、Component/Plugin Registry、ORM Action 执行器、JS 执行与沙箱、可视化 Designer、浏览器端完整配置创建/发布流程、业务作业与实体 PDA。按 CC 顺序留待后续工作包，不构成 CC-01 自动化失败，但不能据此宣称 Builder 产品整体通过。

**技术测试结论：PASS（CC-01 范围），并按用户授权关闭。** 本结论不代表最终集成 HVR 或业务用户 UAT。
