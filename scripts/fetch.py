"""fetch.py: free CC0 assets from Poly Haven (polyhaven.com, no account, no attribution needed) into ~/.realcast/assets.
  ./py fetch.py search kitchen            list models, HDRIs and textures whose names or tags match
  ./py fetch.py hdri studio_small_09      an HDRI (real light and background), 2k .hdr
  ./py fetch.py clouds x                  an 8k cloud map for rc.Globe (CC BY 4.0: credit Solar System Scope)
  ./py fetch.py model wooden_table_02     a scanned model (glTF with its textures, real size in metres)
  ./py fetch.py texture brick_wall_001    a PBR texture set (diffuse, normal, roughness), 2k
  ./py fetch.py earth july                the Earth for rc.Globe: NASA Blue Marble (public domain), 16384 px, about 15 MB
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
    if cmd == 'earth':
        month = {'july': ('july', '200407'), 'december': ('december', '200412')}.get(slug, ('july', '200407'))
        out = os.path.join(BASE, 'earth'); raw = os.path.join(out, f'{month[0]}.jpg'); fin = os.path.join(out, f'earth16k-{month[0]}.jpg')
        dl(f'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/{month[0]}/world.topo.bathy.{month[1]}.3x21600x10800.jpg', raw)
        if not os.path.exists(fin):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-vf', 'scale=16384:8192:flags=lanczos,eq=saturation=1.3:contrast=1.06', '-q:v', '2', fin], check=True)
        print(fin); return
    if cmd == 'clouds':          # 8k cloud cover for rc.Globe(clouds=...). Solar System Scope, CC BY 4.0: credit it
        fin = os.path.join(BASE, 'earth', '8k_earth_clouds.jpg')
        if not os.path.exists(fin): dl('https://www.solarsystemscope.com/textures/download/8k_earth_clouds.jpg', fin)
        print(fin); print('credit in the description: Cloud texture by Solar System Scope (CC BY 4.0)'); return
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
