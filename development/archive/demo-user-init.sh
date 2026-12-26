#!/usr/bin/env bash
# 模拟用户：在干净的 vue3-element-admin-master 上初始化 starlink-harness v0.4。
# 只做 init；不安装依赖、不启动 opencode、不改业务源码。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO="$ROOT/vue3-element-admin-master"
KIT="$ROOT/starlink-harness/harness.py"

if [ ! -f "$KIT" ]; then
  echo "找不到 harness 源码: $KIT" >&2
  exit 1
fi
if [ ! -d "$DEMO" ]; then
  echo "找不到 demo: $DEMO" >&2
  exit 1
fi
if [ -e "$DEMO/.harness" ] || [ -e "$DEMO/.opencode" ] || [ -e "$DEMO/AGENTS.md" ]; then
  echo "demo 不是干净状态（存在 .harness/.opencode/AGENTS.md）。"
  echo "如要重新开始，请先: cd \"$DEMO\" && rm -rf .harness .opencode AGENTS.md"
  exit 1
fi

cd "$DEMO"
python3 "$KIT" --project . init --tools opencode
echo
python3 .harness/run.py status
echo
python3 .harness/run.py doctor
echo
echo "初始化完成。"
echo "下一步：cd \"$DEMO\" && pnpm install"
echo "然后用 opencode 打开会话，粘贴 demo-user-task.md 里的 /harness-bugfix 需求。"
