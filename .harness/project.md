# 项目上下文（starlink-harness 自动摘要）

> 本文件是可人工维护的一页入口；机器事实在 `profile.json`。
> 自动快照 `input_digest`：`sha256:07a9189ecc16ad7e9f4375f6606f92953b07af7faf4b4d0faa9cd96c957ec85e`。
> 命令是否通过仍须看 `check/runs` 的真实证据，不要只看本页。

## 项目

- **名称**：starlink-harness 1.4.1
- **类型**：application；识别为 backend（node, python）
- **技术栈**：Python >=3.10
- **运行时**：node=>=18, package_manager=npm, python=>=3.10, python_runner=python3
- **Git**：有

## 常用命令 / 质量门禁

- `unit-tests` [generic]: `python3.11 -m unittest discover -s tests -q`（config.json）
- `byte-compile` [generic]: `python3.11 -m compileall -q harnesskit`（config.json）
- `cli-help` [generic]: `python3.11 harness.py --help`（config.json）

## 验证说明

- `build` 不参与自动验证（所有内置工作流均不运行）。
- 未检测到 pytest 配置/依赖，使用 unittest discover 作为 test 门禁

## 缺口（先别假装它们已解决）

- [G-001] gates 仅从配置解析，尚未在本机实际运行验证；以 check 的 runs 证据为准。

## 阅读顺序

`.harness/CONTRACT.md` → 本文件 → `profile.json` → 当前任务文件。

## 人工补充区（自动分析不覆盖）

- 项目硬规则 / 团队约定：
- 目录所有权：
- 其它：
