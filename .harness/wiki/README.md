# wiki/ (可选)

repo-wiki 等工具生成的仓库知识。它是派生层，不是 source of truth：

- `index.json`：页面索引；每页含 source_paths / tags / stale。
- `meta.json`：生成器、版本、source_commit、input_digest、生成时间。
- `pages/`：架构 / 模块 / 流程 / 概念页面。

启用扩展前此目录可以不存在。分析（analysis）来自项目事实，记忆（memory）来自工作沉淀，
wiki 来自代码叙事；三者不要混用。所有 wiki 结论都必须能引用到代码。
