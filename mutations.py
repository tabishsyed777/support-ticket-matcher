"""Run targeted mutants in independent temporary workspaces."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
changes=[
 ('include unverified','and t.verified','and True'),
 ('mix products','WHERE product=? ORDER BY id','WHERE product=? OR 1 ORDER BY id'),
 ('ignore conflicts',"if alternatives: status='ambiguous'","if False: status='ambiguous'"),
 ('invert ranking','(-h[0],h[1].id)','(h[0],h[1].id)'),
 ('ignore numeric condition','if numbers:', 'if False:'),
 ('ignore stale input','snapshot(Path(src))[1]!=digest','False'),
 ('accept mismatched code','if codes and codes!={t.code}: continue','if False: continue'),
 ('change semantic weight','score=0.6*semantic','score=0.1*semantic')]
src=(ROOT/'matcher.py').read_text();rows=[]
for name,old,new in [('control','',''),*changes]:
    with TemporaryDirectory() as tmp:
        target=Path(tmp)
        shutil.copy(ROOT/'rag_language.py',target/'rag_language.py')
        for directory in ('tests','data'):
            shutil.copytree(ROOT/directory,target/directory,ignore=shutil.ignore_patterns('__pycache__'))
        if old and src.count(old)!=1:raise ValueError(name)
        (target/'matcher.py').write_text(src.replace(old,new,1) if old else src)
        p=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=target,text=True,capture_output=True,timeout=30)
        evidence=[line for line in p.stderr.splitlines() if line.startswith(('FAIL:','ERROR:'))]
        if name=='control' and p.returncode: raise RuntimeError(p.stderr)
        rows.append(dict(name=name,status=('killed' if p.returncode and evidence else 'survived') if old else 'clean',evidence=evidence))
(ROOT/'qa/mutations.json').write_text(json.dumps(rows,indent=2))
print([(r['name'],r['status']) for r in rows])
sys.exit(any(r['status']=='survived' for r in rows))
