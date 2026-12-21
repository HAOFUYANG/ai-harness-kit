# 页面结构规范

> **规范地位**：本文件是 UI 布局细则参考。硬性条目以 [`ui-design-standard.md`](ui-design-standard.md)（UI-001~010）为准；视觉 Token 与组件 Demo 见 [`ui-spec-agent-reference.html`](ui-spec-agent-reference.html)。  
> Agent 编写页面前：先读 `ui-design-standard.md`，再按需读本文件与 HTML。

---

## 1. 整体布局

所有非全屏页面共享统一的三层布局结构：

```
┌──────────────────────────────────────────────────────────────────┐
│ L1 (160px / 80px 折叠) │ L2 (210px, 可选) │ L3 (flex: 1)        │
│                        │                  │                      │
│  系统级导航              │  应用级导航        │ ┌─ L3-card ──────┐ │
│                        │                  │ │ page-header     │ │
│                        │                  │ ├─ page-content   │ │
│                        │                  │ └─────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

| 层级 | 宽度 | 说明 |
|------|------|------|
| L1 | 展开 `160px` / 折叠 `80px` | 系统级侧边栏，所有页面都有 |
| L2 | 固定 `210px` | 应用级侧边栏，仅应用级页面有 |
| L3 | `flex: 1` | 内容区，承载页面实际内容（内嵌 Mega-Card） |

全屏路由（如设计器）通过 `route.meta.fullscreen` 隐藏 L1/L2。

---

## 2. L1 — 系统级导航

- 背景：`#EDEEF6`
- 选中态：主色底 + 白字
- **无右侧实线边框**
- 所有页面都有 L1

---

## 3. L2 — 应用级导航

固定 `210px` 宽度，仅应用级页面有。

- 背景：`#EDEEF6`
- 选中态：白底 + 主色字 + `font-weight: 700`
- 可用极淡左边框：`border-left: 1px solid rgba(0,0,0,0.04)`，禁止右侧实线边框

**有 L2 的页面**：交付、设计、健康、设置

**无 L2 的页面**：工作台、应用管理、服务目录、公共组件、环境管理、管理视角、架构治理、数据标准、系统设置

---

## 4. L3 — 内容区

L3 外层 `padding: 12px`，背景 `#EDEEF6`。内部包含一个 L3-card（Mega-Card），L3-card 为上下结构：

```
L3-card (flex-direction: column)
├── page-header（上方，固定高度 / flex-shrink: 0）
└── page-content（下方，flex: 1）
```

Mega-Card 属性：

| 属性 | 值 |
|------|-----|
| 圆角 | `16px` |
| 阴影 | `0 2px 8px rgba(0,40,120,0.07), 0 12px 40px rgba(0,20,80,0.06)`（**仅外层**） |
| 边框 | `1px solid rgba(255,255,255,0.8)` |
| 背景 | `#FFFFFF` |
| 内部模块 | 无阴影，仅 border；编排可为纵向 / 横向 / 混合 |

---

### 4.1 page-header

page-header 位于 L3-card 顶部，包含面包屑（可选）和标题。

正式规范采用白底轻页头，不使用大色块、重阴影或独立卡片式头部。

**有 L2 时（应用级页面）**

```
page-header
├── 面包屑：L1 页面名 / 应用名称
└── 标题：L2 菜单名
```

示例：
```
应用管理 / 智慧零售
设计
```

**无 L2 时（系统级页面）**

```
page-header
└── 标题：页面名
```

示例：
```
工作台
```

| 字段 | 样式 | 说明 |
|------|------|------|
| 面包屑 | `13px`, text-tertiary | 仅应用级页面显示，格式：`L1页面 / 应用名` |
| 标题 | `16px`, `font-weight: 600` | 始终显示 |
| 容器 | 白底，`padding: 12px 20px`，底部分割线 | 与下方 page-content 形成清晰层级 |

公共组件 `PageHeader`（可含右侧操作区）允许 `min-height: 56px` / `padding: 20px`，但必须保持同一白底轻页头语言，详见 UI-004。

---

### 4.2 page-content

page-content 有两种模式。

