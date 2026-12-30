# BeeSmart PDA Builder 测试环境迁移实施及验收报告 v1.0

| 属性 | 内容 |
|---|---|
| 状态 | PASS — 迁移验收通过 |
| 执行日期 | 2026-12-30 |
| 授权依据 | 用户批准《测试环境迁移方案 v1.0》并明确授权备份、恢复、连接配置切换和 Odoo HTTP 重启 |
| 源 | PostgreSQL `127.0.0.1:55432` / `pda_tv01`；源 `data_dir` 为 Odoo 默认目录 |
| 目标 | PostgreSQL `127.0.0.1:5555` / `pda_tv01`，角色 `odoo`；Odoo HTTP `127.0.0.1:8071` |
| 目标 `data_dir` | `~/Library/Application Support/Odoo/pda_tv01_5555` |
| 关联方案 | [测试环境迁移方案 v1.0](BeeSmart_PDA_Builder_Test_Environment_Migration_Plan_v1.0.md) |

## 1. 结论

迁移通过 Odoo 18 官方数据库 CLI 完成。目标库恢复后，源/目标 ORM 基线、模块、用户权限、候选业务模型记录指纹及附件内容指纹相符；两个 Filestore 逐文件 SHA-256 比对无缺失、无额外、无内容差异。Odoo 8071 已使用受限的目标配置连接 5555；迁移后的 ORM 查询成功，`/web/login` 返回 HTTP 200。

PostgreSQL 55432、源 `pda_tv01` 及源 Filestore 均保留，未停止、覆盖或删除。5555 上原来未初始化的同名库通过 Odoo 官方 rename 留存为 `pda_tv01_pre_migration_20261230`。未重新初始化主数据、未重新执行 TV-01/02/03、未安装或升级任何模块。

因此满足迁移验收条件，按用户指示恢复 CC-01 实施。

## 2. 执行记录

