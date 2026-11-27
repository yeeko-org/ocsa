"""Time the unfiltered first page of each non-catalog list endpoint.

Read-only GETs against the local API, with the params the dashboard sends
on a first load (page=1, page_size=40, empty q). Three calls each; prints
every call, the median, the payload size and the total the API reports.

Usage (API running on :8000):
    python3 time_first_page.py [http://localhost:8000/api]
"""
import json
import re
import statistics
import sys
import time
import urllib.request

API = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/api'
CRED = ('/home/rick/dev/ibero/ocsa/docs/keys/'
        'local-dashboard-credentials.md')
COLLS = ['note', 'article', 'project', 'conflict', 'actor', 'event',
         'impact', 'location', 'displacement', 'status_history',
         'participant', 'interest', 'involved', 'mention', 'note_file',
         'project_file', 'scraped_record']


def token() -> str:
    txt = open(CRED, encoding='utf8').read()
    user = re.search(r'Usuario:\s*`([^`]+)`', txt).group(1)
    pwd = re.search(r'Contraseña:\s*`([^`]+)`', txt).group(1)
    req = urllib.request.Request(
        f'{API}/login/', method='POST',
        data=json.dumps({'username': user, 'password': pwd}).encode(),
        headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req))['token']


def main() -> None:
    tok = token()
    for coll in COLLS:
        url = f'{API}/{coll}/?page=1&page_size=40&q='
        times, size, total, rows, status = [], None, None, None, None
        for _ in range(3):
            req = urllib.request.Request(
                url, headers={'Authorization': f'Token {tok}'})
            t = time.perf_counter()
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    body = r.read()
                    status = r.status
            except urllib.error.HTTPError as e:
                body, status = e.read(), e.code
            times.append(round((time.perf_counter() - t) * 1000))
            size = len(body)
            try:
                data = json.loads(body)
                if isinstance(data, dict) and 'results' in data:
                    total, rows = data.get('total'), len(data['results'])
                elif isinstance(data, list):
                    total, rows = 'unpaginated', len(data)
            except ValueError:
                pass
        print(json.dumps({'coll': coll, 'status': status, 'ms': times,
                          'median_ms': statistics.median(times),
                          'bytes': size, 'rows': rows, 'total': total}))


if __name__ == '__main__':
    main()
