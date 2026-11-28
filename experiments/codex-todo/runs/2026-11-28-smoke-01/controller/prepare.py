#!/usr/bin/env python3
"""Create isolated Codex rehearsal workspaces; Python standard library only."""
import argparse
from pathlib import Path
import shutil
import subprocess

PIN = "0d3ff360ccbf5885d91516aa04d854603c89b3db"
SKILL = "skills/verilayer-method"
BRIEF = "examples/todo-project/PROJECT_BRIEF.md"

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])

def extract(root, revision, prefix, dest):
    names = git(root, "ls-tree", "-r", "--name-only", "-z", revision, "--", prefix)
    for raw in names.split(b"\0"):
        if not raw:
            continue
        name = raw.decode()
        target = dest / Path(name).relative_to(prefix)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(root, "show", revision + ":" + name))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    root, output = args.source.resolve(), args.output.resolve()
    if output.exists() or output == root or root in output.parents:
        p.error("output must be a new directory outside source checkout")
    git(root, "cat-file", "-e", PIN + "^{commit}")
    output.mkdir(parents=True)
    for arm in ("arm-a", "arm-b"):
        dest = output / arm
        dest.mkdir()
        (dest / "PROJECT_BRIEF.md").write_bytes(git(root, "show", PIN + ":" + BRIEF))
        (dest / "app").mkdir()
        (dest / "app" / ".gitkeep").touch()
        if arm == "arm-b":
            extract(root, PIN, SKILL, dest / ".agents/skills/verilayer-method")
        git(dest, "init")
        git(dest, "add", ".")
        git(dest, "-c", "user.name=Pilot Controller", "-c", "user.email=pilot@example.invalid", "commit", "-m", "Frozen pilot starting state")
    shutil.copytree(root / "experiments/codex-todo", output / "controller")
    print("Prepared", output)
    print("Keep controller outside both agent workspaces. No remote configured.")

if __name__ == "__main__":
    main()
