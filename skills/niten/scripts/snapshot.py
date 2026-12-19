"""Private Git trees for reviewing an exact step without touching the user's index."""
import json
import os
from pathlib import Path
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


def without(entries, prefix):
    """Drop `ls-files --stage -z` rows under the folder of Shogun runs."""
    return b"".join(row + b"\0" for row in entries.split(b"\0")
                    if row and not row.split(b"\t", 1)[1].startswith(prefix))


def snapshot(run, repos, directory):
    result = {}
    for number, repo in enumerate(repos):
        root = Path(repo)
        env = object_env(root, directory / f"objects-{number}")
        excluded = os.fsencode(run.parent.relative_to(root)) + b"/" if run.is_relative_to(root) else b".shogun/plans/"
        # Reconstruct the staged tree in a temporary index, then overlay the worktree.
        # New files and prior user edits are part of both comparisons as applicable.
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            env["GIT_INDEX_FILE"] = str(Path(tmp) / "index")
            entries = without(git(root, "ls-files", "--stage", "-z"), excluded)
            git(root, "update-index", "-z", "--index-info", env=env, data=entries)
            index = git(root, "write-tree", env=env).decode().strip()
            # Excluding an ignored path makes `git add` fail, so add everything and drop the runs after.
            git(root, "add", "-A", "--", ".", env=env)
            kept = without(git(root, "ls-files", "--stage", "-z", env=env), excluded)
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
            # Trees saved by an older Niten can hold Shogun runs: no patch shows them.
            diffs = {key: git(root, "diff", "--no-ext-diff", "--no-textconv", "--binary", old[key], new[key], "--", ".",
                              ":(exclude,glob)**/.shogun/plans/**", env=env) for key in ("work", "index")}
            if diffs["work"] == diffs["index"]:
                sections = [("Working and staged files (identical)", diffs["work"])]
            else:
                sections = [("Working files", diffs["work"]), ("Staged files", diffs["index"])]
            for title, diff in sections:
                stream.write(f"\n{title}\n".encode())
                stream.write(diff or b"(unchanged)\n")
