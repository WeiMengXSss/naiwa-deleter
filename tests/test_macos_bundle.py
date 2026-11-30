"""Run a harmless demonstration of the packaged macOS application."""
from pathlib import Path
import subprocess
import sys
import unittest


PROJECT = Path(__file__).resolve().parents[1]
EXECUTABLE = PROJECT / "dist/NaiwaDeleter.app/Contents/MacOS/NaiwaDeleter"


@unittest.skipUnless(sys.platform == "darwin" and EXECUTABLE.is_file(), "Requires a built macOS App")
class MacOSBundleTests(unittest.TestCase):
    def test_packaged_demo_completes_without_a_file(self):
        result = subprocess.run([str(EXECUTABLE), "--demo", "--seed", "3"],
                                cwd=PROJECT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
