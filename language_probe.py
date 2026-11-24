"""Small diagnostic of misspellings, slang and code-switching on the frozen build."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from matcher import build,match
root=Path(__file__).resolve().parent
cases=[('typo','prnter disconnected','PrintDesk','T001'),('typo','mic echho','MeetRoom','T010'),
       ('slang','my mic went silent lol','MeetRoom','T009'),('slang','printer went offline rn','PrintDesk','T001'),
       ('mixed','mera printer offline hai','PrintDesk','T001'),('mixed','फोन alerts नहीं आते','Pulse','T016')]
rows=[]
with TemporaryDirectory() as tmp:
    db=Path(tmp)/'db';build(root/'data/tickets.json',db)
    for category,q,p,expected in cases:
        a=match(q,p,db)
        rows.append(dict(category=category,query=q,product=p,expected=expected,actual=a['citation'],passed=bool(a['citation'] and a['citation']['ticket']==expected)))
(root/'qa/language.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
print(sum(x['passed'] for x in rows),'/',len(rows))
