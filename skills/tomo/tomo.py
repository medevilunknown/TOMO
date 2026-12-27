"""Local catalog search and private authoring. Python 3.9+."""
import json,re,argparse
from pathlib import Path
base=Path(__file__).resolve().parent
def tokens(s):
    return set(re.findall(r'\w+',s.lower()))-set('a an for the how my to it is and i this with'.split())
def search(q,source='catalog'):
    q=tokens(q)
    def score(row):
        return sum(len(q & tokens(row[k]))*w for k,w in [('term',5),('aliases',4),('niche',3),('meaning',1)])
    rows=json.loads((base/(source+'.json')).read_text(encoding='utf8'))
    return sorted(filter(score,rows),key=score,reverse=True)[:3]
def draft(name):
    if len(name)>64 or not re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*',name):
        raise ValueError('Use lowercase letters, digits and single internal hyphens, maximum 64 characters')
    folder=base/'drafts'/name
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'SKILL.md').write_text(f"""---
name: {name}
description: Replace with the specific task and when to use this skill.
---
## Scope and exclusions
Define permitted inputs, permissions and cases to skip.
## Steps
Describe one repeatable workflow and its stop condition.
## Output
Define a concrete deliverable and quality check.
""",encoding='utf8')
    (folder/'review.md').write_text('Owner and source rights\nRequired context and permissions\nPositive cases 1 and 2\nNegative case\nExpected results and actual evidence\nPrivacy review\n',encoding='utf8')
    return str(folder)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['repos','search','draft','harnesses'])
    p.add_argument('value',nargs='?',default='')
    a=p.parse_args()
    if a.command=='search': print(json.dumps(search(a.value),indent=2))
    elif a.command=='repos': print(json.dumps(search(a.value,'repos'),indent=2))
    elif a.command=='draft': print(draft(a.value))
    else: print((base/'harnesses.json').read_text(encoding='utf8'))
