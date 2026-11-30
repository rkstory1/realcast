"""fetch.py: free CC0 assets from Poly Haven (polyhaven.com, no account, no attribution needed) into ~/.realcast/assets.
  ./py fetch.py search kitchen            list models, HDRIs and textures whose names or tags match
  ./py fetch.py hdri studio_small_09      an HDRI (real light and background), 2k .hdr
  ./py fetch.py model wooden_table_02     a scanned model (glTF with its textures, real size in metres)
  ./py fetch.py texture brick_wall_001    a PBR texture set (diffuse, normal, roughness), 2k
Rule from the reference build: if a real version of a thing exists, download it; never model it by hand."""
import json, os, sys, urllib.request
API = 'https://api.polyhaven.com'
BASE = os.path.expanduser('~/.realcast/assets')
UA = {'User-Agent': 'realcast-skill'}

import subprocess
def get(url):   # curl, so a Python without certificates still works
    return json.loads(subprocess.run(['curl', '-sfL', '-A', UA['User-Agent'], url], capture_output=True, check=True).stdout)

def dl(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path): return
    subprocess.run(['curl', '-sfL', '--retry', '3', '-A', UA['User-Agent'], '-o', path, url], check=True)

def main():
    if len(sys.argv) < 3: print(__doc__); return
    cmd, slug = sys.argv[1], sys.argv[2]; res = sys.argv[3] if len(sys.argv) > 3 else '2k'
    if cmd == 'search':
        for kind in ('models', 'hdris', 'textures'):
            items = get(f'{API}/assets?type={kind}')
            hits = [k for k, v in items.items() if slug in k or any(slug in t for t in v.get('tags', []) + v.get('categories', []))]
            print(f'{kind}: ' + (', '.join(sorted(hits)[:40]) or '-'))
        return
    kind = {'hdri': 'hdris', 'model': 'models', 'texture': 'textures'}[cmd]
    files = get(f'{API}/files/{slug}')
    out = os.path.join(BASE, kind, slug)
    if kind == 'hdris':
        f = files['hdri'][res]['hdr']; dl(f['url'], os.path.join(out, f'{slug}_{res}.hdr'))
    elif kind == 'models':
        g = files['gltf'][res]['gltf']; dl(g['url'], os.path.join(out, os.path.basename(g['url'])))
        for rel, inc in g.get('include', {}).items(): dl(inc['url'], os.path.join(out, rel))
    else:
        for m in ('Diffuse', 'nor_gl', 'Rough', 'Displacement'):
            if m in files and res in files[m]:
                f = files[m][res].get('jpg') or files[m][res].get('png'); dl(f['url'], os.path.join(out, os.path.basename(f['url'])))
    print(out)

main()
