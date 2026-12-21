# UI 设计与前端实现规范

适用于 aPaaS 配套前端（Vue3 + Ant Design Vue）。编写或修改任何页面、布局、组件样式前，**必须**先读本文件相关条目；视觉细节与 Demo 以参考资产为准。

> **参考资产（同目录）**
> - 页面结构细则：[`ui-structure-reference.md`](ui-structure-reference.md)
> - 视觉 Token / 组件 Demo（浏览器打开）：[`ui-spec-agent-reference.html`](ui-spec-agent-reference.html)

---

## UI-001: 规范加载顺序

涉及前端 UI 时，按下列顺序加载，禁止仅凭通用 UI 最佳实践：

| 顺序 | 文档 | 用途 |
| ---- | ---- | ---- |
| 1 | 本文件 `ui-design-standard.md` | 硬性条目（必须 / 禁止） |
| 2 | `ui-structure-reference.md` | L1/L2/L3、page-header、Split 细则 |
| 3 | `ui-spec-agent-reference.html` | Design Tokens、AntD 定制、公共组件 Demo |

与后端接口联调时，另按场景加载 `api-design-standard.md`；与 ARCH-007 前端技术栈冲突时，遵循铁律 **FOLLOW EXISTING CODE FIRST**。

---

## UI-002: Design Tokens 基线

颜色、圆角、间距、阴影必须使用规范 Token，禁止随意引入新主色或新阴影体系。

| Token | 值 | 说明 |
| ----- | -- | ---- |
| `--color-primary` | `#0053DB` | 品牌主色 |
| `--color-primary-hover` | `#3C7DFF` | Hover |
| `--color-primary-active` | `#0042AF` | Active |
| `--color-secondary` | `#DBE2FD` | 次级面色 |
| `--color-success` | `#52C41A` | 成功 |
| `--color-warning` | `#FA8C16` | 警告 |
| `--color-danger` | `#F24E4D` | 危险 |
| `--text-primary` | `#060E21` | 主文字 |
| `--text-secondary` | `#5E6986` | 次文字 |
| `--text-placeholder` / `--text-disabled` | `#ADB2C2` | 占位 / 禁用 |
| `--bg-l1` / `--bg-l2` / `--bg-l3` | `#EDEEF6` | 布局背景 |
| `--border-color` | `#E2E4EA` | 边框 |
| `--radius-sm` / `--radius-md` / `--radius-lg` / `--radius-card` | `6` / `8` / `12` / `16` px | 圆角阶梯 |
| `--shadow-card` | `0 2px 8px rgba(0,40,120,0.07), 0 12px 40px rgba(0,20,80,0.06)` | **仅** L3 Mega-Card 外层使用 |

生产主题通过 `a-config-provider :theme`（v4）+ `variables.less` + `:root` CSS 变量注入；禁止在业务组件内硬编码另一套品牌色。

✅ 正确：使用 `var(--color-primary)` 或 AntD theme token  
❌ 错误：业务页写死 `#1890ff`、紫色渐变主题、随意多层 glow 阴影

---

## UI-003: 三层布局骨架（L1 / L2 / L3）

所有非全屏页面必须使用统一三层骨架：

```
L1（系统级导航） | L2（应用级导航，可选） | L3（内容区 Mega-Card）
```

| 层级 | 宽度 | 背景 | 说明 |
| ---- | ---- | ---- | ---- |
| L1 | 展开 `160px` / 折叠 `80px` | `#EDEEF6` | 所有页面都有；选中态：主色底 + 白字 |
| L2 | 固定 `210px` | `#EDEEF6` | 仅应用级页面；选中态：白底 + 主色字 + `font-weight: 700` |
| L3 | `flex: 1` | `#EDEEF6` + 内嵌白底 Mega-Card | 承载 page-header + page-content |

硬性约束：

- L1/L2 **无右侧实线边框**；L2 可用极淡 `border-left: 1px solid rgba(0,0,0,0.04)`
- L3 外层 `padding: 12px`；内部模块间距默认 `12px`
- 全屏路由（如设计器）通过 `route.meta.fullscreen` 隐藏 L1/L2
- **有 L2**：交付、设计、健康、设置
- **无 L2**：工作台、应用管理、服务目录、公共组件、环境管理、管理视角、架构治理、数据标准、系统设置

---

