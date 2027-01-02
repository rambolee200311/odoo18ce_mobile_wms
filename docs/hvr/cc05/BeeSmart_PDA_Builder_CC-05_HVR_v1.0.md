# BeeSmart PDA Builder CC-05 HVR v1.0

## 验证信息

| 项目 | 记录 |
|---|---|
| 验证目的 | 对 Builder 产品自身进行真实浏览器人工验证；不验证真实 WMS 作业 |
| 环境 | Odoo `http://127.0.0.1:8071`；数据库 `pda_tv01`；本机 Odoo 配置连接 PostgreSQL `127.0.0.1:5555` |
| 操作方式 | Codex 内置浏览器，已登录现有 Builder Administrator |
| Application | `CC-05 HVR — Builder Walkthrough`，ORM ID 297，owner 标签 `TV Pallet Customer` |
| 配置结果 | Draft revision 4；Published v1；2 个菜单、2 个页面 |
| 复制结果 | `CC-05 HVR — Builder Walkthrough (Copy)`，ORM ID 351；独立 Draft revision 1，2 个菜单、2 个页面，无发布版本 |
| HVR 结论 | **PASS**（CC-05 Builder 工具交互范围） |

## 真实浏览器操作记录

| 步骤 | 实际操作及结果 |
|---|---|
| Workspace | 打开 Builder Workspace，确认最近修改排序、Application 卡片、创建入口和公共资源入口可见。之后原应用为 Published，复制件为 Draft。见截图 01。 |
| Application 创建 | 在 Workspace 创建 HVR Application，并通过 Application Designer 设置名称及既有 `TV Pallet Customer` owner 标签。没有修改 owner 主数据。 |
| 菜单与页面 | 创建 `HVR Scan Details` 页面及相应菜单；保留 Home 项。Application Designer 显示两条菜单和两个页面。见截图 02。 |
| Page Designer | 从组件库拖入/插入 Page Header、Record Card List 和 Scan Input；编辑标题、占位提示等属性；通过移动端画布、结构树、Properties/Variables/Events 页签检查配置。见截图 03。 |
| ORM Action 配置 | 从事件编辑器打开既有 Action 管理入口，建立只读的 `res.users.name_search` 测试 Action。事件参数 `name` 绑定 `event.value`，返回值绑定 `state.userSearchResults`。实际配置见截图 04。 |
| 保存与重新打开 | 保存页面草稿，退出回 Application Designer，再从 Page 列表重新打开；组件、属性、事件 Action、参数和返回绑定仍存在。ORM 显示 Application 草稿 revision 4。 |
| 纯 UI Preview | 打开 Preview，显示 `UI Preview` 与 `Business actions disabled · no ORM writes` 标记；输入 `CC05-PREVIEW-NO-WRITE` 并按 Enter 后，显示 `UI Preview — configured actions are disabled.`，无 Action 结果。见截图 05。 |
| 返回上下文 | 点击 `Back to Designer` 后返回相同 Application/Page Designer；页面结构仍有三个组件，Scan Input 的 `scan` 事件仍配置该 Action 及映射。 |
| 配置校验 | 在 Application Designer 点击 Validate，显示 `Application Definition is valid.`。 |
| 发布 | 发布成功；界面显示 Published v1。ORM 确认发布快照含 2 个菜单、2 个页面，并索引对 Action 的配置引用。 |
| Application 复制 | 从 Workspace 执行 Copy，出现 `Application copied to an independent draft.`。ORM 确认副本有独立 stable key、包含原有 2 菜单/2 页面且无发布快照。 |
| Hoot 浏览器测试 | 打开 `/web/tests?debug=assets&filter=%40pda_wms_builder`，刷新后显示 37/37 passed。见截图 06。 |

## 关键 ORM 交叉核对

以下只读取测试配置，不涉及真实库存：

- 原应用 297：草稿 revision 4，`published_version_id` 对应 v1；发布 JSON 中 menus/pages 均为 2。Action 引用路径为 `$.pages[1].page.regions.content[1].events.scan.calls[0]`。
- 复制应用 351：草稿 revision 1；独立 stable key；菜单/页面定义各 2；`published_version_id` 为空。
- Action 164：`res.users.name_search`，可信 Method 已登记、Action 启用，参数 schema 为一个必填 string，返回 schema 为 array。Preview 流程未调用该 Action。
- 所有数据检查均经 Odoo ORM 完成；没有使用直接 PostgreSQL/SQL 接口。

## 截图证据

### Builder Workspace

![Builder Workspace：原应用已发布，复制应用为草稿](01_builder_workspace.jpg)

### Application Designer

![Application Designer：菜单树、页面列表、配置与发布入口](02_application_designer.jpg)

### Page Designer

![Page Designer：组件库、移动端画布、属性面板](03_page_designer.jpg)

### Page Designer 事件和 ORM Action 配置

![Scan Input 的事件 Action、输入参数和结果绑定](04_page_action_binding.jpg)

### 独立纯 UI Preview

![OWL Runtime 纯 UI Preview：Action 禁用，输入后显示安全提示](05_pure_ui_preview.jpg)

### Hoot 自动化测试结果

![Odoo Hoot 页面显示 37/37 测试通过](06_owl_tests.jpg)

## 限制

- Preview 只验证 Builder 中的 UI、组件布局和禁用行为；没有授权或执行真实业务 Action/Validate，也没有改变 WMS 数据或库存。
- 本次是内置浏览器模拟页面操作，不代表实体 PDA、扫码枪、摄像头、声音/振动设备验收。
- Mock Action、授权真实业务测试、JS 编辑/执行及调试能力归 CC-06；真实业务全流程 HVR 与 UAT 仍按计划留在 CC-09。
