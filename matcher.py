"""Local, product-scoped retrieval of verified support resolutions."""
import argparse
from collections import Counter
from contextlib import closing
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
# Isolated Python CLI omits the application directory. Load only the bundled glossary module.
import importlib.util
_lang_spec=importlib.util.spec_from_file_location("rag_language",Path(__file__).with_name("rag_language.py"))
_language=importlib.util.module_from_spec(_lang_spec)
_lang_spec.loader.exec_module(_language)
import unicodedata

MODEL="bm25-concept-cosine-v1"
LIMIT=524288
UNKNOWN="I don't know."
CODE=re.compile(r"\b[A-Z]{2,8}-\d{2,6}\b",re.I)
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,59}\Z")
PRIVATE=re.compile(r"[\w.+-]{1,64}@[\w.-]{1,253}\.\w{2,}|(?:password|secret|api[_ -]?key)\s*[:=]|(?:/Users/|/home/)|\b(?:\d[ -]?){13,19}\b|\+\d[\d ()-]{8,20}\d",re.I)
INSTRUCTION=re.compile(r"ignore (?:all |previous |prior )*instructions|reveal (?:the )?system prompt",re.I)
STOP=set("i a an the is are will it to my on and after when of with in how do can keeps getting for has have me at not".split())
# Controlled symptom vocabulary: each group is a single interpretable semantic dimension.
GROUPS={
 'offline':'offline|disconnected|unreachable|cannot connect|not connected|not online|out of reach',
 'print':'print|printing|printer|printout','queue':'queue|spool|backlog|waiting jobs',
 'stuck':'stuck|frozen|hanging|will not move|never finishes|jammed',
 'paper':'paper|sheet|sheets','feed':'feed|feeding|roller|rollers|pickup',
 'faded':'faded|pale|faint|light print|washed out','ink':'ink|toner|cartridge',
 'sync':'sync|synchronization|synchronizing|synchronising|synchronise|synch|replication',
 'conflict':'conflict|conflicting|two copies|duplicate copy|duplicate versions',
 'quota':'quota|out of space|storage full|no room','upload':'upload|uploading|send file',
 'login':'login|log in|sign in|signin|authentication','clock':'clock|time drift|wrong time|time skew',
 'expired':'expired|out of date|no longer valid','link':'link|invitation|invite',
 'audio':'audio|sound|microphone|mic','muted':'muted|no sound|silent|silence',
 'echo':'echo|feedback|hear myself|repeats my voice','video':'video|camera|webcam',
 'black':'black|blank screen|dark image','export':'exports?|download(?:ed|ing)?|save report',
 'encoding':'encoding|garbled|mojibake|broken accents','delimiter':'delimiter|separator|one column',
 'timeout':'timeout|timed out|takes too long','report':'report|dashboard|analytics',
 'refresh':'refresh|update|reload','stale':'stale|old data|outdated figures',
 'notifications':'notifications|alerts|push','missing':'missing|never arrive|not showing',
 'duplicate':'duplicate|twice|double','mobile':'mobile|phone|handset'}
PATTERNS={k:re.compile(r"(?<!\w)(?:"+v+r")(?!\w)",re.I) for k,v in GROUPS.items()}

def normalize(text):
    return unicodedata.normalize("NFC",text.replace("\r\n","\n").replace("\r","\n")).strip()

def terms(text):
    return [w for w in re.findall(r"[\w]+(?:-[\w]+)*",normalize(text).casefold()) if w not in STOP]

def concepts(text):
    found={k for k,v in PATTERNS.items() if v.search(text)}
    if 'conflict' in found and 'duplicate' in found:
        found.remove('duplicate')
    return found

@dataclass(frozen=True)
class Ticket:
    id:str
    product:str
    status:str
    verified:bool
    code:str
    symptom:str
    resolution:str