## UI-004: L3 Mega-Card 与 page-header

L3 内必须为单个 L3-card（Mega-Card），上下结构：

```
L3-card
├── page-header（flex-shrink: 0）
└── page-content（flex: 1）
```

| 属性 | 要求 |
| ---- | ---- |
| 圆角 | `16px`（`--radius-card`） |
| 阴影 | 仅外层使用 `--shadow-card`；内部模块禁止阴影，仅用边框 |
| 边框 | `1px solid rgba(255,255,255,0.8)` |
| page-header | 白底轻页头；禁止大色块、重阴影、独立悬浮卡片式头部 |
| page-header padding | 基线 `12px 20px`，底部分割线 |
| 面包屑（有 L2） | `13px`，`text-tertiary`，格式：`L1页面名 / 应用名` |
| 标题 | `16px` / `font-weight: 600`；有 L2 时为 L2 菜单名，无 L2 时为页面名 |

公共组件 `PageHeader` 若带右侧操作区，可使用 `min-height: 56px`、`padding: 20px`，但视觉语言仍须白底轻页头，不得引入冲突样式。

`page-content` 内模块可上下堆叠、左右并排或混合；规范约束容器层级与视觉语言，不强制内部必须左右平铺。

---

## UI-005: page-content 模式（Split / Non-split）

| 模式 | 结构 | 适用 | 示例 |
| ---- | ---- | ---- | ---- |
| Split | List（左 `280~300px`，基线 `288px`）+ Detail（右 `flex:1`） | 列表 + 详情 | 交付页、版本管理 |
| Non-split | 无左右分栏，直接承载内容 | 独立内容页 | 工作台、健康、设置 |

Split 正式基线为 **M — 线框精致平衡**：白底、细分割线、轻边框分组、高信息密度。

| 区域 | 必须 | 禁止 |
| ---- | ---- | ---- |
| List 容器 | 白底 + 右侧分割线 | 浅灰底区分左右、悬浮卡片组 |
| List Item | 扁平行项 + 下边框分隔 | 一组组独立悬浮小卡片（非封面/富媒体场景） |
| List Item Active | 浅蓝底 + 左侧 `3px` 主色条 + 标题主色 | 重阴影、粗描边抢焦点 |
| Detail Header | 白底；第一行「标题 + 状态 + 右侧主操作」；第二行元信息 | 默认 detail footer（操作随滚动离开视野） |
| Detail Content | `section-card`（`1px` 边框 + `12px` 圆角 + 无阴影）组织 | 裸露堆叠无分组 |

Detail Header 默认不设 footer；仅长表单提交、分步流程、批量确认等场景允许底部操作区。

Section 标题栏：

1. **纯标题**：`13px` / `700`，浅灰底 + 底部分割线  
2. **标题 + 描述**：描述 `12px` 次级色，与标题间距 `4px`；描述不放按钮/筛选器  

---

## UI-006: Ant Design Vue 组件使用

生产代码必须使用 `a-*` 组件（如 `a-button`、`a-tag`、`a-table`），禁止用纯 CSS 模拟 AntD 组件冒充生产实现。参考 HTML 中的 Demo 仅用于视觉对齐。

### 按钮（UI-006-BTN）

| 规则 | 要求 |
| ---- | ---- |
| 尺寸 | Large `40px` / 默认 `32px` / Small `24px`；与同排 Input/Select 高度对齐 |
| Primary 唯一 | **一个区域只能有一个** `type="primary"` |
| 两字空格 | 两字中文按钮中间加半角空格（如「保 存」「取 消」） |
| Danger | 必须配合 `a-popconfirm` 二次确认 |

### 标签 / 表格 / 弹层

- 状态用 Tag（pastel / solid / outline 按语义）；禁止用「左侧细色条」表达 Diff/状态（统一底色 + 边框色）
- Table：表头浅灰底、行 Hover 弱反馈；外层可用轻边框圆角容器
- Modal / Popconfirm：破坏性与高风险操作必须二次确认

---

## UI-007: 公共组件约束

