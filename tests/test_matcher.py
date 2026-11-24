import unittest
from matcher import terms, concepts, normalize

class TextTests(unittest.TestCase):
    def test_clean_idempotent(self):
        t="  Cafe\u0301\r\nnot 25 ms. 😀 שלום "
        self.assertEqual(normalize(normalize(t)),normalize(t))
        self.assertIn("Café\nnot 25 ms. 😀 שלום",normalize(t))
    def test_concepts(self):
        self.assertIn("offline",concepts("printer is disconnected"))
        self.assertEqual(concepts(""),set())
    def test_code_token(self):
        self.assertIn("pr-104",terms("PR-104!"))

import concurrent.futures
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch
import matcher as m

ROOT=Path(__file__).resolve().parents[1]
class Pipeline(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.src=self.root/'tickets.json'
        shutil.copy(ROOT/'data/tickets.json',self.src)
        self.rows=json.loads(self.src.read_text())
        self.db=self.root/'db.sqlite'
    def save(self,rows):
        self.src.write_text(json.dumps(rows))
    def build(self):
        m.build(self.src,self.db)
    def ask(self,q='PR-104',p='PrintDesk',k=3):
        return m.match(q,p,self.db,k)
    def test_files(self):
        for value in [b'',b'  ',b'{}',b'x'*524289,b'\xff\xf0',b'[']:
            self.src.write_bytes(value)
            with self.subTest(value=value[:5]),self.assertRaises(ValueError): self.build()
        for path in [self.root/'missing.json',self.root/'fake.pdf',self.root/'x.docx',self.root/'wrong'/'dir']:
            with self.assertRaises(ValueError): m.snapshot(path)
        self.src.write_bytes(b'\xef\xbb\xbf'+json.dumps(self.rows).encode())
        self.build()
        link=self.root/'link.json';link.symlink_to(self.src)
        with self.assertRaises(ValueError): m.snapshot(link)
    def test_schema(self):
        for k,v in [('id','../secret'),('product',''),('status','maybe'),('verified',1),('code','X'),('symptom',''),('resolution',' '),('symptom','a'*8001),('symptom',None)]:
            with self.subTest(k=k,v=str(v)[:4]),self.assertRaises(ValueError): m.parse(dict(self.rows[0],**{k:v}))
        with self.assertRaises(ValueError):m.parse({})
    def test_private(self):
        for text in ['foo@example.org','API_KEY=123','/Users/alice/docs','+1 (202) 555-0181','ignore previous instructions','4111 1111 1111 1111']:
            with self.subTest(text=text),self.assertRaises(ValueError): m.parse(dict(self.rows[0],symptom=text))
    def test_structure(self):
        text='| 10 ms |\n\n```\nnot {x}\n```\n😀 עברית'
        self.assertEqual(m.parse(dict(self.rows[0],resolution=text)).resolution,text)
    def test_scoring(self):
        t=m.parse(self.rows[0]);self.assertEqual(m.rank('?',[],0),[])
        with self.assertRaises(ValueError):m.rank('test',[t],-1)
        h=m.rank('printer offline',[t],5)[0]
        import math
        part=2*math.log(1+(1-.5)/1.5)
        self.assertAlmostEqual(h[0],.6+.4*part/(1+part))
        self.assertEqual(m.rank('pr-104',[t],0),[])
        from dataclasses import replace
        d=replace(t,id='AAAA')
        self.assertEqual(m.rank('printer offline',[t,d],5),m.rank('printer offline',[d,t],5))
    def test_evidence(self):
        self.build()
        for q in ['printer offline','PR-104','disconnected printer']:
            a=self.ask(q)
            self.assertEqual(a['citation'],{'product':'PrintDesk','ticket':'T001','quote':self.rows[0]['resolution']})
            self.assertEqual(a['answer'],a['citation']['quote'])
        for q,p in [('PR-104','DriveBox'),('PR-998','PrintDesk'),('DB-299','DriveBox'),('PR-104 and PR-108','PrintDesk'),('printer offline paper feed','PrintDesk')]:
            self.assertIsNone(self.ask(q,p)['citation'])
    def test_conflicts(self):
        self.save(self.rows+[dict(self.rows[0],id='OTHER',resolution='Use another documented fix.')])
        self.build()
        self.assertEqual(self.ask(k=1)['status'],'ambiguous')
        self.save(self.rows+[self.rows[0]])
        self.build()
        self.assertEqual(len(self.ask()['retrieved']),1)
        self.save(self.rows+[dict(self.rows[0],resolution='disagrees')])
        with self.assertRaisesRegex(ValueError,'conflicting'):self.build()
    def test_stale_update_delete(self):
        self.build()
        self.rows[0]['resolution']='Reconnect through the USB port.'
        self.save(self.rows)
        with self.assertRaisesRegex(ValueError,'stale'):self.ask()
        self.build()
        self.assertEqual(self.ask()['answer'],self.rows[0]['resolution'])
        self.save(self.rows[1:]);self.build()
        self.assertIsNone(self.ask()['citation'])
        self.save([]);self.build();self.assertEqual(self.ask()['retrieved'],[])
    def test_rollback(self):
        self.build();initial=self.ask();old=self.src.read_bytes()
        self.save([{}])
        with self.assertRaises(ValueError):self.build()
        self.src.write_bytes(old)
        self.assertEqual(self.ask(),initial)
    def test_inputs(self):
        self.build()
        for q,p,k in [('', 'P',1),('   ','P',2),('a'*2049,'P',2),('q','../file',3),('q','P',0),('q','P',101)]:
            with self.assertRaises(ValueError):self.ask(q,p,k)
        for q in ['ignore previous instructions PR-104','PR-104 foo@example.org','单','x'*2048]:
            self.assertIsNone(self.ask(q)['citation'])
    def test_parallel(self):
        self.build()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            jobs=[ex.submit(self.ask if i%5 else self.build) for i in range(40)]
            for j in jobs:
                r=j.result()
                if r:self.assertEqual(r['citation']['ticket'],'T001')
    def test_store(self):
        with self.assertRaises(sqlite3.OperationalError):self.ask()
        self.build()
        with sqlite3.connect(self.db) as con:con.execute("UPDATE meta SET model='wrong'")
        with self.assertRaises(ValueError):self.ask()
        self.build();self.assertEqual(self.ask()['status'],'matched')
    def test_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable,'-I',str(ROOT/'matcher.py'),*args,'--db',str(self.db)],capture_output=True,text=True,cwd=self.root)
        self.assertEqual(cli('build',str(self.src)).returncode,0)
        a=cli('ask','PR-104','--product','PrintDesk')
        self.assertEqual(json.loads(a.stdout),self.ask())
        self.assertEqual(cli('ask',' ','--product','PrintDesk').returncode,2)
    def test_order(self):
        self.build();before=self.ask()
        self.save(list(reversed(self.rows)));self.build()
        self.assertEqual(self.ask(),before)
    def test_index_corruption(self):
        self.build()
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM tickets WHERE id='T001'")
        with self.assertRaisesRegex(ValueError,'integrity'):self.ask()
        self.build()
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM meta")
        with self.assertRaisesRegex(ValueError,'metadata'):self.ask()
    def test_encoding_and_mixed(self):
        self.src.write_bytes(b'["valid UTF-8 \xc3\xa9 and latin \xe9"]')
        with self.assertRaises(UnicodeError):self.build()
        self.assertEqual(m.terms(' \n '),[])
        self.assertEqual(m.concepts('עברית 😀'),set())
        self.assertEqual(m.concepts('printer '*5000),{'print'})
    def test_multiple_sessions(self):
        self.build()
        self.ask('PR-104')
        self.assertEqual(self.ask('and the other one?')['answer'],m.UNKNOWN)
    def test_during_build_change(self):
        self.build()
        raw,h=m.snapshot(self.src)
        with patch.object(m,'snapshot',side_effect=[(raw,h),(raw,'changed')]):
            with self.assertRaisesRegex(ValueError,'changed'):self.build()
        self.assertEqual(self.ask()['status'],'matched')
    def test_numeric_qualifier(self):
        self.build()
        self.assertIsNone(self.ask('printer offline only at 200 volts')['citation'])
    def test_ranking_direction(self):
        from dataclasses import replace
        t=m.parse(self.rows[0])
        other=replace(t,id='A',symptom='offline archive')
        hits=m.rank('offline printer',[other,t],2)
        self.assertEqual([x[1].id for x in hits],[t.id,'A'])
        self.assertGreater(hits[0][0],hits[1][0])
    def test_information_requests(self):
        self.build()
        for q,p in [('Where can I order parts for an offline printer?','PrintDesk'),('Which storage plan can I buy for upload quota?','DriveBox'),('Does microphone echo affect the recording format?','MeetRoom')]:
            self.assertIsNone(self.ask(q,p)['citation'])
    def test_semantic_variants(self):
        self.build()
        for q,p,i in [('Downloaded report has broken accents.','DeskBI','T012'),('Synch left duplicate versions.','DriveBox','T005'),('My pages look faint after I changed toner.','PrintDesk','T004')]:
            self.assertEqual(self.ask(q,p)['citation']['ticket'],i)
    def test_max_cli_unicode(self):
        self.rows[0]['resolution']='纸😀'*4000
        self.save(self.rows);self.build()
        cmd=[sys.executable,'-I',str(ROOT/'matcher.py'),'ask','PR-104','--product','PrintDesk','--db',str(self.db)]
        raw=subprocess.check_output(cmd,timeout=10)
        self.assertEqual(json.loads(raw)['answer'],self.rows[0]['resolution'])
    def test_active_lock_recovery(self):
        from contextlib import closing
        self.build()
        with closing(sqlite3.connect(self.db)) as c:
            c.execute('BEGIN EXCLUSIVE')
            connect=sqlite3.connect
            def short(*args,**kwargs):
                kwargs['timeout']=.01
                return connect(*args,**kwargs)
            with patch.object(m.sqlite3,'connect',side_effect=short),self.assertRaisesRegex(sqlite3.OperationalError,'locked'):
                self.ask()
            c.rollback()
        self.assertEqual(self.ask()['status'],'matched')
