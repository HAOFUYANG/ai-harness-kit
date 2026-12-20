# 根目录日志整合与清理记录

日期：2026-12-19
范围：`/Users/haofuyang/Desktop/Harness`

## 迁移

根目录下的开发设计/分析/审计/demo 引导文档已迁入 `Harness-Script/docs/development/archive/`，
原文保留；整合后的可读索引/历史/决策/待办由上一级目录的 `README.md`、`HISTORY.md`、
`DECISIONS.md`、`TODO.md` 提供。

迁入并保留的文件：

- `ANALYSIS.md`
- `PLAN-01-项目感知Harness初始化.md`
- `PLAN-01-参考优秀实践分析.md`
- `PLAN-02-Harness能力扩展与目标结构.md`
- `PLAN-02R-Harness完整壳子规划-加法版.md`
- `HARNESS-INSTALL-STRUCTURES.md`
- `HARNESS-V04-PREVIEW.md`
- `HARNESS-MEMORY-OPTIMIZATION.md`
- `HARNESS-TASK-HANDOFF.md`
- `HARNESS-LOGGING-DESIGN.md`
- `HARNESS-AUDIT-v07.md`
- `DEMO-USER-RUNBOOK.md`
- `DEMO-FEATURE-WORKFLOW.md`
- `demo-user-task.md`
- `demo-user-init.sh`
- `note.txt`

## 已清理

以下不再位于工作区根目录：

| 项目 | 原因 |
|---|---|
| `BMAD/`（42 MB，1174 files） | 外部参考 checkout（包含 node_modules），研究结论已在 `PLAN-01-参考优秀实践分析.md`；不是本 harness 的源码或运行依赖 |
| `BMAD-workbench-preview.png` | BMAD 参考截图，非交付内容 |
| `demo-harness-v04-backup.tar.gz` | v0.4 旧安装备份；当前 demo 为 v0.10.0，且自身已有 `.harness/backups` |
| `.DS_Store` | macOS Finder 元数据 |
| 根目录其他散装 .md / .sh / note | 已迁入 archive（见上） |

旧 BMAD 截图/备份的 SHA-256（供追溯）：

```text
BMAD-workbench-preview.png  5139a3b21a7200ddfdc88c278fa09d995ab9530da249f91f09d0a946e0c3c1b0
demo-harness-v04-backup.tar.gz  3c8c874cb3e1c3226682e9c1412b6a0653117d0da3325321e4ac23f1cc7073c4
.DS_Store  8fa3e299b4c01deaf523e05c53e5274545195788460a625010bd35cfc3b5809c
```

## 清理后根目录

```text
/Users/haofuyang/Desktop/Harness/
├── Harness-Script/             # harness 源码工程
├── vue3-element-admin-master/      # demo 项目
└── harness-report.html             # 对外介绍用 HTML 报告
```

迁移前已通过路径确认并保留原始文件内容；demo 项目自身的 `.harness` 没有因为本次整理被删除。
