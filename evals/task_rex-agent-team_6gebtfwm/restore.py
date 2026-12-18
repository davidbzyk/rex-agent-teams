"""Hydrate the captured plugin from Git without using the working copy."""

from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
TASK = HERE / "task"
PLUGIN = "482b1ab19564d66f44d65498ffe053d7573e1a94:plugins/rex-agent-team"


def contents(tree):
    files = {}
    for path in tree.rglob("*"):
        if path.is_symlink():
            raise SystemExit(f"Unexpected symlink at {path}")
        if path.is_file():
            files[path.relative_to(tree)] = (path.stat().st_mode & 0o100, path.read_bytes())
    return files


def restore():
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        root = Path(temp)
        archive = root / "source.tar"
        subprocess.run(
            ["git", "archive", "--output", str(archive), PLUGIN],
            cwd=HERE.parents[1],
            check=True,
        )
        plugin = root / "plugin"
        with tarfile.open(archive) as source:
            source.extractall(plugin, filter="data")
        skills = root / "skills"
        skills.mkdir()
        for folder in (plugin / "skills").iterdir():
            if folder.is_dir():
                for entry in [folder, *folder.iterdir()]:
                    if (entry / "SKILL.md").is_file():
                        shutil.copytree(entry, skills / entry.name)
        team = root / "rex-agent-team"
        shutil.copytree(plugin, team)
        (team / "docker-sandbox-environments/.env.example").unlink()
        for src, parent in (
            (plugin, "environment"),
            (skills, "environment"),
            (team, "team/plugins"),
        ):
            dest = TASK / parent / src.name
            if dest.resolve() != dest:
                raise SystemExit(f"Unexpected symlink at {dest}")
            if dest.exists():
                if contents(dest) != contents(src):
                    raise SystemExit(
                        f"Local snapshot changed at {dest}. Use a clean checkout."
                    )
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dest)


if __name__ == "__main__":
    restore()
