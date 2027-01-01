import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pocket import compact, run, LIMIT


class Tests(unittest.TestCase):
    def test_duplicates(self):
        self.assertEqual(compact(b"ok\n"*10)["body"], "L10 x10 ok")

    def test_secrets(self):
        report = compact(b'Authorization: Bearer abc\n{"api_key":"abc"}\npassword=abc\nOK')
        self.assertEqual(report["hidden_lines"], 3)
        self.assertNotIn("abc", report["body"])

    def test_block(self):
        data = b"-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----\nok"
        self.assertEqual(compact(data)["body"], "ok")

    def test_priority(self):
        report = compact(b"FAILED test\n" + b"x"*100, 64)
        self.assertIn("FAILED", report["body"])
        self.assertEqual(report["shortened"], 1)

    def test_unicode(self):
        for size in range(64, 120):
            report = compact(("Ошибка 🚗"*80).encode(), size)
            self.assertLessEqual(len(report["body"].encode()), size)
            self.assertNotIn("\ufffd", report["body"])

    def test_bounds(self):
        with self.assertRaises(ValueError):
            compact(b"x"*(LIMIT+1))
        with self.assertRaises(ValueError):
            compact(b"x", 0)

    def test_reject(self):
        with self.assertRaises(ValueError):
            run("status && echo bad")

    def test_status(self):
        self.assertIn("free_gib", run("status"))

    def test_plain(self):
        self.assertEqual(compact(b"short\nlog")["body"], "short\nlog")

    def test_scan(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "broken.py").write_text("if :")
            Path(folder, "good.py").write_text("raise RuntimeError()")
            with patch.object(Path, "cwd", return_value=Path(folder)):
                result = run("scan")
                self.assertEqual(result["errors"], 1)
                self.assertEqual(result["parsed"], 2)
                self.assertIn("broken.py", result["body"])

    def test_empty(self):
        self.assertEqual(run("summary")["body_bytes"], 0)

    def test_color(self):
        self.assertEqual(compact(b"\x1b[31mERROR\x1b[0m")["body"], "ERROR")


if __name__ == "__main__":
    unittest.main()
