# 项目上下文（starlink-harness 自动摘要）

> 本文件是可人工维护的一页入口；机器事实在 `profile.json`。
> 自动快照 `input_digest`：`sha256:d0b564be2e31b1191d62b98f226db51c9718bd2334bec8881a30bc29e3fcbe31`。
> 命令是否通过仍须看 `check/runs` 的真实证据，不要只看本页。

## 项目

- **名称**：starlink-harness 1.0.1
- **类型**：application
- **技术栈**：Python
- **运行时**：node=>=18, package_manager=npm
- **Git**：有

## 常用命令 / 质量门禁

- `unit-tests`: `python3.11 -m unittest discover -s tests -q`（config.json）
- `byte-compile`: `python3.11 -m compileall -q harnesskit`（config.json）
- `cli-help`: `python3.11 harness.py --help`（config.json）

## 缺口（先别假装它们已解决）

- [G-004] gates 仅从配置解析，尚未在本机实际运行验证；以 check 的 runs 证据为准。

## 阅读顺序

`.harness/CONTRACT.md` → 本文件 → `profile.json` → 当前任务文件。

## 人工补充区（自动分析不覆盖）

- 项目硬规则 / 团队约定：
- 目录所有权：
- 其它：
