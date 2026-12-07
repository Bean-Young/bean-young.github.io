"""Distinguish an expected external outage from a broken update pipeline."""
import json
import os
import sys
from pathlib import Path


def result(status, outcome, run_id, has_cached_count):
    current = status.get('run_id') == run_id
    if current and outcome == 'success' and status.get('status') == 'ok':
        return 0, 'Fresh Google Scholar citation data fetched.'
    if (current and outcome == 'failure' and status.get('status') == 'stale'
            and status.get('recoverable') is True and status.get('last_success')
            and has_cached_count):
        return 0, 'Google Scholar unavailable. Cached counts retained; no fresh data fetched.'
    return 1, 'Citation update failed unexpectedly, or no valid cached count is available.'


def main():
    results = Path(__file__).resolve().parent / 'results'
    status_path = results / 'gs_update_status.json'
    status = json.loads(status_path.read_text()) if status_path.exists() else {}
    data_path = results / 'gs_data.json'
    data = json.loads(data_path.read_text()) if data_path.exists() else {}
    code, message = result(status, os.environ.get('SCHOLAR_OUTCOME'),
                           os.environ.get('GITHUB_RUN_ID'),
                           isinstance(data.get('citedby'), int) and data['citedby'] >= 0)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
        summary.write('## Scholar citation update\n\n' + message + '\n\n')
        summary.write(f"Last successful fetch: {status.get('last_success', 'Unknown')}\n")
    if status.get('status') == 'stale':
        print('::warning::' + message)
    return code


if __name__ == '__main__':
    sys.exit(main())
