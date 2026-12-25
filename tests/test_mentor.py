"""在隔离目录测试，避免读取用户记忆。"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class Mentor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = self.root / "scripts" / "mentor.py"
        self.script.parent.mkdir()
        shutil.copyfile(Path(__file__).resolve().parents[1] / "scripts" / "mentor.py", self.script)
        self.mem = self.root / "memory"
        self.call("init")

    def call(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-X", "utf8", str(self.script), *args],
                                capture_output=True, encoding="utf-8")
        if fail:
            self.assertNotEqual(result.returncode, 0)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def note(self, key, project="demo", ref=""):
        (self.mem / "feedback" / (key + ".md")).write_text(
            f"# 阅读节奏\nID: {key}\n项目: {project}\n类型: 反馈\n状态: 待复盘\n"
            f"标签: 太快\n关联: {ref}\n类别: 节奏\n", encoding="utf-8")

    def test_threshold(self):
        for i in range(5):
            self.note(str(i))
        self.assertFalse(self.call("feedback", "demo")["触发复盘"])
        self.note("5")
        self.assertEqual(self.call("feedback", "demo")["触发复盘"], ["节奏"])

    def test_index(self):
        self.note("first")
        self.note("second", ref="first")
        self.note("other", "other")
        index = self.mem / "index.json"
        index.write_text("{", encoding="utf-8")
        self.assertEqual(len(self.call("find", "demo", "太快")), 2)
        self.assertEqual(json.loads(index.read_text(encoding="utf-8"))["first"]["引用者"], ["second"])
        self.note("broken", ref="missing")
        self.call("check", fail=True)

    def test_files(self):
        p = self.root / "a.c"
        p.write_text("int a;")
        cfg = {"roots": {"a": str(self.root)}, "files": {"a": ["a.c"]}, "context": {}}
        spec = "projects/test.json"
        (self.mem / spec).write_text(json.dumps(cfg))
        self.call("accept", spec)
        self.assertFalse(self.call("scan", spec)["变化"])
        p.write_text("int b;")
        for _ in range(2):
            self.assertIn("file/a/a.c", self.call("scan", spec)["变化"])
        p.unlink()
        self.call("accept", spec, fail=True)

    def test_bounds(self):
        self.call("scan", "../secret.json", fail=True)
        p = self.mem / "INDEX.md"
        p.write_text("keep")
        self.call("init")
        self.assertEqual(p.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
