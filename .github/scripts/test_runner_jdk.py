import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).parent.parent / "actions/java/runner-jdk.sh"


class RunnerJdkTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "jvm").mkdir()

    def jdk(self, name, version, compiler=True):
        home = self.root / name
        (home / "bin").mkdir(parents=True)
        (home / "release").write_text(f'IMPLEMENTOR="Test"\nJAVA_VERSION="{version}"\n')
        if compiler:
            (home / "bin/javac").touch(mode=0o755)
        return str(home)

    def select(self, wanted, **environment):
        result = subprocess.run(
            ["bash", str(SCRIPT), wanted],
            env={
                "PATH": os.environ["PATH"],
                "JVM_DIRECTORY": str(self.root / "jvm"),
                "GITHUB_ENV": str(self.root / "env"),
                "GITHUB_PATH": str(self.root / "path"),
                **environment,
            },
            capture_output=True,
            text=True,
        )
        if result.returncode:
            self.assertFalse((self.root / "env").exists())
            self.assertIn("::error::", result.stdout)
            return None
        home = (self.root / "env").read_text().strip().removeprefix("JAVA_HOME=")
        self.assertEqual(home + "/bin", (self.root / "path").read_text().strip())
        self.assertIn("::warning::", result.stdout)
        return home

    def test_uses_java_home(self):
        home = self.jdk("temurin", "21.0.9")
        self.assertEqual(home, self.select("21", JAVA_HOME=home))

    def test_looks_past_a_java_home_of_another_version(self):
        other = self.jdk("temurin", "17.0.2")
        hosted = self.jdk("hosted", "21.0.9")
        self.assertEqual(hosted, self.select("21", JAVA_HOME=other, JAVA_HOME_21_X64=hosted))

    def test_finds_an_installed_jdk(self):
        self.jdk("jvm/a-runtime", "21.0.9", compiler=False)
        home = self.jdk("jvm/temurin-21-jdk-amd64", "21.0.9")
        self.assertEqual(home, self.select("21"))

    def test_an_exact_version_must_match(self):
        home = self.jdk("jvm/21", "21.0.9")
        self.assertIsNone(self.select("21.0.1"))
        self.assertEqual(home, self.select("21.0.9"))

    def test_understands_the_old_numbering(self):
        home = self.jdk("jvm/8", "1.8.0_442")
        self.assertEqual(home, self.select("8"))

    def test_fails_when_no_version_matches(self):
        self.jdk("jvm/17", "17.0.2")
        self.assertIsNone(self.select("21"))
        self.assertIsNone(self.select("1"))


if __name__ == "__main__":
    unittest.main()
