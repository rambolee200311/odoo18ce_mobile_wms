# BeeSmart PDA Builder 测试环境核查报告 v1.0

| 项目 | 记录 |
|---|---|
| 核查时间 | 2026-12-30 12:04 CST |
| 核查范围 | 本机 PostgreSQL 监听进程、Odoo 8071 连接目标、5555 上的 Odoo ORM 可用性及项目历史 |
| 操作边界 | 只读；未启动/停止服务、修改配置、迁移/创建/删除数据或安装模块 |
| CC-01 状态 | 暂停；等待用户决定测试环境目标 |

## 1. 更正说明

此前核查仅依据 `lsof`，据此错误地报告 PostgreSQL 5555 没有监听。用户提供的 pgAdmin 截图显示 PostgreSQL 16 连接端口为 5555；随后使用 `netstat` 复核确认 PID 852 正监听 5555。此前“5555 没有 PostgreSQL TCP 监听”的结论撤回。本报告以 `netstat`、进程信息、LaunchDaemon 定义、Odoo ORM 尝试和项目记录交叉说明现状。

## 2. 当前实例

| 端口 | 当前进程与监听 | 数据目录/启动来源 | 与项目的关系 |
|---|---|---|---|
| 5555 | PostgreSQL PID 852；`netstat` 显示 IPv4、IPv6 `*.5555` 监听。 | 进程命令：`/Library/PostgreSQL/16/bin/postgres -D /Library/PostgreSQL/16/data`。由系统 LaunchDaemon `postgresql-16` 启动；定义文件 `/Library/LaunchDaemons/postgresql-16.plist` 指定 `RunAtLoad=true`、运行用户 `postgres` 和该数据目录。进程命令没有 `-p` 参数。 | 与 55432 是不同的 PostgreSQL 实例/数据目录。用户 pgAdmin 截图对应此实例。`postgresql.conf` 内容因文件权限无法读取，因此本次没有核实端口 5555 对应的具体配置行。 |
| 55432 | PostgreSQL PID 63223；监听 `127.0.0.1:55432`。 | 进程命令：`/Library/PostgreSQL/16/bin/postgres -D /private/tmp/pda_tv01_pgdata -p 55432 -h 127.0.0.1`。数据目录 `/private/tmp/pda_tv01_pgdata`；运行用户 `lijianqiang`，进程启动时间为 2026-12-29 14:50:57，父进程 PID 1。端口和监听地址由该进程命令行显式指定。未找到指向此临时目录的 LaunchDaemon 项。 | 当前 Odoo 8071 使用该实例。TV-01/02/03 项目记录中的最终测试命令也使用该端口。 |

本次 `netstat` 中由 PostgreSQL 进程监听的 TCP 端口为 **5555 和 55432**，没有观察到其他 PostgreSQL TCP 监听。5555 绑定 `*`；55432 只绑定回环地址 `127.0.0.1`。

另有 PID 852 对应的 PostgreSQL 系统服务和 PID 63223 对应的临时目录实例。两者路径、进程用户、启动方式及端口不同；本次未发现复制或共享数据的证据。不能仅凭进程元数据确定 PID 63223 最初由哪个操作者启动。项目记录把它作为 TV 使用的既有实例，但没有保存能确认实际启动人的记录；也不能排除它是在此前 TV 操作中启动。

## 3. Odoo 8071 的连接目标

8071 返回 HTTP 200。当前 Odoo 进程参数显示：

```text
odoo-bin -d pda_tv01 --http-port=8071
  --db_host=127.0.0.1 --db_port=55432 --db_user=lijianqiang
```

进程未显示 `-c` 配置文件参数。故当前 8071 服务连接到 **55432 上的 `pda_tv01`**，不是 5555。此次没有更改该配置或重启服务。

## 4. 5555 上的 `pda_tv01` ORM 核查

使用指定的 PostgreSQL 连接参数，通过 `odoo-bin shell` 尝试访问 5555 上的 `pda_tv01`。Odoo 日志确认连接目标为 `odoo@127.0.0.1:5555`，但 Registry 报告数据库未初始化，随后因 `res.users` 模型缺失而退出。因此：

- Odoo shell 无法在 5555 上加载 ORM 模型，无法检查模块状态、测试用户或测试主数据。
- 本次 ORM 尝试没有初始化数据库，也没有执行任何模型写入。
- 不能把 5555 上该同名数据库当作 TV 已验证的 `pda_tv01`。

项目历史报告称，一次此前的错误回归命令在 5555 对应实例留下了未初始化的同名 `pda_tv01`，发现后未删除；最终测试继续使用 55432。pgAdmin 截图可见的数据库列表没有显示 `pda_tv01`，但该截图不能单独证明服务端是否存在同名数据库；本节以实际 Odoo ORM Registry 错误和历史报告为依据，不推断截图之外的数据库状态。

## 5. 此前 TV 实际使用的数据库

TV-01、TV-02、TV-03 的项目命令和报告使用端口 55432：

- [TV-01 技术验证报告](../../tv/docs/tv01_technical_validation_report.md#L35)：测试命令指定 `--db_port=55432`。
- [TV-02 技术验证计划](../../tv/docs/tv02_technical_validation_plan.md#L15)：主数据初始化命令指定 `--db_port=55432`。
- [TV-02 主数据脚本](../../tv/scripts/init_tv02_master_data.py#L3) 与 [TV-03 主数据脚本](../../tv/scripts/init_tv03_master_data.py#L3)：运行示例指定 `--db_port=55432`。
- [TV-03 技术验证报告](../../tv/docs/tv03_technical_validation_report.md#L37)：记录 5555 的错误回归尝试及其未初始化同名库，并说明最终验证使用 55432 上的 `pda_tv01`。

据现有项目记录，之前 TV 的最终自动化、浏览器验证和 ORM 核对使用的是 **55432 上的 `pda_tv01`**。这是项目历史证据；本次没有通过 ORM 重新核查 55432 的测试主数据，因为用户已明确暂停 CC-01 并限定本次只读环境核查，且指定唯一授权端口为 5555。

## 6. 结论与暂停事项

1. 用户截图正确：5555 是本机 PostgreSQL 16 LaunchDaemon 所管理实例当前实际监听的端口。
2. 55432 是另一 PostgreSQL 进程及独立的数据目录；运行中的 Odoo 8071 和此前 TV 最终验证指向它。
3. 5555 上的 Odoo `pda_tv01` 未初始化，当前 ORM 无法查询其中的业务主数据。
4. 当前证据无法确认 55432 实例由谁首次启动；此前报告对此来源作了过度确定的表述，应以本报告的限定结论为准。
5. CC-01 继续暂停。本报告不授权切换数据库、启动/停止实例、改配置、迁移数据或删除数据库；等待用户决定下一步环境处理方式。

## 7. 工作区状态说明

在用户要求暂停之前，本地工作区已存在未提交的 CC-01 修改：

- `docs/implement/BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md` 有修改。
- `addons/pda_wms_builder/` 有未完成的新增文件。

这些修改未安装到任何 Odoo 数据库。本次只新增本报告，没有继续编辑或清理上述文件。
