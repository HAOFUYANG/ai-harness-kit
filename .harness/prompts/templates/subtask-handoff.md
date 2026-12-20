# {title}

父任务：{task_id}
角色：{role}
负责范围：{scope}
依赖：{dependencies}

输入：`.harness/tasks/{task_id}/brief.md`、`context.md` 和依赖子任务的 `result.md`。

## 要求

- 只修改分配范围；不要改其他文件和 `.harness` 状态文件。
- 完成后写入同目录 `result.md`：成果、验证证据、风险、未决问题。
- 需要独立审查时，由 reviewer 另写 `review.md`。
