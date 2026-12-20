"""Host installs can be split across unrelated directories."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class HostPaths(unittest.TestCase):
    def test_use_only_host_resolved_modules(self):
        repo = Path(__file__).resolve().parents[2]
        shared = repo / ".agents/skills/test-grill-me/scripts"
        points = repo / "skills/test-point-discovery/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            for src, target in [(shared, "questions"), (points, "planning")]:
                shutil.copytree(src, Path(tmp) / target, ignore=shutil.ignore_patterns("__pycache__"))
            # Provide the host copy first and leave a discoverable sibling in
            # the checkout. Neither entry may silently swap in that sibling.
            for entry, provider, expected in (
                (points, "questions", "stage_records"),
                (shared, "planning", "point_stages"),
            ):
                with self.subTest(entry=entry):
                    script = """
import sys
from pathlib import Path
entry, provider, expected = sys.argv[1:]
sys.path[:0] = [entry, provider]
before = list(sys.path)
if expected == 'point_stages':
    import manual_entry
    manual_entry._load_parent('test-point-discovery', 'point_stages')
else:
    import point_stages
assert Path(sys.modules[expected].__file__).parent == Path(provider)
assert sys.path == before
"""
                    result = subprocess.run([sys.executable, "-IB", "-c", script,
                                             str(entry), str(Path(tmp) / provider), expected],
                                            cwd=tmp, capture_output=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