注意：`page-content` 的「模块排布方式」不固定。即使在同一个 L3-card 内，模块也可以是上下堆叠、左右并排或混合组合；规范约束的是容器层级、留白、边框和视觉语言，不强制模块必须左右平铺。

#### 模式 A：Split（左右分栏）

适用于列表 + 详情的页面。

正式基线采用 `M — 线框精致平衡`：白底、细分割线、轻边框分组、高信息密度。

```
page-content (flex: row)
├── List（左侧，固定宽度 280px ~ 300px，基线 288px）
└── Detail（右侧，flex: 1）
```

```
┌────────────┬─────────────────────────────────────┐
│ List       │ Detail                              │
│ (280~300px)│ (flex: 1)                           │
│            │                                     │
│  列表项     │  详情头部                            │
│  列表项     │  内容区                              │
│  列表项     │  操作区                              │
│            │                                     │
└────────────┴─────────────────────────────────────┘
```

使用 Split 模式的页面：
- 交付页：左侧交付列表，右侧交付详情
- 设计页 → 版本管理页：左侧版本列表，右侧版本详情

**Split 详细规则**

| 区域 | 规则 | 说明 |
|------|------|------|
| List 容器 | 白底，固定宽度 `288px`（允许 `280px ~ 300px`），右侧分割线 | 不再使用浅灰底区分左右区域 |
| List Header | `padding: 12px 16px`，标题 `13px/700`，数量信息 `12px/500` | 只承担列表标题与数量，不抢视觉重心 |
| List Item | 扁平行项，默认白底，仅用下边框分隔 | 不使用一组组独立悬浮卡片 |
| List Item Hover | 浅灰底 | 仅提供弱反馈，不增加阴影或描边 |
| List Item Active | 浅蓝底 + 左侧 `3px` 主色条 + 标题主色 | 作为唯一强状态表达 |
| Detail Header | 白底，`padding: 16px 20px`，底部分割线 | 组织「标题 + 状态 + 右侧主操作 + 元信息」 |
| Detail Content | 白底，`padding: 16px 20px 24px` | 与 detail header 左右对齐，底部保留额外缓冲 |

**Detail Header 结构**

```text
detail-header
├── 第一行：标题 + 状态标签 + 右侧主操作
└── 第二行：元信息（创建人 / 创建时间 / 最近编辑 / 基于版本 / 关联交付）
```

要求：
- 标题字号 `16px`，字重 `700`
- 状态标签紧跟标题，不单独占一行
- 主操作按钮放在第一行右侧，保证首屏可见
- 元信息使用 `12px` 次级文字，允许换行
- 默认不设置 detail footer，避免操作按钮随滚动离开视野
- 只有长表单提交、分步流程、批量确认等场景，才允许额外底部操作区

**Detail Content 结构**

正文区统一使用 section 容器组织内容，不直接裸露堆叠内容块：

```text
detail-content
├── section-card
│   ├── section-title
│   └── section-body
├── section-card
└── section-card
```

要求：
- `section-card`：`1px solid border` + `12px` 圆角 + 无阴影
- `section-title`：浅灰底，`padding: 12px 16px`，底部分割线；支持「纯标题」与「标题 + 描述」两种模式
- `section-body`：默认不额外放大留白，优先让列表、表格、统计块直接沿边框展开
- 区块之间使用 `16px` 垂直间距

**Section 标题栏两种模式**

1. 纯标题
   - 结构：仅标题文本
   - 样式：`13px`、字重 `700`、浅灰底、底部分割线
   - 场景：标题本身已经足够表达语义，如「待处理」「资产情况」「设计历史」

2. 标题 + 描述
   - 结构：标题在上，描述在下
   - 样式：标题保持 `13px`、字重 `700`；描述 `12px`、常规字重、次级文字色，和标题间距 `4px`
   - 场景：需要补充规则说明、统计口径、阅读提示、风险说明的分组

约束：
- 描述只承担解释作用，不放按钮、不放筛选器、不承担主要操作
- 如果标题栏需要操作，操作应放在标题行右侧，不能和描述混排
- 没有解释性信息时，不要为了「看起来完整」强行加描述

**Detail Content 推荐表达方式**

