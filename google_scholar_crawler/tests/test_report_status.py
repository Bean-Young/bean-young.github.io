import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from report_status import result


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.stale = {'status': 'stale', 'run_id': '123', 'recoverable': True,
                      'last_success': '2026-11-01T14:33:17Z'}

    def test_external_outage_does_not_fail_job(self):
        code, message = result(self.stale, 'failure', '123', True)
        self.assertEqual(code, 0)
        self.assertIn('no fresh data', message)

    def test_unknown_error_still_fails(self):
        self.assertEqual(result({**self.stale, 'recoverable': False}, 'failure', '123', True)[0], 1)

    def test_old_status_cannot_mask_crash(self):
        self.assertEqual(result(self.stale, 'failure', '124', True)[0], 1)

    def test_no_cached_count_still_fails(self):
        self.assertEqual(result(self.stale, 'failure', '123', False)[0], 1)

    def test_fresh_success(self):
        self.assertEqual(result({'status': 'ok', 'run_id': '123'}, 'success', '123', True)[0], 0)


if __name__ == '__main__':
    unittest.main()