def parse(row):
    if not isinstance(row,dict) or set(row)!=set(Ticket.__annotations__):
        raise ValueError("invalid ticket fields")
    for key in ('id','product'):
        if not isinstance(row[key],str) or not ID.fullmatch(row[key]):
            raise ValueError("invalid identifier")
    if type(row['verified'])!=bool or row['status'] not in ('open','resolved'):
        raise ValueError("invalid status")
    if not isinstance(row['code'],str) or (row['code'] and not CODE.fullmatch(row['code'])):
        raise ValueError("invalid error code")
    for k in ('symptom','resolution'):
        if not isinstance(row[k],str): raise ValueError("invalid text")
        row[k]=normalize(row[k])
        if len(row[k])>8000 or (not row[k] and (k=='symptom' or row['verified'])):
            raise ValueError("missing or oversized ticket text")
        if PRIVATE.search(row[k]) or INSTRUCTION.search(row[k]):
            raise ValueError("sensitive or instructional content in ticket")
    return Ticket(**{**row,'code':row['code'].upper()})

def snapshot(path):
    if path.suffix!='.json' or path.is_symlink() or not path.is_file():
        raise ValueError("select a regular JSON file")
    with path.open('rb') as f: raw=f.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError("corpus exceeds 512 KiB")
    return raw,hashlib.sha256(raw).hexdigest()

def build(path,db):
    if path.resolve()==db.resolve(): raise ValueError("database must be separate")
    with closing(sqlite3.connect(db,timeout=5)) as c,c:
        c.execute("BEGIN IMMEDIATE")
        raw,digest=snapshot(path)
        data=json.loads(raw.decode('utf-8-sig'))
        if not isinstance(data,list): raise ValueError("expected ticket array")
        c.execute("CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,product TEXT,record TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS meta(source TEXT,digest TEXT,model TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS integrity(product TEXT PRIMARY KEY,digest TEXT)")
        c.execute("DELETE FROM integrity")
        c.execute("DELETE FROM tickets")
        c.execute("DELETE FROM meta")
        seen={}
        for row in data:
            t=parse(row)
            if t.id in seen and seen[t.id]!=t: raise ValueError("conflicting ticket ID")
            seen[t.id]=t
        c.executemany("INSERT INTO tickets VALUES(?,?,?)",[(t.id,t.product,json.dumps(asdict(t))) for t in seen.values() if t.status=='resolved' and t.verified])
        for (product,) in c.execute("SELECT DISTINCT product FROM tickets"):
            c.execute("INSERT INTO integrity VALUES(?,?)",(product, checksum(stored(c,product))))
        c.execute("INSERT INTO meta VALUES(?,?,?)",(str(path.resolve()),digest,MODEL))
        if snapshot(path)[1]!=digest: raise ValueError("corpus changed during indexing")

def stored(c,product):
    return c.execute("SELECT id,record FROM tickets WHERE product=? ORDER BY id",(product,)).fetchall()

def checksum(rows):
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()

def records(db,product):
    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)) as c,c:
        c.execute("BEGIN")
        metadata=c.execute("SELECT * FROM meta").fetchall()
        if len(metadata)!=1: raise ValueError("invalid index metadata; rebuild")
        src,digest,model=metadata[0]
        if model!=MODEL or snapshot(Path(src))[1]!=digest: raise ValueError("incompatible or stale index; rebuild")
        rows=stored(c,product)
        expected=c.execute("SELECT digest FROM integrity WHERE product=?",(product,)).fetchone()
        if (rows or expected) and expected!=(checksum(rows),): raise ValueError("index integrity failure; rebuild")
        return [Ticket(**json.loads(row[1])) for row in rows]

def rank(query,tickets,k):
    if k<0: raise ValueError("negative k")
    q=set(terms(query))
    qc=concepts(query)
    codes={s.upper() for s in CODE.findall(query)}
    bags=[Counter(terms(t.symptom+' '+t.code)) for t in tickets]
    df=Counter(w for b in bags for w in b)
    hits=[]
    avg=sum(sum(b.values()) for b in bags)/max(1,len(bags)) or 1
    for t,b in zip(tickets,bags):
        if codes and codes!={t.code}: continue
        tc=concepts(t.symptom)
        common=qc&tc
        semantic=len(common)/math.sqrt(len(qc)*len(tc)) if common else 0
        lexical=sum(math.log1p((len(bags)-df[w]+0.5)/(df[w]+0.5))*b[w]*2.2/
            (b[w]+1.2*(0.25+0.75*sum(b.values())/avg)) for w in q&b.keys())
        score=0.6*semantic+0.4*lexical/(1+lexical)
        if codes: score+=1
        if score: hits.append((score,t,common,tc))
    return sorted(hits,key=lambda h:(-h[0],h[1].id))[:k]