- 行项列表：用于待处理、影响项、历史记录
- 统计网格：用于资产数量、影响半径等数字型信息
- 表格：用于风险、对比、清单类信息
- 状态与动作：状态统一用 tag，动作优先放入 detail-header；正文区仅保留轻按钮或文本链接

#### 模式 B：Non-split（无分栏）

适用于独立内容页面，无左右分栏。

```
page-content
└── （页面实际内容）
```

使用 Non-split 模式的页面：
- 工作台、健康页、设置页等

---

## 5. CSS 实现参考

变量名与 [`ui-spec-agent-reference.html`](ui-spec-agent-reference.html) 中 `:root` 对齐；生产代码优先用 CSS 变量 / 主题 Token。

```css
/* L3 容器 */
.L3 { flex: 1; display: flex; flex-direction: column; background: var(--bg-l3, #EDEEF6); padding: 12px; }

/* L3 卡片（Mega-Card） */
.L3-card {
  flex: 1; display: flex; flex-direction: column;
  background: #fff; border-radius: 16px;
  box-shadow: 0 2px 8px rgba(0,40,120,0.07), 0 12px 40px rgba(0,20,80,0.06);
  border: 1px solid rgba(255,255,255,0.8);
  overflow: hidden; min-height: 0;
}

/* 页面头部 */
.page-header {
  padding: 12px 20px; display: flex; flex-direction: column;
  justify-content: center; border-bottom: 1px solid var(--border-color, #E2E4EA); flex-shrink: 0;
  background: #fff;
}
.ph-crumb { font-size: 13px; color: var(--text-placeholder, #ADB2C2); margin-bottom: 2px; }
.ph-crumb span { margin: 0 4px; }
.ph-title { font-size: 16px; font-weight: 600; }

/* Split 布局 */
.split-layout { flex: 1; display: flex; overflow: hidden; min-height: 0; background: #fff; }

/* 左侧列表 */
.list-panel {
  width: 288px; border-right: 1px solid var(--border-color, #E2E4EA);
  background: #fff; display: flex; flex-direction: column; min-height: 0; flex-shrink: 0;
}
.list-panel__header {
  padding: 12px 16px; border-bottom: 1px solid var(--border-color, #E2E4EA);
  font-size: 13px; font-weight: 700; background: #fff;
}
.list-panel__item {
  padding: 12px 16px; background: #fff; border-bottom: 1px solid var(--border-color, #E2E4EA);
}
.list-panel__item:hover { background: var(--bg-subtle-grey-2, #F9F8F8); }
.list-panel__item.is-active {
  padding-left: 13px; border-left: 3px solid var(--color-primary, #0053DB);
  background: rgba(230,244,255,0.7);
}

/* 右侧详情 */
.detail-panel { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.detail-panel__header {
  padding: 16px 20px; background: #fff; border-bottom: 1px solid var(--border-color, #E2E4EA);
}
.detail-panel__header-main {
  display: flex; align-items: center; gap: 8px;
}
.detail-panel__header-actions {
  margin-left: auto; display: flex; gap: 8px;
}
.detail-panel__body {
  flex: 1; padding: 16px 20px 24px; overflow-y: auto; background: #fff; min-height: 0;
}
.section-card {
  margin-bottom: 16px; border: 1px solid var(--border-color, #E2E4EA); border-radius: 12px; overflow: hidden;
}
.section-card__title {
  padding: 12px 16px; background: var(--bg-subtle-grey-2, #F9F8F8); border-bottom: 1px solid var(--border-color, #E2E4EA);
  font-size: 13px; font-weight: 700;
}
.section-card__title-desc {
  margin-top: 4px; font-size: 12px; font-weight: 400; line-height: 1.6; color: var(--text-secondary, #5E6986);
}
```

---

## 6. 关联规范

| 文档 | 路径 |
| ---- | ---- |
| UI 硬性条目（权威） | [`ui-design-standard.md`](ui-design-standard.md) |
| UI 视觉 / 组件 Demo | [`ui-spec-agent-reference.html`](ui-spec-agent-reference.html) |
| 前端技术栈 | [`tech-stack-standard.md`](tech-stack-standard.md)、[`architecture-standard.md`](architecture-standard.md) ARCH-007 |
| Harness 总纲 | `CLAUDE.md`（仓库根目录） |
