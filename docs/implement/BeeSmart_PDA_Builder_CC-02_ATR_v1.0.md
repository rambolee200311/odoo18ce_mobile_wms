# BeeSmart PDA Builder CC-02 自动化测试报告（ATR）v1.0

| 项目 | 结果 |
|---|---|
| 状态 | **CLOSED — PASS（按用户关闭评审结论）** |
| 执行日期 | 2026-12-30 |
| 工作包 | [CC-02 Work Package v1.0](BeeSmart_PDA_Builder_CC-02_Work_Package_v1.0.md) |
| 契约 | [CC-02 Contract v1.1](BeeSmart_PDA_Builder_CC-02_Contract_v1.1.md) |
| 实施记录 | [CC-02 IHR v1.0](BeeSmart_PDA_Builder_CC-02_IHR_v1.0.md) |
| 测试环境 | Odoo 18 CE；PostgreSQL `127.0.0.1:5555`；数据库 `pda_tv01`；HTTP `127.0.0.1:8071` |
| Addon | `pda_wms_builder`，版本 `18.0.1.0.2`，已安装 |

## 1. 验收范围

对照冻结 Work Package 核验唯一 Application/Page Definition JSON 协议、共享服务端校验、可信组件描述符、最小 OWL Component Resolver、配置驱动 Runtime、事件串行队列和页面生命周期隔离，并回归 CC-01 Application 发布及引用索引接口。关闭评审重点补足此前未覆盖的异步 Parser 串行、变量隔离、迟到 Validator、全目录 Descriptor 一致性和配置驱动 OWL 集成测试。

本 CC 不交付 Designer、ORM Action 执行器、用户自定义 JS 执行器、WMS 业务动作或真实库存操作。没有在数据库中保留测试 Application。按用户关闭评审要求未执行人工 HVR；应用发布与运行服务由真实 Odoo ORM 集成测试验证，浏览器 Hoot 使用 Runtime Provider 形状的发布响应验证解析器、动态组件树及扫码状态刷新。数据库发布服务到真实 WebClient 的人工完整业务旅程仍由后续集成验收负责。

## 2. 环境与安装升级

- 使用项目授权仓库外配置 `/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf`。检查确认目标为 `127.0.0.1:5555 / pda_tv01 / 8071`，没有创建数据库或增加端口。
- Addon 在 Odoo Apps 中完成升级；之后 Odoo ORM 确认版本为 `18.0.1.0.2`、状态为 `installed`，模型 `pda.wms.builder.component.descriptor` 已注册。
- 为在唯一授权的 8071 端口运行 Odoo 测试，按序正常停止现有服务、运行升级测试，再用同一配置恢复服务。最后 `/web/login` 返回 HTTP 200。
- 只通过 Odoo ORM 查询数据库；没有直接 SQL、psql 或数据库驱动写入。

## 3. 最终自动化测试结果

### 后端及 CC-01 回归

执行命令：

```bash
/Library/Frameworks/Python.framework/Versions/3.11/bin/python3 \
  /Users/lijianqiang/Documents/odoo-18.0/odoo-bin \
  -c '/Users/lijianqiang/Library/Application Support/Odoo/pda_tv01_5555.conf' \
  -d pda_tv01 -u pda_wms_builder --test-enable \
  --test-tags /pda_wms_builder --stop-after-init --log-level=test
```

最终 Odoo 测试结果日志：`/Users/lijianqiang/Library/Application Support/Odoo/backups/pda_tv01_5555_odoo.log`，最终运行记录为 2026-12-30 07:14:37，进程 PID 5220。

| 检查 | 结果 |
|---|---|
| 模块测试汇总 | **23 项，0 failed，0 error(s)** |
| Odoo `tests.stats` 行 | `pda_wms_builder: 31 tests, 0.55s, 862 queries`；测试运行器同时给出 23 项模块加载汇总，最终结果行确认 0 失败、0 错误 |
| CC-01 生命周期回归 | PASS：Application 发布快照、权限、引用索引、审计和管理视图现有测试随模块套件通过 |
| CC-02 Validator / Runtime Service | PASS：完整应用菜单与跨页引用校验、Page 局部校验提示、组件版本解析、授权发布页读取与拒绝未发布/未分配配置 |
| 发布到 Runtime 的后端链路 | PASS：样例 Application JSON 保存草稿，经共享 Validator 发布，`action_open_runtime()` 返回运行入口，再由 Runtime Service 读取发布页与同一受信 Descriptor 集合 |
| 补充后端定向测试 | PASS：2026-12-30 07:38:05，2/2；包括已安装 ORM Descriptor Service 与 OWL 注册名一致性、样例 Application 发布与 Runtime Service 集成。此前 07:37:31 的 descriptor 测试因测试正则未按注册表的逗号列表解析而失败；修正测试提取后通过。 |

首次模块运行发现测试 fixture 菜单缺少 Schema 要求的 `sequence` 与 `parentKey`，以及新建用户 fixture 与本数据库中的账户扩展字段不兼容。随后修正 fixture；最终完整模块运行通过。所有配置/用户测试使用 `TransactionCase`，测试事务结束后回滚。

### OWL / Hoot 浏览器测试

