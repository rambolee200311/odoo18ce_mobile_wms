# BeeSmart PDA Builder 测试环境迁移方案 v1.0

| 属性 | 内容 |
|---|---|
| 状态 | Approved / Executed（已批准执行；验收通过） |
| 日期 | 2026-12-30 |
| 源环境 | PostgreSQL `127.0.0.1:55432` / `pda_tv01`；Odoo HTTP `8071` 当前连接此实例 |
| 目标环境 | PostgreSQL `127.0.0.1:5555` / `pda_tv01`；Odoo HTTP 保持 `8071` |
| 执行状态 | 已按用户授权完成；源实例及源 Filestore 保留 |
| 关联报告 | [测试环境核查报告 v1.0](BeeSmart_PDA_Builder_Test_Environment_Audit_v1.0.md)、[迁移实施及验收报告 v1.0](BeeSmart_PDA_Builder_Test_Environment_Migration_Report_v1.0.md) |

## 1. 目标与边界

把 55432 上已用于 TV 验证的完整 `pda_tv01` 及 Odoo Filestore，经 Odoo 18 官方备份/恢复流程迁移到现有 PostgreSQL 5555，并在数据验证通过后将现有 Odoo HTTP `8071` 切换到 5555。

迁移已按获批方案执行。实施期间遵守以下边界：

- 不停止 PostgreSQL 55432，不删除或修改源数据库及其数据目录。
- 不删除 5555 上未初始化的同名数据库；不使用 Odoo `db load --force`、Restore overwrite 或任何等价覆盖操作。
- 不创建新的 PostgreSQL 实例，不重新初始化测试主数据，不重跑 TV-01/02/03。
- 不修改历史 TV 报告中的实际执行记录。
- 保留工作区已有的未提交 CC-01 工作包与 addon 修改。
- 不把数据库密码、Odoo Master Password、会话密钥或备份内容写入 Git、脚本、报告或命令历史。

## 2. 已核实的环境基线

- 5555 是本机 PostgreSQL 16 LaunchDaemon 管理的实例，数据目录 `/Library/PostgreSQL/16/data`。pgAdmin 截图和 `netstat` 均确认该实例监听 5555。
- 55432 是独立实例，数据目录 `/private/tmp/pda_tv01_pgdata`，进程启动命令显式指定 `-p 55432 -h 127.0.0.1`。
- 当前 Odoo 8071 的进程参数是 `-d pda_tv01 --db_host=127.0.0.1 --db_port=55432 --db_user=lijianqiang`。
- 通过 Odoo shell 对 5555 上 `pda_tv01` 的 ORM 检查无法加载 Registry；记录报错为数据库未初始化、`res.users` 模型缺失。该库不能作为已验证测试环境。
- 项目历史命令和 TV 最终报告指向 55432。TV-03 报告还记录过 5555 上未初始化的同名库，并说明最终验证使用 55432。
- **重要 Filestore 风险：** Odoo Filestore 路径按 Odoo `data_dir` 与数据库名组成，不按 PostgreSQL 主机/端口隔离。相同用户、相同 `data_dir` 下，两个 PostgreSQL 实例的同名 `pda_tv01` 可能映射到同一 Filestore 路径。迁移不能在默认路径上直接恢复同名库或移动该路径。

因此，迁移须让 5555 的数据库和 Filestore 有独立的 Odoo `data_dir`，源 55432 的数据库和 Filestore 保持原位。建议目标路径为：

```text
~/Library/Application Support/Odoo/pda_tv01_5555
```

获批执行前需确认该路径可用、容量足够并仅当前操作系统账户可访问；如当前 Odoo 构建的有效默认 `data_dir` 与预期不同，以实际 Odoo 配置报告为准，并在执行前记录源、目标两个明确路径。

## 3. 官方备份/恢复方式

优先采用随 Odoo 18 提供的数据库管理 CLI：`odoo-bin db dump` 与 `odoo-bin db load`。它们是 Odoo 的数据库管理入口，支持指定 PostgreSQL 连接和数据目录；`dump` 生成包含 SQL dump、manifest 和 Filestore 的 ZIP，`load` 把 ZIP 恢复到目标 Odoo 数据目录。恢复操作要求目标库不存在；CLI 的 `--force` 会先删除目标库，本迁移禁止使用。

Odoo 18 官方 on-premise Database Manager 也支持 Backup/Restore；备份格式应选 **ZIP (includes filestore)**，其数据库管理操作受 Odoo Master Password 保护。官方文档同时提醒，Database Manager 面向开发/演示便利，不适合大型数据库。若数据量适合 UI，UI ZIP 是官方等价流程；本地跨端口迁移优先用官方 Odoo CLI，可避免浏览器上传/下载限制。不得用裸 `pg_dump`、`psql`、数据库文件目录复制或手工复制 Filestore 替代 Odoo 流程。

