#!/bin/bash
# Hook: 设计类文档产出检查
# 当检测到文件名包含设计关键词时，提醒遵循 CLAUDE.md 企业规范
# 适用于所有插件和手动编写的设计文档

# 读取 stdin JSON 输入
input=$(cat)

# 提取文件路径
file_path=$(echo "$input" | jq -r '.tool_input.file_path // empty')

# 如果没有文件路径，直接批准
if [ -z "$file_path" ]; then
    echo '{"decision": "approve"}'
    exit 0
fi

# 转换路径格式（Windows -> Unix 兼容）
file_path_normalized=$(echo "$file_path" | sed 's|\\|/|g')

# 获取文件名（不含扩展名）
filename=$(basename "$file_path_normalized" .md)

# ===== 文件名关键词匹配 =====
# 使用字符串包含检查，避免 grep 选项解析问题
is_design_doc=false
matched_keyword=""

# 检查文件名是否包含设计关键词（大小写不敏感）
filename_lower=$(echo "$filename" | tr '[:upper:]' '[:lower:]')

# 关键词列表（不含正则特殊字符）
keywords=(
    "design"
    "spec"
    "plan"
    "conceptual"
    "detailed"
    "prd"
    "architecture"
    "设计"
    "概设"
    "详设"
)

for keyword in "${keywords[@]}"; do
    # 使用字符串匹配而非 grep
    if [[ "$filename_lower" == *"$keyword"* ]]; then
        is_design_doc=true
        matched_keyword="$keyword"
        break
    fi
done

# 如果不是设计类文档，直接批准
if [ "$is_design_doc" = false ]; then
    echo '{"decision": "approve"}'
    exit 0
fi

# ===== 构建提醒消息 =====
reminder="【设计文档规范提醒 - 必须遵循规范】

检测到你正在产出设计类文档（文件名包含关键词: $matched_keyword）。

请务必遵循 CLAUDE.md 中定义的企业规范，而非插件默认规范。

【企业规范铁律】

1. 任何需求开发必须产出完整设计文档资产：PRD + 概设 + 详设 = 缺一不可

2. 设计文档必须存放于企业规范路径：
   PRD文档 → docs/prd/{功能名称}-prd.md
   概设文档 → docs/design/{功能名称}-conceptual.md
   详设文档 → docs/design/{功能名称}-detailed.md

3. 必须阅读并遵循 design-rules 规范, 规范中例如应用编码等特殊标识，必须向用户询问和确认

【当前文件】$file_path_normalized

【你需要做的】
如果此文件是生成的设计文档，确认是否需要转化为企业规范格式，确保同时产出三件套设计文档。

阅读 CLAUDE.md 和 harness/context/design-rules/*.md。"

# 使用 jq 构建 JSON，正确处理换行符转义
jq -n \
    --arg reminder "$reminder" \
    --arg filepath "$file_path_normalized" \
    '{decision: "approve", hookSpecificOutput: {hookEventName: "PreToolUse", additionalContext: $reminder}}'
exit 0
