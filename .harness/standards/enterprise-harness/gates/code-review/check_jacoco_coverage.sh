#!/bin/bash
#
# JaCoCo 分支覆盖率门禁检查
#
# 用法:
#   ./check_jacoco_coverage.sh [jacoco_xml_path] [min_branch_coverage]
#
# 参数:
#   jacoco_xml_path       - JaCoCo XML报告路径 (默认: target/site/jacoco/jacoco.xml)
#   min_branch_coverage   - 最低分支覆盖率百分比 (默认: 70)
#
# 前置条件:
#   mvn test 已执行并生成JaCoCo报告，pom.xml中需配置jacoco-maven-plugin
#
# 示例:
#   ./check_jacoco_coverage.sh
#   ./check_jacoco_coverage.sh target/site/jacoco/jacoco.xml 80
#

set -euo pipefail

# ── 默认参数 ──
JACOCO_XML="${1:-target/site/jacoco/jacoco.xml}"
MIN_BRANCH_COVERAGE="${2:-70}"

# ── 颜色输出 ──
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

pass() { echo -e "${GREEN}[PASS]${NC} $1"; }
fail() { echo -e "${RED}[FAIL]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }

# ── 检查报告文件 ──
if [ ! -f "$JACOCO_XML" ]; then
    fail "JaCoCo报告文件不存在: $JACOCO_XML"
    echo ""
    echo "请确认:"
    echo "  1. 已执行 mvn test 生成测试报告"
    echo "  2. pom.xml中已配置 jacoco-maven-plugin"
    echo "  3. 报告路径正确 (默认: target/site/jacoco/jacoco.xml)"
    exit 1
fi

# ── 解析JaCoCo XML ──
# JaCoCo XML中 <counter type="BRANCH" missed="x" covered="y" />
# XML可能为单行压缩格式，使用 grep -o 逐个提取counter片段
# 取最后一个即为report级别的全量汇总

branch_line=$(grep -o 'type="BRANCH" missed="[0-9]*" covered="[0-9]*"' "$JACOCO_XML" | tail -1 || true)

if [ -z "$branch_line" ]; then
    warn "未检测到分支覆盖数据 (BRANCH counter)"
    echo "  可能原因: 项目中无可测试的分支逻辑，或JaCoCo未正确采集覆盖率"
    echo "  跳过分支覆盖率检查"
    exit 0
fi

branch_missed=$(echo "$branch_line" | sed -n 's/.*missed="\([0-9]*\)".*/\1/p')
branch_covered=$(echo "$branch_line" | sed -n 's/.*covered="\([0-9]*\)".*/\1/p')

[ -z "$branch_missed" ] && branch_missed=0
[ -z "$branch_covered" ] && branch_covered=0

# ── 计算覆盖率 ──
branch_total=$((branch_missed + branch_covered))

if [ "$branch_total" -eq 0 ]; then
    warn "未检测到分支覆盖数据 (BRANCH counter total=0)"
    echo "  可能原因: 项目中无可测试的分支逻辑，或JaCoCo未正确采集覆盖率"
    echo "  跳过分支覆盖率检查"
    exit 0
fi

# 使用整数运算: percentage = covered * 100 / total
branch_pct=$((branch_covered * 100 / branch_total))

# ── 输出结果 ──
echo "========================================="
echo "  JaCoCo 分支覆盖率门禁检查"
echo "========================================="
echo ""
echo "  报告文件:     $JACOCO_XML"
echo "  分支覆盖数:   $branch_covered"
echo "  分支未覆盖数: $branch_missed"
echo "  分支总数:     $branch_total"
echo "  分支覆盖率:   ${branch_pct}%"
echo "  门槛值:       ${MIN_BRANCH_COVERAGE}%"
echo ""

if [ "$branch_pct" -ge "$MIN_BRANCH_COVERAGE" ]; then
    pass "分支覆盖率 ${branch_pct}% >= ${MIN_BRANCH_COVERAGE}%"
    echo ""
    exit 0
else
    fail "分支覆盖率 ${branch_pct}% < ${MIN_BRANCH_COVERAGE}%，未达到门禁标准"
    echo ""
    echo "改进建议:"
    echo "  1. 检查未覆盖的分支，补充对应的单元测试用例"
    echo "  2. 重点关注 Service 层业务逻辑的异常分支和边界条件"
    echo "  3. 确保每个 if/else 分支和 switch case 都有测试覆盖"
    exit 1
fi