依据：

- [Odoo 18 官方 on-premise 系统配置与 Database Manager 安全说明](https://www.odoo.com/documentation/18.0/administration/on_premise/deploy.html)：Master Password 用于数据库管理页面的备份/恢复等操作；官方建议生产管理由系统管理员执行，并提示 Database Manager 不适合大数据库。
- [Odoo 18 官方备份页面说明](https://www.odoo.com/documentation/18.0/administration/odoo_sh/getting_started/create.html)：on-premise 通过 `/web/database/manager` 备份时选择 ZIP（包括 Filestore）。
- 本机 Odoo 18 源码 `odoo/cli/db.py`：CLI `dump` 定义为 ZIP 且包含 Filestore；`load`、`rename` 支持连接和 `data_dir` 参数。`odoo/service/db.py` 中 `dump_db` 构造 `dump.sql`、`manifest.json` 和 Filestore，`restore_db` 拒绝已存在的目标数据库并将 Filestore 写入目标 `data_dir`；`exp_rename` 在目标不存在时随数据库名移动 Filestore。

任何 CLI 配置使用用户提供的 5555 凭据时，都从仓库外、仅当前用户可读的临时 Odoo 配置文件加载；不把密码直接放在命令参数、shell history、Git 文件或报告里。该文件只在获批迁移期间创建，并在后续按授权安全处置。

## 4. 分阶段执行方案

### 阶段 A：迁移前冻结与源快照

1. 确认 Odoo 8071 当前仍连接 `55432/pda_tv01`；记录服务进程、addons path、有效 `data_dir`、Odoo 版本及源 DB 用户。用 ORM 建立迁移前基线。
2. 确认测试人员退出当前作业；安排短暂维护窗口，暂停对源业务数据的写入。只需在必要时停止/重启 Odoo HTTP 8071；**不停止 PostgreSQL 55432**。在备份前不切换任何连接。
3. 使用 Odoo CLI 按源连接配置执行 `odoo-bin db dump`，生成完整 ZIP。备份放在 Git 工作区外的受限目录，例如 `~/Library/Application Support/Odoo/backups/`；不输出密码。
4. 校验 ZIP 可读、包含 `dump.sql` 和 `manifest.json`；当源有本地附件时确认 ZIP 内含 `filestore/`。保存 ZIP 的 SHA-256、文件大小、生成时间和 Odoo manifest 模块版本清单。校验失败则停止，不碰目标库。
5. 让源 Odoo 应用保持停写/维护状态，直到目标还原和核对完成，防止基线之后出现未迁移写入。PostgreSQL 55432 保持运行且不变。

### 阶段 B：保护目标同名库并恢复

1. 在 5555 上确认 `pda_tv01` 仍是未初始化目标；同时检查目标 Odoo `data_dir` 和源 Odoo `data_dir` 不同。若目标当前 `pda_tv01` 在其既有 Filestore 路径有不明内容，停止并提交评审，不覆盖或搬动。
2. 目标同名库不删除、不覆盖。用 Odoo 官方 `odoo-bin db rename` 将 5555 上现有未初始化 `pda_tv01` 改为唯一的留存名，例如 `pda_tv01_pre_migration_YYYYMMDD_HHMM`。不使用 `--force`。该命令使用隔离后的目标 `data_dir`，避免触碰源 `55432` 的 `filestore/pda_tv01`。留存库及其任何可见目标 Filestore 暂不清理。
3. 用 Odoo 官方 `odoo-bin db load --move` 将源 ZIP 恢复为 5555 上的 `pda_tv01`，连接用户使用授权的 `odoo`，`data_dir` 使用独立目标目录。`--move` 在 Odoo CLI 中选择保留数据库 UUID 的恢复路径。不得使用 `--force`，目标已存在时立即停止。
4. 记录恢复日志、目标数据库名、目标数据目录、ZIP SHA-256。迁移期间不运行主数据初始化脚本、不安装/升级任何 addon、不执行 TV 回归。

示意命令仅供获批后根据真实 Odoo 路径与受限配置文件展开；本轮不执行：

```text
odoo-bin db -c <source-conf> dump pda_tv01 <secure-backup-dir>/pda_tv01_full.zip
odoo-bin db -c <target-conf> rename pda_tv01 pda_tv01_pre_migration_<timestamp>
odoo-bin db -c <target-conf> load --move pda_tv01 <secure-backup-dir>/pda_tv01_full.zip
```

### 阶段 C：恢复后 ORM 完整性核对

对源 `55432/pda_tv01` 与目标 `5555/pda_tv01` 使用同一只读 ORM 核对程序，记录两边结果并比较。不能将数据库连接成功或 Odoo HTTP 200 单独作为迁移通过依据。

| 类别 | ORM 核对内容 |
|---|---|
| Odoo/模块 | Odoo major/minor 版本；`ir.module.module` 中 installed 模块的 name、state、latest_version；核对关键业务 addon 与 TV 实验 addon 状态一致。和 ZIP `manifest.json` 交叉核验。 |
| 用户/权限 | `res.users` 数量、login、active、company、groups 关联；核对管理员/测试用户和权限关系。不得查询、导出或比较明文密码、密码 hash、API key、session/token。 |
| 主数据 | 公司/货主联系人、产品与 tracking、仓库、货位、package、lot/serial 的数量、稳定编码和关系；不创建、不重初始化、不修改。 |
| 业务记录 | 已存在的 inbound order、picking、move line 和 TV Fact 记录数量、稳定业务号、state、产品、数量、location、package、lot/serial 关联。模型须先通过 Registry 实际确认；不假设缺失模型存在。 |
| 附件行 | `ir.attachment` 数量、稳定 ID、name、res_model/res_id、mimetype、size、checksum、`store_fname` 分布及存储后端特征。排查外部对象存储依赖；若存在 ZIP 未覆盖的外部文件，先停止并补充有授权的迁移方案。 |
| Filestore 内容 | 通过 Odoo ORM 的附件读取路径抽查并校验代表性附件；对本地 Filestore 附件按相同集合读取内容并比较数量/hash，检查缺文件与不可读附件。不得通过原始 SQL 或手工文件拷贝补齐。 |
| 存量作业 | 复核 TV-03 代表业务单据、关键确认 Fact、数量和附件可读性；以 ORM 返回结果与备份前快照一致。 |

要求：模块版本、用户和业务记录的稳定键/关系、附件记录及可读文件在源/目标一致。数据库 ID、Filestore 路径、数据库服务器地址本身不要求跨实例相同；不得把这些实现差异误判为数据损失。任何关键差异、附件 hash 不符、missing file、模块版本变化或无法解释的记录数变化都判为 **迁移未通过**，不得切换 8071。

### 阶段 D：Odoo 8071 配置切换与最终确认

只有阶段 C 全部通过后才切换 Odoo 8071。更新当前服务的 Odoo 启动配置来源，使其使用：

```text
db_host = 127.0.0.1
db_port = 5555
db_user = odoo
db_password = 从受限本地配置读取
db_name = pda_tv01
http_port = 8071
data_dir = 独立的 5555 目标目录
```

目前 8071 是以进程命令行启动而非可见 `-c` 文件的 Odoo 进程；执行时应使用仓库外、权限受限的 Odoo 配置文件管理连接凭据，并沿用当前 Odoo 二进制、addons path 和其他已核实运行参数。停掉/重启的是 Odoo HTTP 进程，不是 PostgreSQL 55432。切换需要一个短维护窗口；在切换期间禁止操作员写入。

切换后：确认 8071 进程参数/有效配置指向 5555，不回显密码；HTTP 8071 正常；从 8071 登录后经 Odoo ORM 再核对模块、测试主数据、代表业务记录与附件；执行只读页面/模型检查。不在此阶段运行主数据脚本或业务写入测试。源 PostgreSQL 55432、原数据库和源 `data_dir` 保持在线且不变，直到迁移结果经用户确认。

## 5. 失败恢复方案

1. **备份失败/ZIP 校验失败：** 不改目标库或服务；修复备份路径/容量问题后另行授权重试。源 55432 保持原状。
2. **目标库改名失败：** 不使用 `--force`，不删除目标；停止操作，保留当前状态和日志。
3. **恢复失败：** 不删除失败目标。若官方 Restore 留下部分 `pda_tv01`，经 Odoo 官方 `db rename` 将它保留为唯一失败名；再将原未初始化目标留存名恢复为 `pda_tv01`（仅当目标名已空）。如 rename 不能安全完成，保留所有库并停止，等待评审；不以直接 SQL 清理。
4. **恢复后 ORM 比对失败：** 8071 不切换到目标。把已恢复目标保留用于诊断；源 Odoo/55432 保持不变。
5. **8071 切换后健康检查失败：** 将 8071 Odoo 配置恢复为切换前记录的源连接和源 `data_dir`，重新启动原 Odoo HTTP 服务；PostgreSQL 55432 从未停止，使用源 ORM 复核。失败目标保留，不删除、不覆盖。
6. **切换后发现业务差异：** 立即停止目标上的测试写入，将 8071 回切至源；对 cutover 后新增数据单独记录。回切不自动合并/覆盖任何数据库，数据对账和后续处理等待授权。

在本次获批流程内，不会自动删除目标初始留存库、失败恢复库、源库或源 Filestore。任何清理必须另行授权。

## 6. 迁移前后基线、记录与验收

执行时保存：源/目标连接信息（不含密码）、Odoo/PG 进程参数（脱敏）、两个有效 `data_dir`、开始/结束时间、备份文件名/大小/SHA-256、Odoo dump manifest、恢复结果、ORM 比对结果、8071 切换结果和回滚状态。报告不保存密码、用户凭证、原始 SQL dump 或敏感附件。

迁移完成验收必须同时满足：

- 源完整 Odoo ZIP 备份包含 database dump、module manifest 和 source Filestore；ZIP SHA-256 复核一致。
- 5555 上恢复的 `pda_tv01` 由 Odoo Registry 正常加载，模块与指定 ORM 基线一致。
- 关键用户/权限、主数据、业务记录、附件行与本地附件内容 ORM 核对通过。
- Odoo 8071 已经通过受限配置稳定连接 5555 的 `pda_tv01` 和其独立 Filestore。
- 源 55432、源 `pda_tv01` 及源 `data_dir` 在用户确认迁移成功前未停止、覆盖或删除。
- 没有重新初始化测试主数据、没有重跑三轮 TV、没有安装/升级模块。

## 7. 文档和脚本修订状态

以下文档和脚本已在迁移验收后按实际环境更新：

1. **`AGENTS.md`**：把正式测试环境的 PostgreSQL 地址固定为 `127.0.0.1:5555`、Odoo `8071`、数据库 `pda_tv01`、用户 `odoo`。密码只引用仓库外受限本地 Odoo 配置，不写明文。保留禁止直连 SQL；明确 Odoo 官方 dump/load/rename 只能在对应迁移授权内使用。将 55432 标注为迁移前源/历史 TV 环境，迁移完成后不作为默认测试连接。
2. **`docs/implement/BeeSmart_PDA_Builder_Implementation_Plan_v1.0.md`**：更新 §2.2、环境/连接前核验及相关 CC-01/CC-09 环境描述；写明切换验收条件、保护源数据和迁移后才允许正式测试。保留版本号及已批准实施顺序。
3. **`docs/implement/BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md`**：更新 §2、安装升级测试目标和环境核验，使 CC-01 仅在 5555 迁移核验通过后恢复；当前未完成源码保持原状。
4. **当前可复用脚本**：更新 `tv/scripts/init_tv02_master_data.py`、`tv/scripts/init_tv03_master_data.py`、`tv/scripts/setup_worlddepot_test_project.py` 的示例连接目标为 5555/`odoo`；凭据从受限配置读取，不硬编码。脚本只供以后明确授权的测试运行，不在迁移中执行。
5. **历史 TV 证据：** 未改写 TV 报告、E2E 记录、已执行命令记录或历史结果。它们保留真实使用 55432 的事实；迁移报告注明环境统一时间点。
6. **现有 Odoo 启动配置：** 已在仓库外建立受限配置文件并将 8071 切换至 5555；凭证未进入 Git。原连接配置留作授权范围内的回滚依据。

## 8. 执行授权记录

用户已于 2026-12-30 明确授权迁移，并指定目标数据目录和备份目录。迁移验收通过后按用户指示恢复 CC-01。源数据库、源 Filestore 和 55432 PostgreSQL 实例仍保留；任何后续清理须另行授权。

## 9. 依据

- [测试环境核查报告 v1.0](BeeSmart_PDA_Builder_Test_Environment_Audit_v1.0.md)
- [项目 AGENTS.md](../../AGENTS.md)
- [Implementation Plan v1.0](BeeSmart_PDA_Builder_Implementation_Plan_v1.0.md)
- [CC-01 Work Package v1.0](BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md)
- [Odoo 18 官方系统配置文档](https://www.odoo.com/documentation/18.0/administration/on_premise/deploy.html)
- [Odoo 18 官方备份文档说明](https://www.odoo.com/documentation/18.0/administration/odoo_sh/getting_started/create.html)
- 本机 Odoo 18 源码：`odoo/cli/db.py`、`odoo/service/db.py`、`addons/web/controllers/database.py`（用于确认 CLI 参数、目标库已存在时的拒绝逻辑、ZIP/Filestore 打包/恢复及 Master Password 流程）。
