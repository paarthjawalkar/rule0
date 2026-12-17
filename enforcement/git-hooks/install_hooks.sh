#!/usr/bin/env sh
# Configure the current Git repository to use agent-devkit's portable pre-commit / pre-push hooks.
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
REPO_ROOT="$(git rev-parse --show-toplevel)"

chmod +x "$SCRIPT_DIR/pre-commit" "$SCRIPT_DIR/pre-push"
git -C "$REPO_ROOT" config core.hooksPath "$SCRIPT_DIR"
echo "Configured core.hooksPath -> $SCRIPT_DIR for $REPO_ROOT"
