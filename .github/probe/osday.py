# osday.py PROJECT BIN SEED STEPS: a day's work on a project on any system (spec.json, uses.json beside this file): random edits, mistakes, mended ones,
# earlier texts, and the commands in between; the times per command, and the slowest. env BASE: the folder with nox/, media/, ui/, gpu/; WORK: where to work
import subprocess,sys,os,random,shutil,re,time,json
P,B,seed,N=sys.argv[1],os.path.abspath(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); HERE=os.path.dirname(os.path.abspath(__file__)); BASE=os.path.abspath(os.environ['BASE']); WORK=os.path.abspath(os.environ['WORK'])
S=json.load(open(HERE+'/spec.json'))[P]; OS={'win32':'x86_64-windows','darwin':'aarch64-macos'}.get(sys.platform,'x86_64-linux'); X='.exe' if sys.platform=='win32' else ''
W=WORK+'/'+P; shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
for d in ([P] if P=='nox' else ['media','gpu','ui']): shutil.copytree(BASE+'/'+d,W+'/'+d,ignore=shutil.ignore_patterns('.git','nox-*','bin','site','devlog','*.png','*.wav','*.mp3','.github'))
D=W+'/'+P; os.makedirs(D+'/o'); os.makedirs(D+'/bin',exist_ok=True)
N0=BASE+'/nox/bin'; os.makedirs(N0,exist_ok=True); shutil.copy(B,(D+'/bin' if P=='nox' else N0)+'/nox'+X); B=(D+'/bin' if P=='nox' else N0)+'/nox'+X
ENV=dict(os.environ,NOX_CACHE_DIR=W+'/c',NOX_REUSE_REPORT='1',NOX_CACHE_SIZE='1500'); R=random.Random(seed); progs,tests=S['programs'],S['tests']
def cmd(c,p):
    o='o/'+p.replace('/','_'); return {'check':['check',p],'debug':['build',p,'-o',o+'.d'+X],'safe':['build',p,'-O','safe','-o',o+'.s'+X],'fast':['build',p,'-O','fast','-o',o+'.f'+X],'run':['run',p,'--','version'],'test':['test',p]}[c]
def go(c,p):
    s=time.perf_counter(); r=subprocess.run([B]+cmd(c,p),cwd=D,env=ENV,capture_output=True,timeout=300); t=(time.perf_counter()-s)*1000; e=r.stderr.decode(errors='replace')
    g=lambda q: (re.search(q,e) or [None,'-'])[1]
    return t,r.returncode,'lowered %s taken %s unchecked %s'%(g(r'(\d+) lowered'),g(r'units: (\d+) taken'),g(r"weren't checked: (\d+ of \d+)")),e
rd=lambda f: open(f,encoding='utf-8',newline='').read()
files=[f for f in ((W+'/'+q) if P!='nox' else D+'/'+q for q in json.load(open(HERE+'/uses.json'))[P+' '+OS]) if os.path.exists(f)]; T={f:rd(f) for f in files}; now=dict(T); past=[dict(now)]; n=0; broken=None; L=[]
def put(new):
    for f in files:
        if new[f]!=now[f]: open(f,'w',encoding='utf-8',newline='').write(new[f]); now[f]=new[f]
heads=lambda t:[m.end() for m in re.finditer(r'(?m)^\w[\w.]* := proc.*\{\n',t)]
sizes=[0 if '/lib/' in f and R.random()<.9 else len(T[f]) for f in files]
def edit():
    global n,broken
    n+=1; new=dict(now)
    if broken and R.random()<.7: new[broken[0]]=broken[1]; k='mended '+os.path.basename(broken[0]); broken=None; put(new); return k
    f=R.choices(files,sizes)[0]; h=heads(new[f])
    if not h: return edit()
    i=R.choice(h); t=new[f]; name=re.search(r'(\S+) := proc[^\n]*\n$',t[:i])[1]; q=R.random()
    if q<.4: new[f]=t[:i]+'    // e%d\n'%n+t[i:]; k='comment'
    elif q<.6: new[f]=t[:i]+'    x%d: i32 = %d;\n    _ = x%d;\n'%(n,n,n)+t[i:]; k='statement'
    elif q<.7: new[f]=t[:i]+'    _ = n%d(3);\n'%n+t[i:]+'\nn%d := proc(k: i32) -> i32 {\n    return k * %d;\n};\n'%(n,n); k='new procedure'
    elif q<.75: new[f]='// top %d\n'%n+t; k='line at the top'
    elif q<.9 and not broken: broken=(f,t); new[f]=t[:i]+R.choice(['    _ = nosuch%d;\n','    y%d: i32 = "a"&;\n','    y%d := ;\n'])%n+t[i:]; k='mistake'
    elif q<.97 and not broken: new=dict(R.choice(past)); k='an earlier text'
    else: k='nothing'
    put(new); return k+' '+os.path.basename(f)+' '+name
def step(c,p,k):
    t,rc,w,e=go(c,p); L.append((c,k,'broken' if broken else '',t,rc,w,p)); return t,rc,w,e
CM=(os.environ.get('CMDS') or ('check,check,debug,debug,safe,run' if P=='nox' else 'check,check,debug,debug,safe,test')).split(',')
for p in progs+tests:
    for c in (['test'] if p in tests else [c for c in dict.fromkeys(CM) if c!='test']):
        t,rc,w,e=step(c,p,'first'); print('TIMES %s %-6s %-24s first %5d ms exit %d %s %s'%(P,c,p,t,rc,w,'' if rc==0 else re.sub(r'\s+',' ',e[-200:])),flush=True)
cur=progs[0]
for s in range(N):
    k=edit()
    if R.random()<.15: cur=R.choice(progs)
    for c in R.sample(CM,R.choice([1,1,2])): step(c,cur if c!='test' else R.choice(tests),k)
    if not broken: past=(past+[dict(now)])[-5:]
for c in dict.fromkeys(x[0] for x in L):
    ts=sorted(x[3] for x in L if x[0]==c and x[1]!='first'); m=ts[len(ts)//2] if ts else 0
    print('TIMES %s == %s: %d times, least %d, middle %d ms, nine tenths %d, most %d'%(P,c,len(ts),ts[0] if ts else 0,m,ts[len(ts)*9//10] if ts else 0,ts[-1] if ts else 0))
    for i,x in sorted(enumerate(L),key=lambda e:-e[1][3])[:60]:
        if x[0]==c and x[1]!='first' and x[3]>1.8*m: print('TIMES %s    %5d ms #%d %s %s %s exit %d %s'%(P,x[3],i,x[6],x[1],x[2],x[4],x[5]))
shutil.rmtree(W,ignore_errors=True)
