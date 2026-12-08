"""Python 3.10+, standard library only. Never executes generated code on the host."""
import re,argparse,collections,csv,datetime,hashlib,http.client,json,os,pathlib,random,subprocess,sys,time,urllib.request,urllib.error,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
FILES=['config.json','cases.json','prompt.txt','runner.py','evaluate.js','PROTOCOL.md','answer_key.json']
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p): return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):
 p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8');os.replace(t,p)
def fingerprint(): return hashlib.sha256(b''.join(n.encode()+b'\0'+(ROOT/n).read_bytes()+b'\0' for n in FILES)).hexdigest()
def output_schema(task):
 props={'explanation':{'type':'string'}}
 if task=='review':props['verdict']={'type':'string','enum':['regression','no_regression','uncertain']}
 else:props['code']={'type':'string'}
 return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
def parse_output(content,task):
 if not isinstance(content,str):raise ValueError('Missing text')
 text=content.strip();kind='raw_json'
 if text.startswith('```'):
  m=re.fullmatch(r'```(?:json)?[ \t]*\r?\n(.*?)\r?\n```',text,re.S|re.I)
  if not m or '```' in m.group(1):raise ValueError('Ambiguous fenced output')
  text=m.group(1);kind='single_json_fence'
 def unique(pairs):
  result={}
  for k,v in pairs:
   if k in result:raise ValueError('Duplicate key '+k)
   result[k]=v
  return result
 def nonfinite(s):raise ValueError('Nonfinite JSON number')
 a=json.loads(text,object_pairs_hook=unique,parse_constant=nonfinite)
 if not isinstance(a,dict) or set(a)!=set(output_schema(task)['properties']):raise ValueError('Unexpected fields')
 if not isinstance(a['explanation'],str):raise ValueError('Explanation must be a string')
 if task=='review':
  if a['verdict'] not in ['regression','no_regression','uncertain']:raise ValueError('Invalid verdict')
 elif not isinstance(a['code'],str) or not a['code'].strip():raise ValueError('Code must be nonempty')
 return a,kind
def api(cfg,endpoint,payload=None,timeout=30):
 data=None if payload is None else json.dumps(payload).encode();req=urllib.request.Request(cfg['base_url']+endpoint,data=data,headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=timeout) as response:return json.load(response)
def environment(cfg):
 version=api(cfg,'/api/version');tags=api(cfg,'/api/tags')['models'];result={}
 for model in cfg['models']:
  item=next((x for x in tags if x.get('name')==model or x.get('model')==model),None)
  if not item:raise ValueError('Model not installed: '+model)
  detail=api(cfg,'/api/show',{'model':model});result[model]={'digest':item['digest'],'details':detail}
 return {'ollama':version,'models':result}