在真实 Odoo 浏览器测试页 `http://127.0.0.1:8071/web/tests` 筛选 `@pda_wms_builder/runtime_queue` 并运行：最终 **12/12 通过**。关闭评审前增加 3 项：发布 Application 响应到 Runtime/Resolver/OWL 的组件集成、异步 Parser 串行及事件变量隔离、迟到异步 Validator 生命周期保护。

- `trusted descriptors resolve only the registered OWL implementation`：可信描述符映射至已注册 OWL 实现；未知版本 fail closed。
- `independent OWL component registration is namespaced and rejects duplicates`：独立组件命名空间注册及重复注册拒绝。
- `the minimal registered component mounts and routes its click event`：注册组件真实 OWL 挂载及点击事件路由。
- `a published Application response resolves and renders its configured OWL page`：以测试替身响应模拟 Runtime ORM Provider 返回的已发布页和 Descriptor；验证服务调用参数、变量初始化、PageHeader/ActionBar/ActionButton 动态嵌套渲染、ScanInput Enter、事件 Action、state 绑定及 StatusMessage 刷新。
- `event queue serializes asynchronous work and retains FIFO order`、`asynchronous Parser calls are serialized and each event sees its own payload`：异步事件和 Parser FIFO；Parser 最大并发数为 1；各事件 payload 隔离。
- `a stale asynchronous parser result cannot update a newly loaded page`、`a late event result is ignored after Runtime unmount`、`late async Action output cannot assign state or run old-page follow-up work`、`late async Validator output cannot emit feedback or continue the old event`：切页/卸载后 Parser、Validator、Action 迟到结果都不改当前变量、不发旧页消息、不继续后续动作。
- `queue resumes after a rejected item and cancels pending events from the old page`、`queue overflow is explicit while the active item is awaiting`：异常恢复、旧页待处理事件取消、队列溢出反馈。

浏览器首次运行时未筛选而进入 Odoo 共用测试树；在停止时记录到 2,149 项已完成、16 项失败，页面列出的失败属于其他 Odoo 核心套件，CC-02 的 9 项当时尚未执行。随后显式筛选仅运行本 addon 的 9 项，结果 9/9 通过。该次全局队列中止不作为本 CC 的回归结果。

新增的发布页集成测试首次运行发现嵌套动态组件未随变量写入刷新。Runtime 在 `writeState()` 更新共享组件修订号后，目标 Hoot 套件最终为 12/12 通过。中间失败和修复不以外部模块测试失败抵消，也不重复执行全局 Hoot 测试树。

## 4. JSON 与 ORM 核验

通过 Odoo ORM 调用已安装的共享 Validator 校验 `data/examples/basic_application.json`：

| 结果 | 核验值 |
|---|---|
| 发布模式校验 | `valid=True` |
| Errors / Warnings | `[] / []` |
| 派生引用 | 5 条 |
| 页面 key | `home` |
| 已安装可信组件描述符 | 6 个：PageHeader、ScanInput、StatusMessage、TextInput、ActionButton、ActionBar |
| 测试后持久 Application 数 | 0 |

后端 `test_descriptor_service_contract_matches_registered_owl_components` 将 ORM Runtime Service 导出的所有 active Descriptor 与 OWL 源码注册表的实现 key 集合逐一比较，并核对模型 `key + version` 集合；发布页测试核对服务端返回的 Descriptor 与同一模型集合一致。前端 Hoot 通过真实 Resolver 消费上述 provider 形状的 Descriptor 并按组件 key/version 动态加载，未知版本拒绝。Application 集成测试链覆盖：

```text
Application JSON -> shared Validator -> Publish snapshot -> Runtime Service
                   -> Component Resolver -> OWL Renderer / event / binding refresh
```

其中前四段由真实 `pda_tv01` Odoo ORM 集成测试执行，后两段由真实浏览器 Hoot 使用同协议响应 fixture 执行；跨后端 HTTP 到 WebClient 的数据库持久化人工旅程没有在本 CC 重复做 HVR。发布快照读取仍通过 Odoo 权限和 Application 范围校验。

## 5. 静态检查

| 检查 | 结果 |
|---|---|
| Python AST 解析（models、tests） | PASS |
| XML 解析（组件描述符、安全规则、OWL templates） | PASS |
| JavaScript 语法（Runtime、组件、事件队列、Hoot tests） | PASS（包括 `writeState()` 绑定刷新修复） |
| `git diff --check` | PASS |
| Odoo Apps 升级后 HTTP 健康检查 | PASS，HTTP 200 |

## 6. 最终结论及边界

CC-02 Work Package 范围内：正式 addon 可安装升级；Application/Page 协议校验和引用提取工作；前后端使用相同可信组件描述契约；通用 OWL Runtime 及最小组件解析器已实现；FIFO 事件队列和迟到异步结果隔离通过自动化及浏览器 Hoot 测试；CC-01 回归通过。

**技术验收结论：PASS；CC-02 已关闭。** 冻结 Work Package 的测试覆盖缺口已补齐并通过后端定向 Odoo 测试及真实浏览器 Hoot。此关闭不代表 Designer、预览动作权限、ORM Action 执行、JS 执行或 WMS 业务页面已完成，也不代表最终集成 HVR/UAT。真实发布配置在 WebClient 中启动的人工业务旅程依 Implementation Plan 留在后续最终集成验收。
