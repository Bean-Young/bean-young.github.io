import copy
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scholar_profile import fetch_profile, parse_serpapi_profile, SerpApiError

PAYLOAD = {
    'search_metadata': {'status': 'Success'},
    'search_parameters': {'author_id': 'SBZ_9bAAAAAJ'},
    'author': {'name': 'Yuezhe Yang', 'affiliations': 'Anhui University'},
    'cited_by': {'table': [
        {'citations': {'all': 65, 'since_2021': 64}},
        {'h_index': {'all': 5, 'since_2021': 4}},
        {'i10_index': {'all': 3, 'since_2021': 2}}]},
    'articles': [{'title': 'Example paper', 'citation_id': 'id:paper', 'cited_by': {'value': 8}}]
}


class SerpApiTests(unittest.TestCase):
    def test_total_is_not_sum_of_publication_counts(self):
        data = parse_serpapi_profile(PAYLOAD, 'SBZ_9bAAAAAJ')
        self.assertEqual(data['citedby'], 65)
        self.assertEqual(data['publications']['id:paper']['num_citations'], 8)
        self.assertEqual(data['source'], 'Google Scholar via SerpAPI')

    def test_zero_total_is_valid(self):
        payload = copy.deepcopy(PAYLOAD)
        payload['cited_by']['table'][0]['citations']['all'] = 0
        self.assertEqual(parse_serpapi_profile(payload, 'SBZ_9bAAAAAJ')['citedby'], 0)

    def test_uncited_article_null_counts_are_zero(self):
        payload = copy.deepcopy(PAYLOAD)
        payload['articles'][0]['cited_by']['value'] = None
        self.assertEqual(parse_serpapi_profile(payload, 'SBZ_9bAAAAAJ')['publications']['id:paper']['num_citations'], 0)

    def test_invalid_or_wrong_author_is_rejected(self):
        for payload in [{'error': 'invalid key'}, {**PAYLOAD, 'cited_by': {}},
                        {**PAYLOAD, 'search_parameters': {'author_id': 'other'}}]:
            with self.assertRaises(ValueError):
                parse_serpapi_profile(payload, 'SBZ_9bAAAAAJ')

    def test_authenticated_request_and_secret_not_in_output(self):
        def opener(request, timeout):
            params = parse_qs(urlparse(request.full_url).query)
            self.assertEqual(params['engine'], ['google_scholar_author'])
            self.assertEqual(params['api_key'], ['test-secret'])
            self.assertEqual(timeout, 30)
            return io.BytesIO(json.dumps(PAYLOAD).encode())
        with patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-secret'}):
            result = fetch_profile('SBZ_9bAAAAAJ', opener)
        self.assertNotIn('test-secret', json.dumps(result))

    def test_http_errors_never_include_key_or_response_body(self):
        def opener(request, timeout):
            raise HTTPError(request.full_url, 429, 'provider error', {}, io.BytesIO(b'test-secret'))
        with patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-secret'}):
            with self.assertRaises(SerpApiError) as caught:
                fetch_profile('SBZ_9bAAAAAJ', opener)
        self.assertEqual(caught.exception.status, 429)
        self.assertNotIn('test-secret', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
