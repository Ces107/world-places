"""The search of any town of the world, as small files that a page asks for while somebody types. No server.    python tools/names.py <folder out>
Takes GeoNames (CC BY 4.0): every place where people live or lived until now, with its names in all languages and alphabets.
A name is kept by its key: no accents, small letters, letters and figures only. The files are a tree by the first letters of the key:
  n/<code>.gz    code = the letters, each as its hexadecimal number joined by '-'. JSON {r: [regions], t: [rows]} : ALL the names that begin so, or, when they are more than LEAF, the TOP best known
  tree.gz        {code: 1 when the file has everything, 0 when it has only the best known}
Row: [name, country, region (its place in r), latitude and longitude * 10000, number in GeoNames, people, the name it has there if it is another one]"""
import collections, csv, gzip, io, json, os, pathlib, re, sys, time, unicodedata, urllib.request as u, zipfile
OUT = pathlib.Path(sys.argv[1]); LEAF, TOP = 1500, 80; G = 'https://download.geonames.org/export/dump/'; t0 = time.time()
GONE = {'PPLH', 'PPLQ', 'PPLW', 'PPLCH'}; NOT = {'link', 'post', 'iata', 'icao', 'faac', 'tcid', 'unlc', 'abbr', 'wkdt', 'phon', 'piny', 'fr_1793'}


def key(s):
    s = unicodedata.normalize('NFKD', s.lower().replace('ß', 'ss').replace('ø', 'o').replace('ł', 'l').replace('đ', 'd').replace('ı', 'i').replace('æ', 'ae').replace('œ', 'oe').replace('ð', 'd').replace('þ', 'th'))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn' or '\u0900' <= c <= '\u109f' or '\u3099' <= c <= '\u309a'); return ''.join(c for c in s if c.isalnum() or unicodedata.category(c) in ('Mn', 'Mc'))


def get(n):
    if not os.path.exists(n): u.urlretrieve(G + n, n)
    return n


def lines(z, n):
    with zipfile.ZipFile(get(z)) as f, f.open(n) as g:
        for l in io.TextIOWrapper(g, 'utf8', newline='\n'): yield l.rstrip('\n').split('\t')


reg = {a[0]: a[1] for a in (l.split('\t') for l in open(get('admin1CodesASCII.txt'), encoding='utf8'))}
P = {}; byc = collections.Counter()
for r in lines('allCountries.zip', 'allCountries.txt'):
    if r[6] == 'P' and r[7] not in GONE and r[8]: P[int(r[0])] = (r[1], r[8], reg.get(r[8] + '.' + r[10], ''), round(float(r[4]) * 1e4), round(float(r[5]) * 1e4), int(r[14] or 0), r[7]); byc[r[8]] += 1
print(len(P), 'places', len(byc), 'countries', sum(p[5] > 0 for p in P.values()), 'with people', '%.0f s' % (time.time() - t0), flush=True)
N = collections.defaultdict(dict); alt = 0   # place -> key -> name
for i, p in P.items(): N[i][key(p[0])] = p[0]
for r in lines('alternateNamesV2.zip', 'alternateNamesV2.txt'):
    i = int(r[1])
    if i not in P or r[2] in NOT or (len(r) > 7 and r[7] == '1') or (len(r) > 6 and r[6] == '1') or len(r[3]) > 60: continue
    k = key(r[3])
    if k and k not in N[i]: N[i][k] = r[3]; alt += 1
print(alt, 'other names', '%.0f s' % (time.time() - t0), flush=True)
A = [(k, i, n) for i, d in N.items() for k, n in d.items() if k]; del N; A.sort(); print(len(A), 'names', '%.0f s' % (time.time() - t0), flush=True)
code = lambda s: '-'.join('%x' % ord(c) for c in s); tree = {}; size = files = 0; big = 0; (OUT / 'n').mkdir(parents=True, exist_ok=True)


def write(pre, L, whole):
    global size, files, big
    R = {}; rows = []
    for k, i, n in L:
        p = P[i]; q = R.setdefault(p[2], len(R)); row = [n, p[1], q, p[3], p[4], i, p[5]]; rows.append(row + [p[0]] if n != p[0] else row)
    b = gzip.compress(json.dumps(dict(r=list(R), t=rows), ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0); (OUT / 'n' / (code(pre) + '.gz')).write_bytes(b); size += len(b); files += 1; big = max(big, len(b)); tree[code(pre)] = int(whole)


best = lambda a: (-P[a[1]][5], P[a[1]][6] == 'PPLX', len(a[0]), a[0], a[1])


def split(pre, L):
    same = all(k == pre for k, _, _ in L)
    if len(L) <= LEAF or same or len(pre) > 30: write(pre, sorted(L, key=best), 1); return
    n = len(pre); own = [a for a in L if a[0] == pre]   # called exactly so: they stay in this file, all of them
    if pre: write(pre, sorted(own, key=best) + [a for a in sorted(L, key=best)[:TOP + len(own)] if a[0] != pre][:TOP], 0)
    H = collections.defaultdict(list)
    for a in L:
        if len(a[0]) > n: H[a[0][n]].append(a)
    for c, v in H.items(): split(pre + c, v)


split('', A); (OUT / 'tree.gz').write_bytes(gzip.compress(json.dumps(tree, separators=(',', ':')).encode(), 9, mtime=0))
json.dump(dict(places=len(P), names=len(A), files=files, bytes=size, largest=big, tree=(OUT / 'tree.gz').stat().st_size, countries=byc.most_common()), open(OUT / 'count.json', 'w'))
print(files, 'files', round(size / 1e6), 'MB, the largest', big, 'tree', (OUT / 'tree.gz').stat().st_size, '%.0f s' % (time.time() - t0)); print(byc.most_common(25), len(byc))
