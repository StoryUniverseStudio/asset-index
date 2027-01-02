"""Makes index.json from what is published on GitHub. Nothing is read from this computer's own copies.
    python3 make_index.py [--check]      Needs the gh command, signed in to any account, and Python 3.9 or later.
--check makes the index again and says what differs, without changing the file."""
import hashlib, json, re, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ORG = 'StoryUniverseStudio'
NOT_ASSETS = {'asset-format', 'asset-authoring', 'asset-index'}
MAPS = '.png', '.jpg', '.jpeg', '.exr', '.tif', '.tiff', '.webp'
KEEP = 'title', 'description', 'type', 'tags', 'presets', 'movement', 'provides', 'needs'


def ask(query, **values):
    a = ['gh', 'api', 'graphql', '-f', 'query=' + query]
    for k, v in values.items(): a += ['-f', f'{k}={v}']
    return json.loads(subprocess.run(a, capture_output=True, text=True, check=True).stdout)['data']


def get(url):   # signed out, as anyone else would
    with urllib.request.urlopen(url, timeout=60) as r: return r.read()


def raw(repo, version, path): return f'https://raw.githubusercontent.com/{ORG}/{repo}/v{version}/{urllib.parse.quote(path)}'


def repositories():   # each public repository, and its newest version
    out, after = {}, ''
    while True:
        d = ask('query($org:String!){organization(login:$org){repositories(first:50,privacy:PUBLIC,orderBy:{field:NAME,direction:ASC}%s){pageInfo{hasNextPage endCursor} nodes{name refs(refPrefix:"refs/tags/",first:100){nodes{name}}}}}}' % (f',after:"{after}"' if after else ''), org=ORG)['organization']['repositories']
        for n in d['nodes']:
            v = [tuple(map(int, t['name'][1:].split('.'))) for t in n['refs']['nodes'] if re.fullmatch(r'v\d+\.\d+\.\d+', t['name'])]
            if v and n['name'] not in NOT_ASSETS: out[n['name']] = '.'.join(map(str, max(v)))
        if not d['pageInfo']['hasNextPage']: return out
        after = d['pageInfo']['endCursor']


def lists(repo, version, recipes):   # which attached file list belongs to which recipe. The list itself has to name the recipe, so nothing rests on how GitHub changes file names
    d = ask('query($org:String!,$repo:String!,$tag:String!){repository(owner:$org,name:$repo){release(tagName:$tag){releaseAssets(first:100){nodes{name downloadUrl size}}}}}', org=ORG, repo=repo, tag='v' + version)['repository']['release']
    plain = lambda s: re.sub('[^a-z0-9]', '', s.lower()); out = {}
    for a in d['releaseAssets']['nodes'] if d else []:
        if not a['name'].endswith('.files.json'): continue
        b = get(a['downloadUrl']); named = {r['file'] for t in json.loads(b)['targets'] for r in t['recipes']}
        for r in recipes:
            if plain(r[:-5]) == plain(a['name'][:-11]) and f'{repo}/{r}' in named: out[r] = {'url': a['downloadUrl'], 'sha256': hashlib.sha256(b).hexdigest(), 'size': len(b)}
    return out


def entry(item):
    repo, version = item
    try: a = json.loads(get(raw(repo, version, 'asset.json')))
    except urllib.error.HTTPError as e:
        if e.code == 404: return repo, None, []
        raise
    bad = [] if a['version'] == version else [f'{repo}: asset.json says {a["version"]}, but the tag is v{version}']
    e = {'source': f'github:{ORG}/{repo}', 'version': version, 'asset': raw(repo, version, 'asset.json'), **{k: a[k] for k in KEEP if k in a}}
    if a.get('thumbnail'): e['thumbnail'] = raw(repo, version, a['thumbnail'])
    offers = [{k: o[k] for k in ('kind', 'name', 'file', 'animation') if k in o} for o in a.get('interface', {}).get('offers', [])]
    if offers: e['offers'] = offers
    for f in sorted({p['file'] for p in a.get('provides', []) if 'file' in p}):   # the specifications this repository owns
        b = get(raw(repo, version, f)); e.setdefault('specifications', []).append({'file': f, 'url': raw(repo, version, f), 'size': len(b), 'blob': hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()})
    if a.get('recipes'):
        found = lists(repo, version, a['recipes']); e['recipes'] = []
        for r in a['recipes']:
            if r not in found: bad.append(f'{repo}: {r} has no file list in the release')
            data = json.loads(get(raw(repo, version, r)))
            e['recipes'].append({'path': f'{repo}/{r}', 'name': data['name'], 'url': raw(repo, version, r), **({'file_list': found[r]} if r in found else {}), 'ready_made': [m['name'] for m in data.get('ready_made', [])]})
    for g in a.get('garments', []):   # path is written the way an outfit names it, without .garment.json
        u = raw(repo, version, g); e.setdefault('garments', []).append({'path': f'{repo}/{g.removesuffix(".garment.json")}', 'name': json.loads(get(u))['name'], 'url': u})
    return repo, e, bad


