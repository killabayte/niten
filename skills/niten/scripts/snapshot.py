"""Private Git trees for reviewing an exact step without touching the user's index."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def git(root, *args, env=None, data=None):
    cmd = ["git", "-C", str(root), *map(str, args)]
    result = subprocess.run(cmd, input=data, capture_output=True, env=env)
    if result.returncode:
        raise ValueError(f"{root}: git {args[0]} failed: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def repo_root(path):
    return os.fsdecode(git(path, "rev-parse", "--show-toplevel")).rstrip("\n")


def object_env(root, store):
    objects = Path(os.fsdecode(git(root, "rev-parse", "--git-path", "objects")).rstrip("\n"))
    store.mkdir(exist_ok=True, parents=True)
    return {**os.environ, "GIT_OBJECT_DIRECTORY": str(store),
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": json.dumps(str((root / objects).resolve()), ensure_ascii=False)}


# Shogun runs, at any depth, are part of no tree and no patch.
RUNS = ("--", ".", ":(exclude,glob)**/.shogun/plans/**")


def seed(root, env):
    """Overlay the worktree on a copy of the user's index, so that Git hashes only the files that look changed."""
    source = root / os.fsdecode(git(root, "rev-parse", "--git-path", "index")).rstrip("\n")
    if not source.is_file():  # nothing was ever staged
        return
    # With its time: Git checks again what changed close to it. As in `git add -A`, a file that Git counts as
    # unchanged keeps its staged content, also when a new attribute would convert it.
    shutil.copy2(source, env["GIT_INDEX_FILE"])
    rows = git(root, "ls-files", "-v", "-z", env=env).split(b"\0")
    hidden = b"".join(row[2:] + b"\0" for row in rows if row[:1].islower() or row[:1] == b"S")
    # A file marked assume-unchanged or skip-worktree would keep its staged content. Git clears one flag per call.
    for flag in ("--no-assume-unchanged", "--no-skip-worktree") if hidden else ():
        git(root, "update-index", flag, "-z", "--stdin", env=env, data=hidden)


def snapshot(repos, directory):
    result = {}
    for number, repo in enumerate(repos):
        root = Path(repo)
        env = object_env(root, directory / f"objects-{number}")
        # Reconstruct the staged tree in a temporary index, then overlay the worktree.
        # New files and prior user edits are part of both comparisons as applicable.
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            env["GIT_INDEX_FILE"] = str(Path(tmp) / "index")
            entries = git(root, "ls-files", "--stage", "-z", *RUNS)
            git(root, "update-index", "-z", "--index-info", env=env, data=entries)
            index = git(root, "write-tree", env=env).decode().strip()
            seed(root, env)
            # Excluding an ignored path makes `git add` fail, so add everything and drop the runs after.
            git(root, "add", "-A", "--", ".", env=env)
            kept = git(root, "ls-files", "--stage", "-z", *RUNS, env=env)
            os.unlink(env["GIT_INDEX_FILE"])
            git(root, "update-index", "-z", "--index-info", env=env, data=kept)
            work = git(root, "write-tree", env=env).decode().strip()
        head = git(root, "rev-parse", "--revs-only", "HEAD").decode().strip() or "(unborn)"
        result[repo] = {"head": head, "index": index, "work": work}
    return result


def write_patch(before, after, directory, path):
    with path.open("wb") as stream:
        for i, (repo, old) in enumerate(before.items()):
            root = Path(repo)
            env = object_env(root, directory / f"objects-{i}")
            new = after[repo]
            stream.write(f"\nRepository {repo}\nHEAD {old['head']} .. {new['head']}\n".encode())
            # Trees saved by an older Niten can hold Shogun runs.
            diffs = {key: git(root, "diff", "--no-ext-diff", "--no-textconv", "--binary", old[key], new[key], *RUNS,
                              env=env) for key in ("work", "index")}
            if diffs["work"] == diffs["index"]:
                sections = [("Working and staged files (identical)", diffs["work"])]
            else:
                sections = [("Working files", diffs["work"]), ("Staged files", diffs["index"])]
            for title, diff in sections:
                stream.write(f"\n{title}\n".encode())
                stream.write(diff or b"(unchanged)\n")
