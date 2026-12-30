"""Which edition of the map of Overture is there today: writes {"release": "2026-12-16.0"} in the file.    python tools/release.py site/release.json
Each edition is deleted after 60 days. An edition is taken only when its five files answer in pieces, begin as they should, and have the zoom that the page asks for;
if the newest one does not, the one before it. If none does, the file stays as it was and the job fails, so that somebody looks."""
import json, pathlib, re, sys, urllib.request as u
S3 = 'https://overturemaps-extras-us-west-2.s3.amazonaws.com/'; NEED = {'buildings': (14, 100e9), 'transportation': (14, 50e9), 'base': (13, 50e9), 'divisions': (10, 5e9), 'places': (14, 5e9)}


def good(r):
    for f, (zoom, least) in NEED.items():
        with u.urlopen(u.Request(f'{S3}tiles/{r}/{f}.pmtiles', headers={'Range': 'bytes=0-126', 'User-Agent': 'cesio-build/1', 'Origin': 'https://cesio.es'}), timeout=60) as a:
            b, size, free = a.read(), int(a.headers['Content-Range'].split('/')[1]), a.headers.get('Access-Control-Allow-Origin')
        if a.status != 206 or b[:7] != b'PMTiles' or b[7] != 3 or b[101] < zoom or size < least or free not in ('*', 'https://cesio.es'): print(r, f, 'is not as it should', a.status, b[:8], b[101], size, free); return False
    return True


L = sorted(re.findall(r'<Prefix>tiles/(\d{4}-\d\d-\d\d\.\d+)/</Prefix>', u.urlopen(S3 + '?list-type=2&prefix=tiles/&delimiter=/', timeout=60).read().decode()), reverse=True); print(L)
for r in L:
    try: ok = good(r)
    except Exception as e: print(r, e); ok = False
    if ok: p = pathlib.Path(sys.argv[1]); p.write_text(json.dumps({'release': r}), encoding='utf8', newline='\n'); print('taken', r); break
else: sys.exit('no edition is good: the page goes on with its second source')