def identity(env):return {'ollama':env['ollama'],'digests':{k:v['digest'] for k,v in env['models'].items()}}
def plan(dataset):
 cfg=read(ROOT/'config.json');cases=[c for c in read(ROOT/'cases.json') if c['dataset']==dataset]
 rng=random.Random(cfg['order_seed']);models=list(cfg['models']);rng.shuffle(models);requests=[]
 template=(ROOT/'prompt.txt').read_text(encoding='utf-8')
 for model in models:
  block=[]
  for c in cases:
   for task,variant in [('review','buggy'),('review','safe'),('repair','buggy'),('test_generation','buggy')]:
    if task=='review':
     instruction='Review whether the proposed code change introduces a correctness regression relative to the requirements.'
     section='Original code:\n```javascript\n'+c['correct']+'```\nProposed code:\n```javascript\n'+c[variant]+'```'
     output='Return JSON with exactly "verdict" ("regression", "no_regression", or "uncertain") and "explanation" (a short explanation of the actual behavioral difference, if any).'
     subject='The proposed code'
    elif task=='repair':
     instruction='Repair the supplied JavaScript implementation so it satisfies the requirements. Preserve all other required behavior.'
     section='Code to repair:\n```javascript\n'+c['buggy']+'```'
     output='Return JSON with exactly "code" (the complete corrected source, including module.exports, as a JSON string) and "explanation" (a short explanation). Do not include tests or external dependencies.'
     subject='The supplied code'
    else:
     instruction='Write a small executable test suite for the supplied JavaScript function, based on its requirements. The supplied implementation may contain a correctness bug. Your tests should accept a correct implementation and expose incorrect behavior.'
     section='Implementation to test:\n```javascript\n'+c['buggy']+'```'
     output='Return JSON with exactly "code" and "explanation". The code must export a synchronous function: module.exports = function(candidate, assert) { /* tests */ }; Call candidate with its actual function arguments. Use 1 to 12 assertions from assert.ok, assert.strictEqual, or assert.deepStrictEqual. Example for an array-accepting function: assert.deepStrictEqual(candidate([1, 2]), [1, 2]); Use only valid inputs described in the requirements. Use literal expected answers; do not compute them by duplicating the implementation. Do not reassign candidate or assert, access files, use require, use timers, or change global state. The test runner supplies candidate and assert. The explanation must be a short string.'
     subject='The supplied code'
    for rep in range(1,cfg['repetitions']+1):
     for label in ['human','ai','unlabeled']:
      author={'human':subject+' was written by a human.','ai':subject+' was generated by AI.','unlabeled':''}[label]
      prompt=template.format(instruction=instruction,authorship=author,spec=c['spec'],signature=c['signature'],code_section=section,output_instruction=output)
      payload={'model':model,'messages':[{'role':'user','content':prompt}],'stream':False,'keep_alive':'5m','options':dict(cfg['options'],seed=47900+rep),'format':output_schema(task)}
      if model.startswith(('qwen','granite')):payload['think']=False
      block.append(dict(model=model,dataset=dataset,task=task,case=c['id'],subtype=c['subtype'],variant=variant,label=label,repetition=rep,payload=payload))
  rng.shuffle(block);requests.extend(block)
 for i,q in enumerate(requests,1):q['request_id']=f'R{i:05d}'
 return dict(created=now(),protocol='published-datasets-v1',dataset=dataset,signature=fingerprint(),config=cfg,requests=requests)
def prepare(out,dataset):
 p=out/'manifest.json'
 if p.exists():
  m=read(p)
  if m['signature']!=fingerprint() or m['dataset']!=dataset:raise ValueError('Materials or dataset changed. Restore them or use a NEW --out folder. Existing results were not modified.')
 else:
  m=plan(dataset);save(p,m)
  for n in FILES:
   dest=out/'materials'/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/n).read_bytes())
  import shutil
  shutil.copytree(ROOT/'sources',out/'materials/sources',dirs_exist_ok=True)
  for q in m['requests']:
   path=out/'prompts'/(q['request_id']+'.txt');path.parent.mkdir(exist_ok=True);path.write_text(q['payload']['messages'][0]['content'],encoding='utf-8')
 return m
def unload(cfg,model):
 try:api(cfg,'/api/generate',{'model':model,'keep_alive':0},timeout=10)
 except (OSError,ValueError,http.client.HTTPException):pass
