"""Hand build files from one CI job to a later one through packages.instanto.io."""

import argparse
from datetime import datetime, timedelta, timezone
import glob
import os
from pathlib import Path
import re
import tarfile
import tempfile

from nightly_artifacts import OWNER, SUFFIX, VERSION, RunPackages


# Expiry deletes by this prefix, so no other kind of package may use it.
PREFIX = "ci-files-"
KEEP = timedelta(days=7)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class CiFiles(RunPackages):
    def __init__(self):
        super().__init__(PREFIX + os.environ["GITHUB_REPOSITORY"].replace("/", "-"))

    def put(self, name, patterns):
        files = collect(patterns)
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / (name + SUFFIX)
            with tarfile.open(archive, "w:gz") as bundle:
                for relative, file in sorted(files.items()):
                    bundle.add(file, arcname=relative, recursive=False)
            size = archive.stat().st_size
            self.store(name, archive)
        print(f"Published {len(files)} files as {name} ({size / 1048576:.1f} MB)")

    def get(self, name, destination):
        # Rerunning only the later job must still find the earlier attempt's files.
        for attempt in range(self.attempt, 0, -1):
            version = f"{self.run}-{attempt}"
            for row in self.files(version):
                if row["name"] == name + SUFFIX:
                    with tempfile.TemporaryDirectory() as directory:
                        self.restore(name, version, row, destination, Path(directory) / "files")
                    print(f"Fetched {name} from run {self.run}, attempt {attempt}")
                    return
        raise ValueError(f"No earlier job in this run published files named {name}")

    def expire(self):
        # Collect candidates before deleting, so pagination stays stable.
        now = datetime.now(timezone.utc)
        expired = []
        page = 1
        while True:
            rows = self.transfer(
                "GET", f"/api/v1/packages/{OWNER}?type=generic&q={PREFIX}&limit=50&page={page}")
            if not rows:
                break
            for row in rows:
                created = datetime.fromisoformat(row["created_at"].replace("Z", "+00:00"))
                if (row["type"] == "generic" and row["name"].startswith(PREFIX)
                        and VERSION.fullmatch(row["version"]) and now - created >= KEEP):
                    expired.append((row["name"], row["version"]))
            page += 1
        for self.package, version in expired:
            for row in self.files(version):
                self.transfer("DELETE", self.file_path(version, row["name"]))
        print(f"Expired {len(expired)} sets of files")


def collect(patterns):
    """Map archive paths to files, laid out as actions/upload-artifact lays them out."""
    matches = []
    roots = []
    for pattern in patterns:
        found = sorted(Path(match) for match in glob.glob(pattern, recursive=True))
        if not found:
            raise ValueError(f"Nothing matches {pattern}")
        matches += found
        if glob.has_magic(pattern):
            # The directory in front of the first wildcard.
            fixed = Path(pattern)
            while glob.has_magic(str(fixed)):
                fixed = fixed.parent
            roots.append(fixed)
        else:
            roots.append(found[0] if found[0].is_dir() else found[0].parent)
    root = Path(os.path.commonpath([os.path.abspath(path) for path in roots]))
    files = {}
    for match in matches:
        for file in sorted(match.rglob("*")) if match.is_dir() else [match]:
            relative = Path(os.path.abspath(file)).relative_to(root)
            if any(part.startswith(".") for part in relative.parts):
                continue
            if file.is_symlink():
                raise ValueError(f"Refusing symbolic link {file}")
            if file.is_file():
                files[relative.as_posix()] = file
    if not files:
        raise ValueError("The given paths contain no files")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["put", "get", "expire"])
    parser.add_argument("--name", default="")
    parser.add_argument("--path", default="", help="put: a path or glob per line; get: a directory")
    args = parser.parse_args()
    files = CiFiles()
    if args.operation == "expire":
        files.expire()
        return
    if not NAME.fullmatch(args.name):
        parser.error("Invalid file set name")
    paths = [line.strip() for line in args.path.splitlines() if line.strip()]
    if not paths:
        parser.error("Missing path")
    if args.operation == "put":
        files.put(args.name, paths)
    else:
        files.get(args.name, Path(paths[0]))


if __name__ == "__main__":
    main()