1. 对源 `pda_tv01` 建立只读 ORM 基线，确认源 `data_dir` 为 `/Users/lijianqiang/Library/Application Support/Odoo`；原有 Filestore 位于该目录下的 `filestore/pda_tv01`。
2. 按迁移方案使用 Odoo 18 官方命令 `odoo-bin db dump` 导出完整 ZIP 备份。备份位于仓库外授权目录 `~/Library/Application Support/Odoo/backups/`。
3. 校验 ZIP 可读取，`zip.testzip()` 无错误；包含 `dump.sql`、`manifest.json` 和 481 个 Filestore 文件。Manifest 标记 Odoo 18.0 及 94 个已安装模块。
4. 停止的是 Odoo HTTP 进程以冻结应用写入；PostgreSQL 55432 保持运行。通过 Odoo 官方 `db rename` 将目标上未初始化的同名库改名为 `pda_tv01_pre_migration_20261230`，未使用 `--force`。
5. 使用 Odoo 官方 `db load --move` 把备份恢复为目标 `pda_tv01`，并使用隔离的目标 `data_dir`。未使用裸 `pg_dump`/`psql` 或手动复制数据库/Filestore。
6. 通过源、目标 Odoo ORM 比对后，使用仓库外受限配置 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf` 切换 Odoo 8071 至目标。配置权限为仅当前用户可读；密码没有写入仓库或报告。
7. 目标 Odoo HTTP 成功启动，日志记录数据库连接 `odoo@127.0.0.1:5555` 和 HTTP `8071`。切换后 ORM 再次加载 `pda_tv01` 并复核数据；HTTP 登录页返回 200。

备份 SHA-256：

```text
8cae03fbd7f22602a60bde8305206b88274152a66cea0b7397897cdfc1a81d05
```

ZIP 大小为 29,463,077 字节。报告不包含数据库凭证、管理员密码、附件原文或数据库转储。

## 3. ORM 核对

源库及目标库均通过 Odoo Registry 加载。所有数据库记录检查均通过 Odoo ORM 完成；权限关系按集合规范化后进行对比，避免 Many2many 顺序造成误报。

| 核对项 | 源值 | 目标值 | 结果 |
|---|---:|---:|---|
| 已安装模块 | 94 | 94 | 一致；name/state/version 指纹一致 |
| 内部用户 | 4 | 4 | 一致；login/active/company/groups 关系一致 |
| 联系人/合作伙伴 | 11 | 11 | 一致 |
| 产品 | 8 | 8 | 一致 |
| 仓库 | 4 | 4 | 一致 |
| 库位 | 25 | 25 | 一致 |
| 库存量记录 | 34 | 34 | 一致 |
| 库存移动 | 18 | 18 | 一致 |
| 拣货单 | 6 | 6 | 一致 |
| 库存移动明细 | 32 | 32 | 一致 |
| 包装/Package | 26 | 26 | 一致 |
| LOT/SN | 45 | 45 | 一致 |
| WorldDepot 入库单及行 | 6 单 / 18 行 | 6 单 / 18 行 | 一致；ORM 稳定字段和关系指纹匹配 |
| 托盘货物行 | 18 | 18 | 一致 |
| WorldDepot 出库单 | 0 | 0 | 一致；未构造数据 |
| 附件记录 | 42 | 42 | 一致；元数据/内容 hash 指纹匹配 |

候选模型的记录计数及稳定字段/关系指纹比较通过。ORM 读取源与目标附件均无错误；41 条有 Filestore 文件的附件均可读取。密码 hash、会话、令牌和凭证不在比较或报告范围内。

## 4. Filestore 核对

| 项目 | 源 `data_dir` | 目标 `data_dir` | 结果 |
|---|---:|---:|---|
| 文件数 | 481 | 481 | 一致 |
| 文件总字节 | 108,545,831 | 108,545,831 | 一致 |
| 相对路径缺失 | — | 0 | 通过 |
| 额外文件 | — | 0 | 通过 |
| SHA-256 内容不匹配 | — | 0 | 通过 |

源路径为 `/Users/lijianqiang/Library/Application Support/Odoo/filestore/pda_tv01`；目标路径位于独立的 `~/Library/Application Support/Odoo/pda_tv01_5555/filestore/pda_tv01`。两者保持隔离。

## 5. 服务切换与数据安全

- Odoo 8071 当前由目标配置启动，目标连接为 `127.0.0.1:5555`，数据库 `pda_tv01`，角色 `odoo`，HTTP 端口 `8071`。
- 目标配置指向独立 `data_dir`；配置文件位于仓库外，不纳入 Git。
- 切换后 `/web/login` 返回 HTTP 200；目标 Odoo Registry 与只读 ORM 复核通过。
- PostgreSQL 55432 进程、源数据库和源 Filestore 未停止或删除；当前仍保留供用户后续决定。
- 5555 上原未初始化库保留为 `pda_tv01_pre_migration_20261230`；未删除任何数据库。
- 未执行主数据初始化脚本；未运行 TV；未安装/升级模块；未写入仓储业务数据。
- 历史 TV 报告、E2E 记录和历史命令未更改。它们如实保留迁移前使用 55432 的证据。

## 6. 文档与脚本更新

- `AGENTS.md`：更新唯一默认测试目标、受限 Odoo 配置、迁移源实例保护要求。
- `docs/implement/BeeSmart_PDA_Builder_Implementation_Plan_v1.0.md`：更新环境及连接前核验基线，版本号和 CC 顺序保持不变。
- `docs/implement/BeeSmart_PDA_Builder_CC-01_Work_Package_v1.0.md`：更新环境、授权历史和当前连接目标；原有未提交 CC-01 修改予以保留。
- `tv/scripts/init_tv02_master_data.py`、`tv/scripts/init_tv03_master_data.py`、`tv/scripts/setup_worlddepot_test_project.py`：示例改用仓库外受限目标配置，不硬编码连接凭证；标明历史初始化脚本不能作为 CC 的默认步骤。
- `BeeSmart_PDA_Builder_Test_Environment_Migration_Plan_v1.0.md`：标注已授权执行、验收通过并链接本报告。
- 历史 TV 报告不改写。

## 7. CC-01 后续

迁移已通过，CC-01 按授权继续。实施使用 Odoo `8071` / `pda_tv01`，每次安装/升级前通过目标配置和 ORM 确认数据库。保留迁移前工作区中的 `addons/pda_wms_builder/` 和 CC-01 Work Package 未提交修改，不清理、不覆盖。后续按 CC-01 范围完成 addon、自动化及组件集成测试、缺陷修复和回归，并提交 ATR/IHR；不进入 CC-02。

## 8. 验收清单

- [x] 官方 Odoo ZIP 备份有效，包含 DB、manifest 和 Filestore。
- [x] 目标同名未初始化库使用官方 rename 留存，未覆盖或删除。
- [x] 目标 `pda_tv01` 已使用 Odoo 官方流程恢复。
- [x] 模块、用户权限、主数据、业务记录及附件 ORM 核对一致。
- [x] 源/目标 Filestore 文件数、大小和逐文件 SHA-256 一致。
- [x] Odoo 8071 使用 PostgreSQL 5555 的目标配置，HTTP 与 ORM 健康检查通过。
- [x] 源 PostgreSQL 55432、源数据库和源 Filestore 保留。
- [x] 未初始化主数据、未重跑三轮 TV、未安装或升级模块。
- [x] 环境文档与可复用脚本已更新，历史 TV 证据保持不变。
