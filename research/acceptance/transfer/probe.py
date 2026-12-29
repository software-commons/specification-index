import json,sys,hashlib,collections,datetime,pathlib
from commons_engine import Engine
P=pathlib.Path
read=lambda p:json.loads(P(p).read_bytes())
h=lambda b:hashlib.sha256(b).hexdigest()
cat=read('knowledge/catalog.json')['entities']
ix={next(iter(v.values()))[0]['binding']['id'][2:].rsplit('-',1)[0]:k for k,v in cat.items()}
obs=read('knowledge/coverage.json')
lead=[read(p) for p in P('registry/candidates').glob('*.json')]
assert collections.Counter(l['disposition'] for l in lead)==obs['dispositions']
assert {l['entity'] for l in lead if l['disposition']=='admitted'}==set(cat)
ch=read('research/challenge.json')
assert len(ch['cells'])==27 and sum(bool(x['members']) for x in ch['cells'])==14
assert sorted(i for x in ch['cells'] for i in x['members'])==sorted(a['observation'] for a in obs['reconciled'])
for a in obs['reconciled']:
 b=ch['events'][a['observation']]
 assert a['entity'] in cat and all(a[k]==b[k] for k in ['date','action'])
claims=read('knowledge/claims.json')
assert len(claims)==875 and sum(len(a['dependencies']) for a in claims)==878
assert {a['claim']['revalidation']['due'] for a in claims}=={a['revalidation']['due'] for a in read('knowledge/sources.json').values()}=={'2027-03-29T00:00:00Z'}
bound={v['binding']['id']:v['binding']['sha256'] for rec in cat.values() for vals in rec.values() for v in vals}
assert len(bound)==875
for a in claims:
 c=a['claim']
 assert bound[c['id']]==h((json.dumps(c,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode())
print('inventory and binding checks passed')
e,_=Engine.open_product('knowledge',sha256='26a01b066f384514927f432d4aad50985203db44237fe4d49f2e347a3eaa993c')
checks=collections.Counter()
def run(op,**kw):
 x=e.run(op,**kw)
 assert x['status'] in ['unqualified','unresolved']
 checks[op]+=1
 return x['value']
def links(op,key,want):
 got=run(op,id=ix[key])
 assert sorted(v['link']['id'] for v in got)==sorted(ix[i] for i in want),(op,key,got,want)
day=lambda d:datetime.date.fromisoformat(d).toordinal()
for op,rows in read(P(__file__).parent/'expect.json').items():
 for k,v in rows.items():
  if op=='effective':
   for n in (-1,0,1): assert run(op,id=ix[k],day=day(v)+n)==('effective' if n>=0 else 'not-yet-effective')
  elif op=='resolve':
   issuer,designation,edition=k.split('/')
   assert run(op,issuer=issuer,designation=designation,edition=edition,part='',published='')['matched']==[ix[v]]
  else:links(op,k,v)
eid={i:(b,t,d) for i,(b,t,d) in read(P(__file__).parent/'eid.json').items() if d[0]<'2026' and (d[0]>='2017' or t!='Rejected')}
assert {'eid'+i for i in eid}=={i for i in ix if i.startswith('eid')}
for b in ('4627','7159','8259'):
 key='rfc'+b
 rows={'eid'+i:(t,d) for i,(z,t,d) in eid.items() if z==b}
 for i in rows:links('targets',i,[key])
 links('reports',key,rows)
 assert sorted(run('assemble',id=ix[key]))==sorted(ix[i] for i,(t,d) in rows.items() if t=='Verified')
 for at in sorted({day(z)+n for t,d in rows.values() for z in d for n in (-1,0,1)}):
  a=run('verified-on',base=ix[key],day=at)
  assert not a['unresolved'] and a['matched']==sorted(ix[i] for i,(t,d) in rows.items() if t=='Verified' and day(d[-1])<=at)
 for edition in ('4627','7159','8259'):assert run('verify',id=ix[key],purpose='identity',edition=edition)==(b==edition)
assert run('compare',left=ix['rfc7158'],right=ix['rfc7159'])['published']==dict(left='2014-03-02',right='2014-03-03',equal=False)
assert run('status',id=ix['http7230'],day=day('2022-06-06'))=='Partial replacement'
print('independent checks',json.dumps(checks))
print('artifact hashes',json.dumps({str(p):h(p.read_bytes()) for p in sorted(P('knowledge').rglob('*')) if p.is_file()}))


