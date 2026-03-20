#!/usr/bin/env bash
# kaggle-ml-preflight installer
# Auto-detects CLI tool and installs Kaggle-specific skills, scripts, and config.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo ""
echo "============================================"
echo "  kaggle-ml-preflight installer"
echo "  \"Stop burning your 30hr Kaggle GPU quota"
echo "   on preventable failures.\""
echo "============================================"
echo ""

# Detect CLI tool
detect_cli() {
    if [ -d ".claude" ] || command -v claude &>/dev/null; then
        echo "claude-code"
    elif [ -f "AGENTS.md" ] || [ -f ".codex" ]; then
        echo "codex"
    elif [ -d ".cursor" ]; then
        echo "cursor"
    elif [ -f ".aider.conf.yml" ]; then
        echo "aider"
    else
        echo "generic"
    fi
}

CLI_TOOL=$(detect_cli)
echo -e "${GREEN}Detected CLI tool: ${CLI_TOOL}${NC}"

# Create target directories
TARGET_DIR="$(pwd)"
echo "Installing to: ${TARGET_DIR}"
echo ""

# Install core files (always)
echo "Installing Kaggle-specific core files..."
mkdir -p "${TARGET_DIR}/scripts"
mkdir -p "${TARGET_DIR}/references"
mkdir -p "${TARGET_DIR}/case_studies"
mkdir -p "${TARGET_DIR}/platforms"
mkdir -p "${TARGET_DIR}/templates"

cp "${SCRIPT_DIR}/scripts/"*.py "${TARGET_DIR}/scripts/" 2>/dev/null && echo "  Scripts copied (Kaggle-native, no --platform needed)" || true
cp "${SCRIPT_DIR}/references/"*.md "${TARGET_DIR}/references/" 2>/dev/null && echo "  References copied (Kaggle-focused)" || true
cp "${SCRIPT_DIR}/case_studies/"*.md "${TARGET_DIR}/case_studies/" 2>/dev/null && echo "  Case studies copied (CS-03, CS-06, CS-09 Kaggle-featured)" || true
cp "${SCRIPT_DIR}/platforms/"*.json "${TARGET_DIR}/platforms/" 2>/dev/null && echo "  Kaggle platform snapshot copied" || true
cp "${SCRIPT_DIR}/templates/"* "${TARGET_DIR}/templates/" 2>/dev/null && echo "  Config templates copied (Kaggle pre-configured)" || true

# Make scripts executable
chmod +x "${TARGET_DIR}/scripts/"*.py 2>/dev/null || true

# Install CLI-specific adapter
case "${CLI_TOOL}" in
    claude-code)
        echo ""
        echo "Installing Claude Code adapter (Kaggle-native)..."
        mkdir -p "${TARGET_DIR}/.claude/skills/build"
        mkdir -p "${TARGET_DIR}/.claude/skills/check"
        mkdir -p "${TARGET_DIR}/.claude/skills/launch"
        mkdir -p "${TARGET_DIR}/.claude/skills/monitor"
        mkdir -p "${TARGET_DIR}/.claude/skills/blackbox"
        mkdir -p "${TARGET_DIR}/.claude/skills/handbook"
        mkdir -p "${TARGET_DIR}/.claude/commands"
        mkdir -p "${TARGET_DIR}/.claude-plugin"

        for skill in build check launch monitor blackbox handbook; do
            cp "${SCRIPT_DIR}/.claude/skills/${skill}/SKILL.md" \
               "${TARGET_DIR}/.claude/skills/${skill}/SKILL.md" 2>/dev/null || true
        done
        echo "  Skills installed (Kaggle-specific)"

        cp "${SCRIPT_DIR}/.claude/commands/"*.md "${TARGET_DIR}/.claude/commands/" 2>/dev/null || true
        echo "  Commands installed"

        cp "${SCRIPT_DIR}/.claude-plugin/plugin.json" "${TARGET_DIR}/.claude-plugin/" 2>/dev/null || true
        cp "${SCRIPT_DIR}/.claude-plugin/hooks.json" "${TARGET_DIR}/.claude-plugin/" 2>/dev/null || true
        echo "  Plugin config installed (auto-triggers on kaggle kernels push)"

        mkdir -p "${TARGET_DIR}/prompts"
        cp "${SCRIPT_DIR}/prompts/"*.md "${TARGET_DIR}/prompts/" 2>/dev/null || true
        echo "  Prompts installed"
        ;;

    codex)
        echo ""
        echo "Installing Codex adapter..."
        cp "${SCRIPT_DIR}/adapters/codex/AGENTS.md" "${TARGET_DIR}/AGENTS.md"
        echo "  AGENTS.md installed (Kaggle-native)"
        ;;

    cursor)
        echo ""
        echo "Installing Cursor adapter..."
        mkdir -p "${TARGET_DIR}/.cursor/rules"
        cp "${SCRIPT_DIR}/adapters/cursor/.cursor/rules/kaggle-ml-preflight.md" \
           "${TARGET_DIR}/.cursor/rules/kaggle-ml-preflight.md"
        echo "  Cursor rules installed (Kaggle-native)"
        ;;

    aider)
        echo ""
        echo "Installing Aider adapter..."
        if [ ! -f "${TARGET_DIR}/.aider.conf.yml" ]; then
            cp "${SCRIPT_DIR}/adapters/aider/.aider.conf.yml" "${TARGET_DIR}/.aider.conf.yml"
            echo "  .aider.conf.yml installed"
        else
            echo -e "  ${YELLOW}.aider.conf.yml already exists — skipping (merge manually)${NC}"
        fi
        ;;

    generic)
        echo ""
        echo "Installing generic adapter..."
        mkdir -p "${TARGET_DIR}/prompts"
        cp "${SCRIPT_DIR}/prompts/"*.md "${TARGET_DIR}/prompts/" 2>/dev/null || true
        echo "  Prompts installed"
        echo -e "  ${YELLOW}See adapters/generic/README.md for integration instructions${NC}"
        ;;
esac

echo ""
echo -e "${GREEN}Installation complete!${NC}"
echo ""
echo "Quick start (no --platform flag needed — always Kaggle):"
echo "  python scripts/preflight_check.py your_notebook.ipynb"
echo "  python scripts/env_parity.py your_notebook.ipynb"
echo ""
echo "Commands available (Claude Code):"
echo "  /build    — Construct Kaggle notebook with governance rules"
echo "  /check    — Preflight validation before kaggle kernels push"
echo "  /launch   — Push to Kaggle with phantom dataset prevention"
echo "  /monitor  — Monitor running kernel (30hr quota tracking)"
echo "  /blackbox — Triage failed kernel (Kaggle-specific patterns)"
echo "  /handbook — Kaggle reference lookup"
echo ""
