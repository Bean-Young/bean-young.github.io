import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from scholar_profile import parse_profile, fetch_profile

PROFILE = '''<html><div id="gsc_prf_in">Yuezhe Yang</div>
<table id="gsc_rsb_st"><tr><th>All</th><th>Since 2021</th></tr>
<tr><td>Citations</td><td class="gsc_rsb_std">1,234</td><td class="gsc_rsb_std">1,200</td></tr>
<tr><td>h-index</td><td class="gsc_rsb_std">5</td><td class="gsc_rsb_std">4</td></tr>
<tr><td>i10-index</td><td class="gsc_rsb_std">3</td><td class="gsc_rsb_std">2</td></tr></table>
<table><tr class="gsc_a_tr"><td><a class="gsc_a_at">A &amp; B</a></td><td><a class="gsc_a_ac">12</a></td></tr>
<tr class="gsc_a_tr"><td><a class="gsc_a_at">New paper</a></td><td><a class="gsc_a_ac"></a></td></tr></table>
<button id="gsc_bpf_more" disabled>Show more</button></html>'''


class CitationTests(unittest.TestCase):
    def test_parse_counts_and_publications(self):
        author = parse_profile(PROFILE, 'SBZ_9bAAAAAJ')
        self.assertEqual(author['citedby'], 1234)
        self.assertEqual(author['publications']['A & B']['num_citations'], 12)
        self.assertEqual(author['publications']['New paper']['num_citations'], 0)
        self.assertTrue(author['publications_complete'])

    def test_zero_is_valid(self):
        self.assertEqual(parse_profile(PROFILE.replace('1,234', '0'), 'id')['citedby'], 0)

    def test_reject_challenge_or_missing_counts(self):
        for html in ['<html>CAPTCHA</html>', PROFILE.replace('1,234', '--')]:
            with self.assertRaises(ValueError):
                parse_profile(html, 'id')

    def test_http_timeout_and_large_page(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value.read.return_value = PROFILE.encode()
        def opener(request, timeout):
            self.assertEqual(timeout, 25)
            self.assertIn('pagesize=100', request.full_url)
            return response
        self.assertEqual(fetch_profile('id', opener)['citedby'], 1234)

    def test_success_and_failure_preserve_real_timestamp(self):
        with tempfile.TemporaryDirectory() as temp:
            results = Path(temp)
            with patch.object(main, 'RESULTS_DIR', results), patch.object(main.time, 'sleep'):
                with patch.object(main, 'fetch_profile', return_value=parse_profile(PROFILE, 'id')):
                    self.assertEqual(main.main(), 0)
                data = (results / 'gs_data.json').read_bytes()
                first = json.loads(data)
                with patch.object(main, 'fetch_profile', side_effect=TimeoutError('blocked')):
                    self.assertEqual(main.main(), 1)
                self.assertEqual((results / 'gs_data.json').read_bytes(), data)
                shield = json.loads((results / 'gs_data_shieldsio.json').read_text())
                self.assertEqual(shield['status'], 'stale')
                self.assertEqual(shield['message'], '1234')
                self.assertEqual(shield['last_success'], first['updated'])

    def test_first_run_failure_does_not_invent_zero(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(main.time, 'sleep'):
            with patch.object(main, 'RESULTS_DIR', Path(temp)), patch.object(main, 'fetch_profile', side_effect=TimeoutError()):
                self.assertEqual(main.main(), 1)
                self.assertFalse((Path(temp) / 'gs_data_shieldsio.json').exists())


if __name__ == '__main__':
    unittest.main()