def files(item):   # the files someone needs to open a release, straight from its Git tree, and the releases it opens with
    repo, version = item; inside = ''
    for _ in range(3): inside = ' ... on Tree{entries{name mode type object{oid ... on Blob{byteSize}' + inside + '}}}'   # folders, three deep
    d = ask('query($org:String!,$repo:String!,$tree:String!){repository(owner:$org,name:$repo){object(expression:$tree){oid' + inside + '}}}', org=ORG, repo=repo, tree=f'v{version}^{{tree}}')['repository']['object']
    def walk(entries, folder=''):
        for e in entries:
            e['path'] = folder + e['name']
            if e['type'] == 'tree':
                if 'entries' not in e['object']: sys.exit(f'Not written: {repo} has folders too deep to list, in {e["path"]}')
                yield from walk(e['object']['entries'], e['path'] + '/')
            else: yield e
    out = []
    for e in walk(d['entries']):
        f = e['path']
        if not (f == 'asset.json' or f.endswith(('.blend', '.garment.json')) or f.startswith('maps/') and f.endswith(MAPS)): continue
        if e['type'] != 'blob' or e['mode'] not in (0o100644, 0o100755): sys.exit(f'Not written: {repo}/{f} is not an ordinary file')
        out.append({'path': f, 'size': e['object']['byteSize'], 'sha': e['object']['oid']})
    opens = json.loads(get(raw(repo, version, 'asset.json'))).get('dependencies', {}).get('open', {})
    return item, {'tree': d['oid'], 'files': sorted(out, key=lambda f: f['path'])}, [(n.split('/')[1], v) for n, v in opens.items()]


def native_files(assets):   # for everything that isn't built from a recipe, whose file list is attached to its release
    todo, seen, out = {(r, e['version']) for r, e in assets.items() if not e.get('recipes')}, set(), {}
    while todo:
        seen |= todo
        with ThreadPoolExecutor(12) as p: got = list(p.map(files, sorted(todo)))
        for (r, v), e, _ in got: out.setdefault(r, {})[v] = e
        todo = {o for _, _, opens in got for o in opens} - seen
    return {r: dict(sorted(out[r].items())) for r in sorted(out)}


def make():
    with ThreadPoolExecutor(12) as p: got = list(p.map(entry, repositories().items()))
    bad = [b for _, _, x in got for b in x]
    if bad: sys.exit('Not written:\n' + '\n'.join('  - ' + b for b in bad))
    assets = {r: e for r, e, _ in sorted(got, key=lambda g: g[0]) if e}; return {'index': 1, 'assets': assets, 'native_files': native_files(assets)}


if __name__ == '__main__':
    new = make(); f = Path(__file__).with_name('index.json'); old = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {'assets': {}}
    changed = sorted(r for r in {*new['assets'], *old['assets']} if new['assets'].get(r) != old['assets'].get(r))
    if new['native_files'] != old.get('native_files'): changed = changed or ['the file lists']
    if '--check' in sys.argv: sys.exit(f'Out of date: {", ".join(changed)}' if changed else 'Up to date')
    f.write_text(json.dumps(new, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); print(len(new['assets']), 'assets,', sum(len(e.get('recipes', ())) for e in new['assets'].values()), 'recipes,', sum(len(e.get('garments', ())) for e in new['assets'].values()), 'garments,', len(changed), 'changed')
