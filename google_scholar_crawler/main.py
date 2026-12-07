import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError

from scholar_profile import fetch_profile, SerpApiError

RESULTS_DIR = Path(__file__).resolve().parent / 'results'


def write_json(path, payload):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    data_path = RESULTS_DIR / 'gs_data.json'
    shield_path = RESULTS_DIR / 'gs_data_shieldsio.json'
    attempted = datetime.now(timezone.utc).isoformat()
    run_id = os.environ.get('GITHUB_RUN_ID', 'local')
    author_id = os.environ.get('GOOGLE_SCHOLAR_ID') or 'SBZ_9bAAAAAJ'
    error = None
    for attempt in range(2):
        try:
            author = fetch_profile(author_id)
            break
        except Exception as exc:
            error = exc
            print(f'Scholar attempt {attempt + 1}/2 failed: {exc}', flush=True)
            if attempt == 0:
                time.sleep(5)
    else:
        previous = json.loads(data_path.read_text(encoding='utf-8')) if data_path.exists() else {}
        recoverable = ((isinstance(error, HTTPError) and error.code in (403, 408, 429, 500, 502, 503, 504))
                       or (isinstance(error, SerpApiError) and error.status in (408, 429, 500, 502, 503, 504))
                       or (isinstance(error, (URLError, TimeoutError, ConnectionError))
                           and not isinstance(error, HTTPError)))
        status = {'status': 'stale', 'last_attempt': attempted, 'run_id': run_id,
                  'recoverable': recoverable,
                  'last_success': previous.get('updated'),
                  'error': type(error).__name__ + ': ' + str(error)}
        write_json(RESULTS_DIR / 'gs_update_status.json', status)
        if isinstance(previous.get('citedby'), int):
            write_json(shield_path, {'schemaVersion': 1, 'label': 'citations',
                                    'message': str(previous['citedby']), **status})
        print('::warning::Scholar fetch failed. Previous counts retained; see gs_update_status.json.', flush=True)
        return 1

    author['updated'] = datetime.now(timezone.utc).isoformat()
    write_json(data_path, author)
    status = {'status': 'ok', 'last_attempt': attempted, 'last_success': author['updated'], 'run_id': run_id}
    write_json(shield_path, {'schemaVersion': 1, 'label': 'citations',
                            'message': str(author['citedby']), **status})
    write_json(RESULTS_DIR / 'gs_update_status.json', status)
    print(f"Updated citations: {author['citedby']}; publications: {len(author['publications'])}", flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
