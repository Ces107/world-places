"""The search of any town of the world, as small files that a page asks for while somebody types. No server.    python tools/names.py <folder out>
Takes GeoNames (CC BY 4.0): every place where people live or lived until now, with its names in all languages and alphabets.
A name is kept by its key: no accents, small letters, letters and figures only. All the names in the order of their keys are cut in blocks:
  regions.gz   {country|region: {language: its name}}
  index.gz     {k: [the first key of each block], t: [beginnings that have a file of their own]}
  b/<n>.gz     block n: {r: [regions], t: [rows]}
  t/<code>.gz  the best known names with that beginning, for those that fill more than two blocks (first the ones called exactly so). code = its letters as hexadecimal numbers joined by '-'
  i/<n>.gz     the places whose number in GeoNames divided by 3000 is n: {r: [regions], p: {number: row without the number}}, for a link
Row: [name, country, region (its place in r), latitude and longitude * 10000, number in GeoNames, people, the name it has there if it is another one, 1 if the name is the one of its municipality]"""
import collections, csv, gzip, heapq, io, json, os, pathlib, re, sys, time, unicodedata, urllib.request as u, zipfile
OUT = pathlib.Path(sys.argv[1]); BLOCK, TOP, OWN = 1400, 100, 500; G = 'https://download.geonames.org/export/dump/'; t0 = time.time()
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


reg = {}; regid = {}
for l in open(get('admin1CodesASCII.txt'), encoding='utf8'): a = l.rstrip('\n').split('\t'); reg[a[0]] = a[1]; regid[int(a[3])] = a[0][:2] + '|' + a[1]
P = {}; byc = collections.Counter(); T = {}; first_of = {}; without = collections.defaultdict(list)   # T: municipalities; first_of: the largest place of each; without: those of which nobody says the people
for r in lines('allCountries.zip', 'allCountries.txt'):
    if r[6] == 'P' and r[7] not in GONE and r[8]: P[int(r[0])] = (r[1], r[8], reg.get(r[8] + '.' + r[10], ''), round(float(r[4]) * 1e4), round(float(r[5]) * 1e4), int(r[14] or 0), r[7]); byc[r[8]] += 1
    if int(r[0]) in P:
        for c in {tuple(r[8:9] + r[10:10 + k]) for k in (2, 3, 4) if r[9 + k]}:
            if c not in first_of or P[first_of[c]][5] < P[int(r[0])][5]: first_of[c] = int(r[0])
            if not P[int(r[0])][5]: without[c].append(int(r[0]))
    elif r[7] in ('ADM3', 'ADM4') or r[7] == 'ADM2' and r[8] == 'JP': k = int(r[7][3]); T[int(r[0])] = (tuple(r[8:9] + r[10:10 + k]), r[1], float(r[4]) * 1e4, float(r[5]) * 1e4)
T = {i: (first_of[c] if P[first_of[c]][5] else min(without[c], key=lambda p: (P[p][3] - y) ** 2 + ((P[p][4] - x) * .8) ** 2), n) for i, (c, n, y, x) in T.items() if c in first_of}; del without
# the name of a municipality leads to its largest place, or to the one nearest to its point when nobody says the people
print(len(P), 'places', len(byc), 'countries', sum(p[5] > 0 for p in P.values()), 'with people', '%.0f s' % (time.time() - t0), flush=True)
N = collections.defaultdict(dict); alt = 0   # place -> key -> name
for i, p in P.items(): N[i][key(p[0])] = p[0]
later = [(i, n) for i, n in T.values()]; R6 = collections.defaultdict(dict); LANG = 'es fr de pt it ja nl pl tr id ru ar ko zh hi'.split()
for r in lines('alternateNamesV2.zip', 'alternateNamesV2.txt'):
    i = int(r[1])
    if i in regid and r[2] in LANG and not (len(r) > 7 and r[7] == '1') and not (len(r) > 6 and r[6] == '1') and (r[2] not in R6[regid[i]] or r[4] == '1'): R6[regid[i]][r[2]] = r[3]
    if i in T and r[2] not in NOT and len(r[3]) <= 60 and not (len(r) > 7 and r[7] == '1'): later.append((T[i][0], r[3])); continue
    if i not in P or r[2] in NOT or (len(r) > 7 and r[7] == '1') or (len(r) > 6 and r[6] == '1') or len(r[3]) > 60: continue
    k = key(r[3])
    if k and k not in N[i]: N[i][k] = r[3]; alt += 1
whole = set()   # names of a municipality, not of the place they lead to
for i, n in later:
    k = key(n)
    if k and k not in N[i]: N[i][k] = n; alt += 1; whole.add((i, n))
print(len(T), 'municipalities', len(R6), 'regions', alt, 'other names', '%.0f s' % (time.time() - t0), flush=True)
A = [(k, i, n) for i, d in N.items() for k, n in d.items() if k]; del N; A.sort(); print(len(A), 'names', '%.0f s' % (time.time() - t0), flush=True)
code = lambda s: '-'.join('%x' % ord(c) for c in s); size = collections.Counter(); files = collections.Counter(); big = 0


def save(f, o):
    global big
    b = gzip.compress(json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0); p = OUT / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b); size[f[0]] += len(b); files[f[0]] += 1; big = max(big, len(b))


def pack(L):
    R = {}; rows = []
    for k, i, n in L: p = P[i]; q = R.setdefault(p[2], len(R)); row = [n, p[1], q, p[3], p[4], i, p[5]]; rows.append(row + [p[0]] + [1] * ((i, n) in whole) if n != p[0] else row)
    return dict(r=list(R), t=rows)


best = lambda a: (-P[a[1]][5], P[a[1]][6] == 'PPLX', len(a[0]), a[0], a[1])
first = [A[j][0] for j in range(0, len(A), BLOCK)]
for n, j in enumerate(range(0, len(A), BLOCK)): save('b/%d.gz' % n, pack(A[j:j + BLOCK]))
tops = []


def top(pre, a, b):   # A[a:b] are the names that begin so
    if b - a <= 2 * BLOCK or len(pre) > 40: return
    n = len(pre); j = a
    if n:
        L = A[a:b]; own = heapq.nsmallest(OWN, (v for v in L if v[0] == pre), key=best); rest = heapq.nsmallest(TOP, (v for v in L if v[0] != pre), key=best); save('t/%s.gz' % code(pre), pack(own + rest)); tops.append(pre)
    while j < b and len(A[j][0]) == n: j += 1
    while j < b:
        c = A[j][0][n]; e = j
        while e < b and A[e][0][n] == c: e += 1
        top(pre + c, j, e); j = e


top('', 0, len(A)); G = collections.defaultdict(list)
for i in P: G[i // 3000].append(i)
for g, L in G.items():
    R = {}; save('i/%d.gz' % g, dict(p={i: [P[i][0], P[i][1], R.setdefault(P[i][2], len(R)), P[i][3], P[i][4], P[i][5]] for i in L}, r=list(R)))
save('regions.gz', {k: {l: n for l, n in v.items() if n != k[3:]} for k, v in R6.items()}); save('index.gz', dict(k=first, t=tops)); json.dump(dict(places=len(P), names=len(A), files=dict(files), bytes=dict(size), largest=big, countries=byc.most_common()), open(OUT / 'count.json', 'w'))
print(dict(files), {k: round(v / 1e6, 2) for k, v in size.items()}, 'MB, the largest', big, '%.0f s' % (time.time() - t0)); print(byc.most_common(25), len(byc))
