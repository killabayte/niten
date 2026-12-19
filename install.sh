#!/bin/sh
# Link the Claude Code skill, or remove the link.
set -eu
exec python3 - "$(dirname "$0")" "${1:-install}" <<'PY'
import os
from pathlib import Path
import sys

root, action = sys.argv[1:]
if action not in {"install", "uninstall"}:
    sys.exit("usage: ./install.sh [install|uninstall]")
source = Path(root).resolve() / "skills/niten"
config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")).expanduser()
link = config / "skills/niten"
if link.is_symlink() and link.resolve() != source or link.exists() and not link.is_symlink():
    sys.exit(f"Another skill already exists at {link}. Choose which installation to keep.")

if action == "install":
    link.parent.mkdir(parents=True, exist_ok=True)
    if not link.is_symlink():
        link.symlink_to(source, target_is_directory=True)
    print(f"Niten available at {link}")
elif link.is_symlink():
    link.unlink()
    print(f"Removed {link}")
PY
