"""Write pm-web/manifest.json listing the app-code files (not the bundled libraries) with SHA-256 hashes.
Usage: python3 mkmanifest.py <version> ["release notes"]"""
import hashlib, json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
import re as _re
_w = ROOT + '/js/workspace.js'; _s = open(_w).read(); _n = _re.sub(r"const APP_VER='[^']*';", "const APP_VER='%s';" % sys.argv[1], _s, count=1)
assert "const APP_VER='%s';" % sys.argv[1] in _n
open(_w, 'w').write(_n)
ver = sys.argv[1]; notes = sys.argv[2] if len(sys.argv) > 2 else ''
files = ['index.html', 'config.json'] + sorted('img/' + f for f in os.listdir(ROOT + '/img') if f.startswith('icon-') and f.endswith('.png')) + sorted('js/' + f for f in os.listdir(ROOT + '/js') if f.endswith('.js'))
man = {'app': 'PlanMark', 'version': ver, 'minShell': '1.0.0', 'notes': notes,
       'files': {f: hashlib.sha256(open(os.path.join(ROOT, f), 'rb').read()).hexdigest() for f in files}}
open(ROOT + '/manifest.json', 'w').write(json.dumps(man, indent=1))
print(json.dumps({k: v for k, v in man.items() if k != 'files'}), len(man['files']), 'files')
