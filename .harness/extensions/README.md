# extensions/

可选扩展的注册与状态。默认不启用任何外部扩展；扩展不能自动执行、联网或读取密钥。

`index.json` 示例：

```json
{"schema_version": 1, "extensions": {}}
```

后续 repo-wiki 等扩展：`extensions/<id>/manifest.json`、`config.json`、`state.json`；
其知识产物放 `.harness/wiki/`，不是 `.harness/analysis/`。
