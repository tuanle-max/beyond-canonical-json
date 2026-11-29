import hashlib,json,zipfile,sys,base64,datetime,decimal
from collections import Counter
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def tree(ls):
 if not ls:return H(b'\x02\x00'),[]
 if len(ls)==1:return ls[0],[]
 k=1<<((len(ls)-1).bit_length()-1); a,x=tree(ls[:k]); b,y=tree(ls[k:]); p='01'+a+b; d=H(bytes.fromhex(p)); return d,[(a,b,p,d)]+x+y
def checktree(ls,nodes,root,key):
 r,ns=tree(ls); assert r==root; assert Counter(ns)==Counter((n['left'],n['right'],n[key],n['digest']) for n in nodes); return len(ns)
def main(path):
 assert H(Path(path).read_bytes())=='c2d612348a21b88fdec587a32c424836cf834e20c4e3a5112fa9ac28054347c8'
 z=zipfile.ZipFile(path); assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
 p='evidence/V19_P03/results/P03/'; q='evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/'; r='evidence/V20_R5B/BCJ_V20_CORRECTIVE_R5B_FINAL_HANDOVER/'
 read=lambda n:json.loads(z.read(n)); rows=lambda n:[json.loads(l) for l in z.read(n).splitlines() if l.strip()]
 katpath='evidence/V19_P03/results/P02/COMMITMENT_V3_KAT.P03FINAL.jsonl'; vs=rows(katpath); assert len(vs)==len({v['case_id'] for v in vs})==10
 out={'reference_kat':[],'batch':{},'membership':{}}
 for v in vs:
  pre=['0003'+v['semantic_profile_digest']+v['construction_digest']+c for c in v['canonical_bytes_hex']]; ls=[H(bytes.fromhex(x)) for x in pre]; assert pre==v['leaf_preimages'] and ls==v['leaf_digests']; nn=checktree(ls,v['internal_nodes'],v['recursive_root'],'preimage'); assert v['stack_root']==v['recursive_root']; out['reference_kat'].append({'case':v['case_id'],'leaves':len(ls),'nodes':nn,'root':v['recursive_root']})
 def expected(a):
  ids=[]; ls=[]; rej=[]; abst=[]
  for rec in a['records']:
   i=rec['record_id']; raw=base64.b64decode(rec['raw_b64'],validate=True)
   if not raw:rej.append(i);continue
   d=json.loads(raw)
   if 'junk' in d:rej.append(i);continue
   if 'currency' not in d:abst.append(i);continue
   assert set(d)=={'event_id','timestamp','amount','currency','scale','beneficiary_code'} and d['currency']=='USD' and d['scale']==2
   t=datetime.datetime.fromisoformat(d['timestamp']); ms=(t-datetime.datetime(1970,1,1,tzinfo=datetime.timezone.utc))//datetime.timedelta(milliseconds=1)
   c=json.dumps(dict(bc=d['beneficiary_code'],cur=d['currency'],eid=d['event_id'],minor=int(decimal.Decimal(d['amount'])*100),ref=None,t=ms),sort_keys=True,separators=(',',':')).encode(); ids.append(i);ls.append(H(bytes.fromhex('0003'+a['pid_sem']+a['construction_digest'])+c))
  return ids,ls,rej,abst
 def verify(a,b):
  assert a['batch_id']==b['batch_id'] and a['pid_sem']==b['semantic_profile_digest'] and a['construction_digest']==b['construction_digest']; ids,ls,rej,abst=expected(a); deficit=Counter(a.get('expected_ids',[]))-Counter(x['record_id'] for x in a['records']);
  if deficit:
   assert b['status']=='BATCH_FAILED' and b['root'] is None and Counter(b['missing_required'])==deficit and not b['leaf_digests']; return {'case':a['batch_id'],'status':b['status'],'leaves':0,'nodes':0}
  assert b['status']=='OK' and (b['admitted'] or [])==ids and (b['rejected'] or [])==rej and (b['abstained'] or [])==abst and b['leaf_digests']==ls and b['leaf_count']==len(ls); nn=checktree(ls,b['internal_nodes'],b['root'],'preimage_hex'); return {'case':a['batch_id'],'status':b['status'],'leaves':len(ls),'nodes':nn}
 for eng in ['PY','GO','V24_GO','V24_PY']:
  bs=rows(r+'E4_'+eng+'_RAW.jsonl') if eng in ('PY','GO') else [read(n) for n in z.namelist() if n.startswith(q+('go/out_batch_' if eng=='V24_GO' else 'python/batch_'))]; assert len(bs)==len({b['batch_id'] for b in bs})==18
  out['batch'][eng]=[]
  for b in bs:
   a=read(p+'e4_batch_'+b['batch_id']+'.json'); out['batch'][eng].append(verify(a,b))
  out['membership'][eng]=[]
  for n in z.namelist():
   if n.startswith(p+'r3b_') and n.endswith('.json') and not n.endswith(('_py.json','_go.json')):
    a=read(n); name=n.split('/')[-1][:-5]; b=read(q+'go/out_'+name+'.json') if eng=='V24_GO' else read(q+'python/mem_'+name+'.json') if eng=='V24_PY' else read(r+name+'.'+eng.lower()+'.out'); out['membership'][eng].append(verify(a,b))
  assert len(out['membership'][eng])==5
 return out
if __name__=='__main__':
 out=main(sys.argv[1]); Path(sys.argv[2]).write_text(json.dumps(out,indent=2)); print({k:(len(v),sum(x['leaves'] for x in v),sum(x['nodes'] for x in v)) for k,v in out['batch'].items()});print('KAT',len(out['reference_kat']),sum(x['leaves'] for x in out['reference_kat']),sum(x['nodes'] for x in out['reference_kat']));print('membership',out['membership'])