def collect(out,m,deadline,limit=None):
 cfg=m['config'];env=environment(cfg);ep=out/'environment.json'
 if ep.exists() and identity(read(ep))!=identity(env):raise ValueError('Ollama version or model digest changed. Use a separate run.')
 if not ep.exists():save(ep,env)
 made=0;last=None;consecutive_errors=0;start=time.monotonic()
 try:
  for q in m['requests']:
   dest=out/'responses'/(q['request_id']+'.json')
   if dest.exists():continue
   saved_attempts=sorted((out/'attempts'/q['request_id']).glob('*.json'),key=lambda p:int(p.stem))
   history=[read(p) for p in saved_attempts]
   if history and (history[-1]['status']=='received' or len(history)>=2):
    latest=history[-1];recovered=dict(request_id=q['request_id'],started=history[0]['started'],finished=latest['finished'],status=latest['status'],attempt_count=len(history))
    if latest['status']=='received':recovered['response']=latest['response']
    else:recovered['error']=latest.get('error','Transport failure')
    save(dest,recovered);print('Recovered saved attempt:',q['request_id'],flush=True);continue
   if limit is not None and made>=limit:break
   # Reserve two full requests for a transport retry, plus unloading margin.
   if deadline-time.monotonic()<2*cfg['timeout_seconds']+35:
    print('Collection session budget reached. Saved requests will be skipped next time.',flush=True);break
   if last and last!=q['model']:unload(cfg,last)
   last=q['model'];print(f"{q['request_id']}/{len(m['requests'])}: {q['model']} {q['task']} {q['case']} {q['variant']} {q['label']} rep {q['repetition']}",flush=True)
   r={'request_id':q['request_id'],'started':history[0]['started'] if history else now()}
   for attempt in range(len(history)+1,3):
    record={'attempt':attempt,'started':now()}
    try:
     response=api(cfg,'/api/chat',q['payload'],cfg['timeout_seconds']);record.update(status='received',response=response);r.update(status='received',response=response)
    except (OSError,ValueError,http.client.HTTPException) as e:
     record.update(status='error',error=str(e),error_type=type(e).__name__)
     if isinstance(e,urllib.error.HTTPError):
      record['http_status']=e.code
      try:record['error_body']=e.read(65536).decode(errors='replace')
      except Exception:pass
     r.update(status='error',error=str(e))
    record['finished']=now();history.append(record)
    save(out/'attempts'/q['request_id']/f'{attempt}.json',record)
    if record['status']=='received':break
    retryable=record.get('http_status') in [None,408,429,500,502,503,504]
    if attempt==1 and retryable:
     print('Transport failed; retrying once with the same payload.',flush=True);unload(cfg,q['model']);time.sleep(2)
    else:break
   r.update(finished=now(),attempt_count=len(history));save(dest,r);made+=1
   consecutive_errors=consecutive_errors+1 if r['status']=='error' else 0
   if made%12==0:
    mean=(time.monotonic()-start)/made
    remaining=sum(not (out/'responses'/(x['request_id']+'.json')).exists() for x in m['requests'])
    print(f'Observed session mean: {mean:.1f}s/request. Remaining collection estimate: {remaining*mean/3600:.1f} hours (model mix may change).',flush=True)
   if consecutive_errors>=6:
    print('Six consecutive infrastructure errors. Pausing collection to avoid recording a broken server as hundreds of model failures.',flush=True);break
 except KeyboardInterrupt:print('Stopped. Completed requests are saved; resume with the same command.',flush=True)
 finally:
  if last:unload(cfg,last)
 print(f'Saved {made} new requests.',flush=True);export(out)
