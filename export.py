import base64
from pathlib import Path
import json
base=Path('skills/tomo')
s=Path('page.tpl').read_text(encoding='utf8')
s=s.replace("COVER_DATA",base64.b64encode(Path("assets/tomo.jpg").read_bytes()).decode())
s=s.replace("AVATAR_DATA",base64.b64encode(Path("assets/tomo.jpg").read_bytes()).decode()).replace("SETUPS_ICON",Path("assets/icons/setups.svg").read_text()).replace("HARNESS_ICON",Path("assets/icons/harnesses.svg").read_text())
for key,file in [('ROWS','catalog'),('PLAYS','harnesses')]:
    data=json.loads((base/(file+'.json')).read_text(encoding='utf8'))
    s=s.replace('='+key,'='+json.dumps(data).replace('<',r'\u003c'),1)
Path('Explorer.html').write_text(s,encoding='utf8')
