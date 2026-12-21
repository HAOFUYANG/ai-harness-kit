# 先读什么（所有角色共享）

1. `.harness/project.md` — 一页入口；
2. `.harness/profile.json` — 机器事实（先看 confidence / gaps）；
3. `.harness/analysis/index.json` → 只读当前角色相关 topic；
4. 当前任务 `brief.md` → `task.json` → `plan.md` → `context.md`；
5. 需要规范依据时，读取 `task context` 返回的 `standards.must_read`。

不要一次性读完整个仓库或全部 analysis；不要凭文件夹名猜规范。
