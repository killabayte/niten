#!/bin/sh
# Install the Claude Code skill and migrate hooks from the previous release.
set -eu
exec python3 - "$(dirname "$0")" "${1:-install}" <<'PY'
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

root, action = sys.argv[1:]
if action not in {"install", "uninstall"}:
    sys.exit("usage: ./install.sh [install|uninstall]")
source = Path(root).resolve() / "skills/niten"
config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")).expanduser()
link = config / "skills/niten"
if link.is_symlink() and link.resolve() != source or link.exists() and not link.is_symlink():
    sys.exit(f"Another skill already exists at {link}. Choose which installation to keep.")

# Match only commands emitted by the old installer. Preserve other hooks and settings.
settings = config / "settings.json"
events = {"Stop": "stop", "PreToolUse": "pretooluse", "PostToolUse": "posttooluse",
          "PostToolUseFailure": "posttooluse", "UserPromptSubmit": "userprompt"}
if settings.exists():
    data = json.loads(settings.read_text())
    changed = False
    hooks = data.get("hooks", {})
    for event, command in events.items():
        pattern = re.compile(r'\[ -f "([^"]*/skills/niten/scripts/niten\.py)" \] && python3 "\1" hook-' +
                             command + r' \|\| true')
        groups = []
        for g in hooks.get(event, []):
            keep = [h for h in g.get("hooks", []) if not pattern.fullmatch(h.get("command", ""))]
            if len(keep) == len(g.get("hooks", [])):
                groups.append(g)
            else:
                changed = True
                if keep:
                    groups.append({**g, "hooks": keep})
        if groups:
            hooks[event] = groups
        elif event in hooks and hooks[event]:
            del hooks[event]
    if changed:
        if not hooks:
            data.pop("hooks")
        with tempfile.NamedTemporaryFile(dir=config, prefix="settings.json.bak-niten-", delete=False) as backup:
            shutil.copy2(settings, backup.name)
        with tempfile.NamedTemporaryFile(dir=config, mode="w", delete=False) as tmp:
            json.dump(data, tmp, indent=2)
            tmp.write("\n")
        os.replace(tmp.name, settings)
        print(f"Removed the previous Niten hooks. Original settings: {backup.name}")
if action == "install":
    link.parent.mkdir(parents=True, exist_ok=True)
    if not link.is_symlink():
        link.symlink_to(source, target_is_directory=True)
    print(f"Niten available at {link}")
elif link.is_symlink():
    link.unlink()
    print(f"Removed {link}")
PY
