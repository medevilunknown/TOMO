import sys,json,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent/'skills/tomo'))
import tomo
rows=json.loads((tomo.base/'catalog.json').read_text())
assert len(rows)==len(set(r['term'] for r in rows))==65
assert all('[brief]' in r['prompt'] and r['reference'].startswith('https://') for r in rows)
assert len(json.loads((tomo.base/'harnesses.json').read_text()))==8
for q,t in [('hits feel weak','Combat game feel'),('flaky tests','Test suite triage'),('10x performance','Runtime profiling'),('macbook m2','MacBook Air M2 coding'),('legacy code','Version-aware coding'),('mend syntax','Emerging language support'),('feet sliding','Foot planting'),('pair phisal','Foot planting'),('background stretches','Dolly zoom'),('plastic face','Skin microtexture'),('supabase rls','Pre-release review'),('button bounce','Spring interaction'),('hf datasets','Dataset discovery'),('agent harness','Agent harness')]:
    assert tomo.search(q)[0]['term']==t,q
assert not tomo.search('xyz999')
with tempfile.TemporaryDirectory() as d:
    tomo.base=Path(d)
    assert (Path(tomo.draft('shot-review'))/'SKILL.md').exists()
    for n in ['shot-review','../outside','a--b']:
        try: tomo.draft(n)
        except (FileExistsError,ValueError): continue
        raise AssertionError(n)
print('Catalog, routing, no-match and draft checks passed')
tomo.base=Path(__file__).parent/'skills/tomo'
repos=json.loads((tomo.base/'repos.json').read_text())
assert len(repos)==len(set(r['reference'] for r in repos))
assert tomo.search('3D browser','repos')[0]['term']=='mrdoob/three.js'
assert all(r['reference'] in Path('README.md').read_text() for r in repos)
