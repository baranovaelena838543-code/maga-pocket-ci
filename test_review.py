import tempfile
import unittest
from pathlib import Path
from review import compare, read

ROOT = Path(__file__).parent


class Review(unittest.TestCase):
    def parse(self, body):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "report.xml"
            p.write_text(body, encoding="utf-8")
            return read(p)

    def test_example(self):
        r = compare(read(ROOT/"before.xml"), read(ROOT/"after.xml"))
        self.assertEqual(set(r["changes"]), {"regressions", "still_failing", "recovered",
                                            "now_skipped", "missing"})
        self.assertNotIn("AssertionError", str(r))

    def test_missing_is_not_recovered(self):
        self.assertEqual(compare({("a","b"):("failed", [])}, {})["counts"]["recovered"], 0)

    def test_details(self):
        r = compare({}, read(ROOT/"after.xml"), True)
        self.assertIn("AssertionError", str(r))
        self.assertEqual(r["counts"]["new_failures"], 2)

    def test_namespaced(self):
        r = self.parse('<testsuites xmlns="urn:x"><testsuite><testcase name="a"/></testsuite></testsuites>')
        self.assertEqual(r[("", "a")][0], "passed")

    def test_bad_inputs(self):
        for s in ('<testsuite/>', '<!DOCTYPE x><testsuite><testcase name="a"/></testsuite>',
                  '<testsuite><testcase name="a"/><testcase name="a"/></testsuite>',
                  '<testsuite><testcase name="a"><skipped/><error/></testcase></testsuite>'):
            with self.assertRaises(ValueError):
                self.parse(s)

    def test_all_transitions(self):
        for old in ("passed", "failed", "skipped", None):
            for new in ("passed", "failed", "skipped", None):
                def state(value):
                    return {("a","b"):(value, [])} if value else {}
                r = compare(state(old), state(new))
                self.assertEqual(sum(r["counts"].values()), int(bool(old or new)))
                self.assertEqual(r["counts"]["recovered"], int(old=="failed" and new=="passed"))
