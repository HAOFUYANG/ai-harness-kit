#!/usr/bin/env bash
# ============================================================
# Claude Code Hooks Auto-Configuration Script (macOS / Linux)
# ============================================================

set -euo pipefail

echo "========================================"
echo "Claude Code Hooks Setup Tool"
echo "========================================"
echo ""

# ===== Locate paths =====
# Expected layout when harness is copied into a project:
#   {project}/
#   |-- .claude/settings.json
#   |-- harness/hooks/setup-hooks.sh
#   |-- harness/hooks/design-doc-check.sh
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HARNESS_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
PROJECT_DIR="$(cd "${HARNESS_DIR}/.." && pwd)"

PRE_HOOK_SCRIPT="${HARNESS_DIR}/hooks/design-doc-check.sh"

echo "[INFO] harness: ${HARNESS_DIR}"
echo "[INFO] project root: ${PROJECT_DIR}"
echo "[INFO] PreToolUse hook: ${PRE_HOOK_SCRIPT}"

# ===== Check hook scripts =====
if [[ ! -f "${PRE_HOOK_SCRIPT}" ]]; then
  echo "[ERROR] PreToolUse hook script not found: ${PRE_HOOK_SCRIPT}"
  exit 1
fi

chmod +x "${PRE_HOOK_SCRIPT}" 2>/dev/null || true

# ===== Create .claude directory (in project root, parallel to harness) =====
CLAUDE_DIR="${PROJECT_DIR}/.claude"
if [[ ! -d "${CLAUDE_DIR}" ]]; then
  echo "[ACTION] Creating .claude directory..."
  mkdir -p "${CLAUDE_DIR}"
fi

# ===== Configure settings.json =====
echo "[ACTION] Configuring settings.json..."
SETTINGS_PATH="${CLAUDE_DIR}/settings.json"

NEED_UPDATE="$(
  PRE_HOOK_SCRIPT="${PRE_HOOK_SCRIPT}" \
  SETTINGS_PATH="${SETTINGS_PATH}" \
  python3 - <<'PY'
import json
import os
import sys
from pathlib import Path

settings_path = Path(os.environ["SETTINGS_PATH"])
pre_cmd = os.environ["PRE_HOOK_SCRIPT"]

pre_entry = {
    "matcher": "Write|Edit",
    "hooks": [{"type": "command", "command": pre_cmd}],
}


def merge_hook_entry(hook_array, new_entry, command_path):
    result = list(hook_array or [])
    need_update = False
    found = False
    for i, item in enumerate(result):
        if item.get("matcher") != new_entry["matcher"]:
            continue
        hooks = list(item.get("hooks") or [])
        if not any(h.get("command") == command_path for h in hooks):
            hooks.append(new_entry["hooks"][0])
            item = dict(item)
            item["hooks"] = hooks
            result[i] = item
            need_update = True
        found = True
        break
    if not found:
        result.append(new_entry)
        need_update = True
    return result, need_update


existing = None
if settings_path.exists():
    raw = settings_path.read_text(encoding="utf-8")
    try:
        existing = json.loads(raw) if raw.strip() else None
        print("[INFO] Found existing config, merging...", file=sys.stderr)
    except json.JSONDecodeError:
        print("[WARN] Invalid JSON, will recreate", file=sys.stderr)
        existing = None

need_update = False
if existing is None:
    final = {
        "hooks": {
            "PreToolUse": [pre_entry],
        }
    }
    need_update = True
    print("[INFO] Creating new config", file=sys.stderr)
else:
    hooks = existing.setdefault("hooks", {})
    pre_hooks, need_update = merge_hook_entry(hooks.get("PreToolUse"), pre_entry, pre_cmd)
    hooks["PreToolUse"] = pre_hooks
    # Drop legacy mermaid PostToolUse if present and empty otherwise leave other hooks
    if "PostToolUse" in hooks:
        post = hooks.get("PostToolUse") or []
        cleaned = []
        for item in post:
            cmds = [
                h for h in (item.get("hooks") or [])
                if "mermaid-render-hook" not in str(h.get("command", ""))
            ]
            if cmds:
                cleaned.append({**item, "hooks": cmds})
            else:
                need_update = True
        if cleaned:
            hooks["PostToolUse"] = cleaned
        else:
            hooks.pop("PostToolUse", None)
            need_update = True
    final = existing

if need_update:
    settings_path.write_text(
        json.dumps(final, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("1")
else:
    print("0")
PY
)"

if [[ "${NEED_UPDATE}" == "1" ]]; then
  echo "[DONE] settings.json updated"
else
  echo "[INFO] Config exists, no changes"
fi

echo ""
echo "========================================"
echo "Setup Complete"
echo "========================================"
echo ""
echo "Project: ${PROJECT_DIR}"
echo "Config:  ${CLAUDE_DIR}/settings.json"
echo "Hooks:"
echo "  PreToolUse:  ${PRE_HOOK_SCRIPT}"
echo ""
echo "Structure:"
echo "  ${PROJECT_DIR}"
echo "  |-- .claude/settings.json"
echo "  |-- harness/hooks/design-doc-check.sh    (PreToolUse)"
echo ""

exit 0