| 组件 | 路径约定 | 硬性要求 |
| ---- | -------- | -------- |
| PageHeader | `src/components/PageHeader.vue` | 白底轻页头；支持 title / breadcrumbs / showBack / `#extra` |
| EmptyState | `src/components/EmptyState.vue` | 无数据表格/列表/画布必须使用；宜附 Primary 引导按钮 |
| TableCard | 表格卡片容器 | 白底 + 边框 + 圆角；内部无阴影 |
| VersionListPanel | Split 左栏基线 | 白底扁平列表；禁止回退为悬浮小卡片组（封面/富媒体列表除外） |

---

## UI-008: 交互体验底线

| 规则 | 要求 |
| ---- | ---- |
| 反馈闭环 | 任何网络请求操作必须有 Loading + `message.success` / `message.error` |
| 滚动条 | **严禁** L3 内容区全局双层滚动条；用 Flex + `min-height: 0` + 内部 `overflow-y: auto` |
| 空状态 | 无数据必须 EmptyState + Primary 引导 |
| 排版模式 | 严禁同一列表容器混用「柔光卡片」与「网格密排」 |
| Skeleton | 列表/表格加载优先骨架屏，避免空白闪烁 |

✅ 正确：按钮 `loading` + 结束后 Toast；列表区独立滚动  
❌ 错误：无反馈静默失败；body 与面板同时出现滚动条

---

## UI-009: 交付计划域（及相关页）

适用于交付计划、概要设计、同步历史对比等关联页面；Split 左栏遵循 UI-005 / VersionListPanel。

| 规则 | 要求 |
| ---- | ---- |
| L3 分层 | 灰底承载 + 白底模块卡片；卡片 `bg-white + border + rounded-xl`，去阴影 |
| 右侧详情 Header | Header 与 Body 分层，底部分割线 |
| 模块间距 | 同层级 `16px`；跨层重点模块 `24px` |
| 卡片标题 | 同一页面内统一；默认标题在卡片 Header 内 + 底部分割线 |
| 设计态分栏 | 约 `4:6`（左设计状态/评审，右需求列表）；三类卡片统一无阴影 |
| 需求列表行 | 行高紧凑；正文 `13–14px`，次信息 `12px` |

---

## UI-010: 实现检查清单

| 检查项 | 优先级 | 检查方法 | 合格标准 | 证据材料 |
| ------ | ------ | -------- | -------- | -------- |
| UI-010-01 已加载 UI-001~009 相关条目 | P0 | 评审确认读取记录 / CR 说明 | 未凭通用实践编写布局与组件 | CR 记录 |
| UI-010-02 Token / 主色未私自替换 | P0 | 搜硬编码色值、主题配置 | 主色为 `#0053DB` 体系 | Diff / 主题配置 |
| UI-010-03 L1/L2/L3 骨架符合 UI-003 | P0 | 对照页面截图与布局组件 | 宽度、背景、全屏 meta 正确 | 截图 |
| UI-010-04 Mega-Card 仅外层阴影 | P0 | 检查内部卡片 box-shadow | 内部无阴影 | 样式 Diff |
| UI-010-05 Split 采用 M 基线扁平列表 | P0 | 对照左栏实现 | 非悬浮卡片组 | 截图 |
| UI-010-06 Primary 唯一 + 两字空格 | P1 | 扫操作区按钮 | 每区一个 Primary；两字有空格 | 截图 |
| UI-010-07 破坏性操作有 Popconfirm | P0 | 搜删除/清空等入口 | 均有二次确认 | 代码 |
| UI-010-08 无双层滚动条 | P0 | 浏览器实际滚动 | 仅内容区内部滚动 | 手工验证 |
| UI-010-09 空状态使用 EmptyState | P1 | 空数据路径走查 | 有统一空态 + 引导 | 截图 |
| UI-010-10 生产使用 a-* 组件 | P0 | 禁止纯 CSS 假按钮进生产 | 使用 AntD Vue 组件 | 代码 |

---

## 关联索引

| 场景 | 条目 / 资产 |
| ---- | ----------- |
| 写前端页面前 | UI-001 ~ 010 |
| 调布局骨架 | UI-003、UI-004 + `ui-structure-reference.md` |
| 调 Split 列表详情 | UI-005 + HTML §3.3 |
| 改主题色 / 字号 | UI-002 + HTML §1 |
| 改按钮标签表格 | UI-006 + HTML §2 |
| 交互与空态 | UI-007、UI-008 |
| 交付/设计域页面 | UI-009 + HTML §6 |
| 前端技术栈版本 | ARCH-007、STACK（Vue3） |
