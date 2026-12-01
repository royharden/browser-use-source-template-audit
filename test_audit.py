"""Offline checks of the fixed fixture report and the pinned declaration source."""

import hashlib
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit


EXPECTED_REPORT = (
    '{"decision":"allow","reason":"fixture-navigation"}\n'
    '{"decision":"deny","reason":"action-not-allowed"}\n'
    '{"decision":"deny","reason":"action-not-allowed"}\n'
    '{"decision":"deny","reason":"invalid-action"}\n'
)


class AuditTests(unittest.TestCase):
    def test_pinned_source_and_declarations(self):
        source = audit.SOURCE.read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), audit.SOURCE_SHA256)
        audit.check_source(source)
        self.assertEqual(audit.SOURCE.read_bytes(), source)

    def test_fixed_fixture_results(self):
        output = audit.evaluate_records(audit.FIXTURES)
        self.assertEqual(output, EXPECTED_REPORT.encode("ascii").splitlines())

    def test_report_stdout_stderr_and_source_bytes(self):
        original_source = audit.SOURCE.read_bytes()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(audit.main(), 0)
        self.assertEqual(stdout.getvalue(), EXPECTED_REPORT)
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(audit.SOURCE.read_bytes(), original_source)

    def test_isolated_interpreter(self):
        self.assertTrue(sys.flags.isolated)
        self.assertTrue(sys.flags.no_site)
        self.assertTrue(sys.dont_write_bytecode)


if __name__ == "__main__":
    unittest.main(verbosity=2)