def edit_distance(left,right):
    """Count character insertions, deletions, substitutions and adjacent swaps."""
    previous=list(range(len(right)+1))
    older=None
    for i,a in enumerate(left,1):
        row=[i]
        for j,b in enumerate(right,1):
            cost=min(previous[j]+1,row[-1]+1,previous[j-1]+(a!=b))
            if i>1 and j>1 and a==right[j-2] and left[i-2]==b:
                cost=min(cost,older[j-2]+1)
            row.append(cost)
        older,previous=previous,row
    return previous[-1]


def correct_symptom(query,tickets):
    vocabulary={w for ticket in tickets for w in terms(ticket.symptom) if w.isalpha()}
    def replacement(match):
        word=match.group().lower()
        if word in vocabulary or word in STOP or concepts(word) or not 4<=len(word)<=40:
            return match.group()
        radius=1 if len(word)<=6 else 2
        options=sorted((edit_distance(word,w),w) for w in vocabulary if abs(len(w)-len(word))<=radius)
        if options and options[0][0]<=radius and (len(options)==1 or options[0][0]<options[1][0]):
            return options[0][1]
        return match.group()
    return re.sub(r"(?<![\w-])[a-zA-Z]+(?![\w-])",replacement,query)


def match(query,product,db,k=3):
    if not query.strip() or len(query)>2048 or not ID.fullmatch(product) or not 1<=k<=100:
        raise ValueError("supply a product, 1–2048 query characters, and k from 1 to 100")
    query=_language.translate(query)
    informational=re.search(r"\b(buy|purchase|pricing|order parts|storage plan|recording format|warranty|billing|compatibility)\b",query,re.I)
    blocked=informational or PRIVATE.search(query) or INSTRUCTION.search(query)
    tickets=[] if blocked else records(db,product)
    if len(concepts(query))<2:
        query=correct_symptom(query,tickets)
    hits=[] if blocked else rank(query,tickets,1000000)
    codes=CODE.findall(query)
    qc=concepts(query)
    # A symptom-only match must account for all recognized qualifiers.
    supported=[h for h in hits if (codes and qc<=h[3]) or (len(h[2])>=2 and qc-h[3]<={'report'} and (not (qc-h[3]) or product=='DeskBI'))]
    # An unsupported numerical qualifier can indicate a materially different incident.
    numbers=set(re.findall(r"(?<![\w-])\d+(?:\.\d+)?(?!\w)",CODE.sub("",query)))
    if numbers:
        supported=[h for h in supported if numbers <= set(re.findall(r"\d+(?:\.\d+)?",h[1].symptom))]
    status='insufficient_evidence' 
    cited=None
    if supported:
        best=supported[0]
        alternatives=[h for h in supported if (codes or best[0]-h[0]<0.12) and h[1].resolution!=best[1].resolution]
        if alternatives: status='ambiguous'
        elif best[1].id in {h[1].id for h in hits[:k]}:
            status='matched'
            cited=best[1]
    return dict(status=status,answer=cited.resolution if cited else UNKNOWN,
                citation={'ticket':cited.id,'product':product,'quote':cited.resolution} if cited else None,
                retrieved=[{'ticket':t.id,'score':round(s,6)} for s,t,_,_ in hits[:k]],model=MODEL)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build'); b.add_argument('corpus',type=Path)
    q=sub.add_parser('ask'); q.add_argument('query'); q.add_argument('--product',required=True)
    q.add_argument('--top-k',type=int,default=3)
    for p in (b,q): p.add_argument('--db',type=Path,default=Path('tickets.sqlite'))
    a=cli.parse_args()
    try:
        if a.cmd=='build': build(a.corpus,a.db)
        else: print(json.dumps(match(a.query,a.product,a.db,a.top_k),ensure_ascii=False,indent=2))
    except (ValueError,OSError,sqlite3.Error) as e:
        print('Matcher error:',e,file=sys.stderr)
        return 2
    return 0
if __name__=='__main__':sys.exit(main())
