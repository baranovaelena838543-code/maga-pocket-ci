import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from review import read

ROOT = Path(__file__).resolve().parent


class Action(unittest.TestCase):
    def test_unattributed_error(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, "suite.xml")
            f.write_text('<testsuite errors="1"><testcase name="ok"/></testsuite>')
            with self.assertRaises(ValueError):
                read(f)

    def test_action(self):
        for report, gate, code in [('after.xml','true',1), ('before.xml','true',0),
                                   ('after.xml','false',0), ('missing.xml','false',2)]:
            with tempfile.TemporaryDirectory() as d:
                out, summary = Path(d,'out'), Path(d,'summary')
                env = dict(os.environ, GITHUB_OUTPUT=str(out), GITHUB_STEP_SUMMARY=str(summary),
                           BASE_REPORT=str(ROOT/'before.xml'), NEW_REPORT=str(ROOT/report),
                           ENABLE_GATE=gate)
                p = subprocess.run([sys.executable,'-I','-B',str(ROOT/'ci.py')],
                                   cwd=d, env=env, capture_output=True)
                self.assertEqual(p.returncode, code, p.stderr)
                if code != 2:
                    self.assertIn('blocked='+str(report=='after.xml').lower(), out.read_text())
                    self.assertNotIn('login', summary.read_text())
