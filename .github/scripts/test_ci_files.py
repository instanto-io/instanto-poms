from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_files import CiFiles, collect


class FakeRegistry:
    """Answers the registry requests that CiFiles makes."""

    def __init__(self):
        self.blobs = {}
        self.created = {}

    def transfer(self, method, path, *, upload=None, download=None, missing_ok=False):
        if method == "PUT":
            self.blobs.setdefault(path, upload.read())
        elif method == "DELETE":
            del self.blobs[path]
        elif download:
            download.write(self.blobs[path])
        elif "?" in path:
            return self.packages() if path.endswith("&page=1") else []
        else:
            package, version = path.split("/")[-3:-1]
            return [{"name": key.split("/")[-1], "sha256": hashlib.sha256(data).hexdigest()}
                    for key, data in self.blobs.items() if key.split("/")[-3:-1] == [package, version]]

    def packages(self):
        return [{"name": name, "version": version, "type": "generic",
                 "created_at": self.created[name, version].isoformat()}
                for name, version in self.created]

    def add(self, name, version, age):
        self.created[name, version] = datetime.now(timezone.utc) - timedelta(days=age)
        self.blobs[f"/api/packages/instanto-io/generic/{name}/{version}/files.tar.gz"] = b""


class CiFilesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.registry = FakeRegistry()

    def attempt(self, number):
        with patch.dict(os.environ, {
                "GITHUB_REPOSITORY": "example/project", "GITHUB_RUN_ID": "101",
                "GITHUB_RUN_ATTEMPT": str(number), "FORGEJO_PACKAGE_USER": "test",
                "FORGEJO_PACKAGE_TOKEN": "test"}):
            files = CiFiles()
        files.transfer = self.registry.transfer
        return files

    def write(self, *paths):
        for path in paths:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(path)

    def put(self, files, *args):
        with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": os.path.abspath("summary")}):
            files.put(*args)

    def test_later_attempt_fetches_files_from_the_earlier_one(self):
        self.write("demo/target/site/index.html", "demo/target/pages/index.html")
        self.put(self.attempt(1), "demo", ["demo/target/site/", "demo/target/pages/"])
        self.attempt(2).get("demo", Path("out"))
        self.assertEqual(Path("out/site/index.html").read_text(), "demo/target/site/index.html")
        self.assertEqual(Path("out/pages/index.html").read_text(), "demo/target/pages/index.html")

    def test_rebuilt_files_replace_the_earlier_attempt(self):
        self.write("site/index.html")
        self.put(self.attempt(1), "demo", ["site"])
        Path("site/index.html").write_text("rebuilt")
        self.put(self.attempt(2), "demo", ["site"])
        self.attempt(2).get("demo", Path("out"))
        self.assertEqual(Path("out/index.html").read_text(), "rebuilt")

    def test_missing_files_are_reported(self):
        with self.assertRaisesRegex(ValueError, "No earlier job"):
            self.attempt(1).get("demo", Path("out"))
        with self.assertRaisesRegex(ValueError, "Nothing matches"):
            collect(["absent"])
        Path("empty").mkdir()
        with self.assertRaisesRegex(ValueError, "no files"):
            collect(["empty"])

    def test_layout_matches_upload_artifact(self):
        self.write("a/target/one.jar", "b/target/two.jar", "b/target/notes.txt", ".git/target/x.jar")
        self.assertEqual(set(collect(["*/target/*.jar"])), {"a/target/one.jar", "b/target/two.jar"})
        self.assertEqual(set(collect(["**/target/*.jar"])), {"a/target/one.jar", "b/target/two.jar"})
        self.assertEqual(set(collect(["a/target/one.jar"])), {"one.jar"})
        self.assertEqual(set(collect(["b/target/*.jar"])), {"two.jar"})

    def test_links_are_refused(self):
        self.write("secret", "site/index.html")
        os.symlink("../secret", "site/link")
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            collect(["site"])

    def test_expiry_leaves_recent_files_and_other_packages(self):
        self.registry.add("ci-files-example-project", "90-1", 8)
        self.registry.add("ci-files-another-repo", "91-2", 7.1)
        self.registry.add("ci-files-example-project", "100-1", 6)
        self.registry.add("ci-example-project-nightly", "80-1", 30)
        self.registry.add("ci-example-ci-files-coverage", "80-1", 30)
        self.registry.add("ci-files-example-project", "1.0", 30)
        self.attempt(1).expire()
        self.assertEqual({tuple(path.split("/")[-3:-1]) for path in self.registry.blobs}, {
            ("ci-files-example-project", "100-1"), ("ci-example-project-nightly", "80-1"),
            ("ci-example-ci-files-coverage", "80-1"), ("ci-files-example-project", "1.0")})


if __name__ == "__main__":
    unittest.main()