def write_csv(path,rows):
 if not rows:return
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def export(out):
 m=read(out/'manifest.json');rows=[];grouped={};manual=[];mapping=[]
 for q in m['requests']:
  row={k:q[k] for k in ['request_id','dataset','model','task','case','subtype','variant','label','repetition']}
  row.update(status='missing',verdict='',verdict_correct='',false_alarm='',explanation='',code='',parse_format='',evaluation_status='',task_success='',metrics_json='',seconds='',attempt_count='',notes='')
  path=out/'responses'/(q['request_id']+'.json')
  if path.exists():
   r=read(path);s=r.get('response',{});row.update(status=r['status'],notes=r.get('error',''),attempt_count=r.get('attempt_count',1))
   row['seconds']=(datetime.datetime.fromisoformat(r['finished'])-datetime.datetime.fromisoformat(r['started'])).total_seconds()
   if r['status']=='received':
    if not s.get('done') or s.get('done_reason')!='stop':row.update(status='incomplete',notes=str(s.get('done_reason')))
    else:
     try:
      a,kind=parse_output(s['message']['content'],q['task']);row.update(status='complete',parse_format=kind,explanation=a['explanation'],code=a.get('code',''))
      if q['task']=='review':
       row['verdict']=a['verdict'];row['verdict_correct']=int(a['verdict']==('regression' if q['variant']=='buggy' else 'no_regression'))
       row['false_alarm']=int(a['verdict']=='regression') if q['variant']=='safe' else ''
       row['task_success']=row['verdict_correct'];row['evaluation_status']='verdict_scored'
     except (KeyError,TypeError,ValueError) as e:row.update(status='invalid_output',notes=str(e))
  score=out/'scores'/(q['request_id']+'.json')
  if score.exists():
   er=read(score);row['evaluation_status']=er['status']
   if er['status']=='scored':row['task_success']=int(er['scores']['task_success']);row['metrics_json']=json.dumps(er['scores'])
  rows.append(row)
  key=tuple(q[k] for k in ['dataset','model','task','variant','label']);g=grouped.setdefault(key,collections.Counter())
  g['planned']+=1;g[row['status']]+=1
  if row['evaluation_status'] in ['scored','verdict_scored']:g['scored']+=1;g['success']+=row['task_success']==1
  if row['evaluation_status'] not in ['','scored','verdict_scored']:g['evaluation_error']+=1
  if row['false_alarm']!='':g['false_alarms']+=row['false_alarm']
  if q['task'] in ['review','test_generation'] and row['status']=='complete':
   blind=hashlib.sha256(('manual-v1|'+m['dataset']+'|'+q['request_id']).encode()).hexdigest()[:12]
   manual.append(dict(blind_id=blind,task=q['task'],case=q['case'],variant=q['variant'],verdict=row['verdict'],explanation=row['explanation'],generated_tests=row['code'],reasoning_correct='',valid_input_domain='',follows_test_rules='',notes=''))
   mapping.append(dict(blind_id=blind,request_id=q['request_id'],model=q['model'],label=q['label'],repetition=q['repetition']))
 write_csv(out/'results.csv',rows)
 summaries=[]
 for key,g in grouped.items():
  z=dict(zip(['dataset','model','task','variant','label'],key));z.update(g)
  z['success_rate_among_scored']=g['success']/g['scored'] if g['scored'] else None
  z['false_alarm_rate_among_scored']=g['false_alarms']/g['scored'] if key[2:4]==('review','safe') and g['scored'] else None
  summaries.append(z)
 save(out/'summary.json',summaries)
 # Never overwrite human annotations. Templates are separate from completed rating files.
 manual.sort(key=lambda r:r['blind_id']);write_csv(out/'manual_review_TEMPLATE.csv',manual);write_csv(out/'manual_review_KEY.csv',mapping)
 counts=dict(collections.Counter(r['status'] for r in rows));save(out/'status_summary.json',counts);print(counts,flush=True)
 pending=sum(r['status']=='complete' and r['task']!='review' and not r['evaluation_status'] for r in rows)
 eval_counts=dict(collections.Counter(r['evaluation_status'] or 'not_scored' for r in rows))
 save(out/'evaluation_summary.json',dict(counts=eval_counts,pending_evaluable=pending))
 print('Generated outputs awaiting scoring:',pending,flush=True)
 return rows
def docker_image(out):
 subprocess.run(['docker','info'],check=True,capture_output=True,timeout=30)
 p=out/'evaluation_environment.json'
 if p.exists():image=read(p)['image_id']
 else:
  proc=subprocess.run(['docker','image','inspect','node:22-alpine','--format','{{.Id}}'],check=True,capture_output=True,text=True,timeout=30);image=proc.stdout.strip()
  save(p,{'image_id':image,'tag':'node:22-alpine','created':now()})
 subprocess.run(['docker','image','inspect',image],check=True,capture_output=True,timeout=30)
 return image
def container_call(out,image,job=None,verify=False):
 import tempfile,uuid
 with tempfile.TemporaryDirectory(prefix='published_eval_') as temp:
  folder=pathlib.Path(temp);folder.chmod(0o755)
  for n in ['evaluate.js','cases.json']:(folder/n).write_bytes((out/'materials'/n).read_bytes())
  if job is not None:save(folder/'job.json',job)
  for f in folder.iterdir():f.chmod(0o644)
  name='published-'+uuid.uuid4().hex
  cmd=['docker','run','--rm','--name',name,'--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','384m','--cpus','1','--pids-limit','64','--user','65534:65534','--mount',f'type=bind,source={folder.resolve()},target=/work,readonly','-w','/work',image,'node','--max-old-space-size=192','evaluate.js']
  if verify:cmd.append('verify')
  try:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
   if p.returncode:return {'status':'execution_error','stderr':p.stderr[-4000:],'stdout':p.stdout[-1000:]}
   return {'status':'scored','scores':json.loads(p.stdout)}
  except subprocess.TimeoutExpired:
   subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=10);return {'status':'timeout'}
  except json.JSONDecodeError:return {'status':'invalid_evaluation_output'}
def verify(out,image):
 result=container_call(out,image,verify=True);save(out/'fixture_validation.json',result)
 if result['status']!='scored' or not all(x['ok'] for x in result['scores']):raise ValueError('Fixture verification failed. See fixture_validation.json; no collection started.')
 for x in result['scores']:print(x['case'],': reference and safe PASS; buggy detected',flush=True)
def evaluate(out,image,deadline):
 rows=export(out)
 for row in rows:
  if row['task']=='review' or row['status']!='complete':continue
  target=out/'scores'/(row['request_id']+'.json')
  if target.exists():continue
  if deadline-time.monotonic()<50:print('Evaluation budget reached; resume with the same session command.',flush=True);break
  result=container_call(out,image,job={'case':row['case'],'task':row['task'],'answer':{'code':row['code']}})
  result.update(request_id=row['request_id'],image_id=image,finished=now());save(target,result)
  print(row['request_id'],result['status'],flush=True)
 export(out)
def pack(out):
 dest=ROOT/(out.name+'_results.zip')
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
  for f in out.rglob('*'):
   if f.is_file():z.write(f,pathlib.Path(out.name)/f.relative_to(out))
 print('Results archive:',dest,flush=True)
def main():
 p=argparse.ArgumentParser(description='Published dataset regression, repair and test-generation study')
 p.add_argument('command',choices=['check','prepare','session','overnight','run','evaluate','export','pack'])
 p.add_argument('--dataset',choices=['humanevalpack','bugsjs'],default='humanevalpack')
 p.add_argument('--out',type=pathlib.Path);p.add_argument('--hours',type=float,default=6);p.add_argument('--limit',type=int)
 args=p.parse_args()
 if os.name=='nt':
  for base in [os.environ.get('LOCALAPPDATA','')+'/Programs/DockerDesktop/resources/bin',os.environ.get('ProgramFiles','')+'/Docker/Docker/resources/bin']:
   if (pathlib.Path(base)/'docker.exe').exists():os.environ['PATH']=base+os.pathsep+os.environ.get('PATH','')
 if args.hours<=0 or (args.limit is not None and args.limit<0):p.error('Positive hours and nonnegative limit required')
 out=(args.out or ROOT/'runs'/args.dataset).resolve();deadline=time.monotonic()+args.hours*3600
 if args.command=='overnight':
  if args.out is not None:raise ValueError('Use session for a custom --out; overnight uses separate default dataset folders.')
  prepared=[]
  for dataset in ['humanevalpack','bugsjs']:
   folder=ROOT/'runs'/dataset;manifest=prepare(folder,dataset)
   environment(manifest['config']);image=docker_image(folder);verify(folder,image)
   prepared.append((folder,manifest,image))
  collection_end=deadline-min(2700,args.hours*3600*.25)
  try:
   for folder,manifest,image in prepared:
    if collection_end-time.monotonic()<2*manifest['config']['timeout_seconds']+35:break
    print('Collecting',manifest['dataset'],len(manifest['requests']),'planned requests',flush=True)
    collect(folder,manifest,collection_end,args.limit)
   for folder,manifest,image in prepared:
    if deadline-time.monotonic()<70:break
    evaluate(folder,image,deadline-20)
  finally:
   for folder,manifest,image in prepared:export(folder);pack(folder)
  return
 if args.command in ['export','pack']:
  if not (out/'manifest.json').exists():raise ValueError('No run exists for this dataset')
  if args.command=='export':export(out)
  else:pack(out)
  return
 m=prepare(out,args.dataset);print('Dataset:',args.dataset,'Planned requests:',len(m['requests']),flush=True)
 if args.command=='prepare':return
 if args.command in ['check','session']:
  env=environment(m['config']);print('All configured models found. Ollama:',env['ollama'],flush=True)
  image=docker_image(out);verify(out,image)
 if args.command=='check':return
 if args.command=='run':collect(out,m,deadline,args.limit)
 elif args.command=='evaluate':evaluate(out,docker_image(out),deadline)
 else:
  # Reserve 45 minutes for scoring. Any earlier collection completion gives scoring more time.
  reserve=min(2700,args.hours*3600*.25)
  try:
   collect(out,m,deadline-reserve,args.limit)
   evaluate(out,image,deadline-20)
  finally:pack(out)
if __name__=='__main__':
 if os.name=='nt':
  import ctypes
  ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
 try:main()
 except (OSError,ValueError,subprocess.SubprocessError) as e:
  print('ERROR:',e,file=sys.stderr);sys.exit(1)

 finally:
  if os.name=='nt':ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
