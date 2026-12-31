# tku.py REPO N MODE BIN [LEAST us] (env MAIN, DIRS, CWD, FILE, HEAD_, WORK, PAUSE, QUIET; the compiler is copied beside the copied lib):  builds of the compiler after a small edit by a compiler with ticks (ins.py): the middle us spent from each tick to the next, those of LEAST us or more, in order
import sys,os,shutil,subprocess,time,collections
repo,N,mode,b=os.path.abspath(sys.argv[1]),int(sys.argv[2]),sys.argv[3],os.path.abspath(sys.argv[4]); least=float(sys.argv[5]) if len(sys.argv)>5 else 300
W=os.path.abspath(os.environ.get('WORK','tkw')); F,H=os.environ.get('FILE','compiler/text.nox'),os.environ.get('HEAD_','lossy := proc'); d=W+'/t'; shutil.rmtree(W,ignore_errors=True); os.makedirs(d)
for x in os.environ.get('DIRS','compiler lib').split(): shutil.copytree(f'{repo}/{x}',f'{d}/{x}')
o=open(f'{repo}/{F}',newline='').read(); p=o.index('\n'+H); j=o.index('{\n',p)+2 if '{\n' in o[p:p+400] else o.index('{\r\n',p)+3; MAIN=os.environ.get('MAIN','compiler/nox.nox'); C=d+'/'+os.environ.get('CWD','.'); os.makedirs(d+'/bin'); B=d+'/bin/'+os.path.basename(b); shutil.copy(b,B); time.sleep(2.5); runs=[]; alls=[]; parts=collections.OrderedDict()
for i in range(N+3):
    open(f'{d}/{F}','w',newline='').write(o if i==0 else o[:j]+f'    odd_one: u32 = {"1"*(1+i%7)}; _ = odd_one;\n'+o[j:])
    time.sleep(float(os.environ.get('PAUSE','0'))); s=time.perf_counter(); r=subprocess.run([B]+(['check',MAIN] if mode=='check' else ['build',MAIN,'-O',mode,'-o','x.exe']),cwd=C,env=dict(os.environ,NOX_CACHE_DIR=d+'/cc',NOX_TICKS='1'),capture_output=True); e=(time.perf_counter()-s)*1e6
    if r.returncode: print(r.stderr[-600:]); sys.exit(1)
    if i>2: alls.append(e); E=r.stderr.decode(errors='replace').split('\n'); [parts.setdefault(l.split()[1],[]).append([int(x) for x in l.split()[2:]]) for l in E if l.startswith('part ')]; runs.append([(l.split()[1],int(l.split()[2]),int(l.split()[3])) for l in E if l.startswith('tick ')])
mid=lambda v: sorted(v)[len(v)//2]
names=dict(l.rstrip('\n').split('\t',1) for l in open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[4])),'names.txt'),encoding='utf-8')) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(sys.argv[4])),'names.txt')) else {}
got=collections.OrderedDict(); flt={}
for r in runs:
    seen=collections.Counter()
    r=[('made',0,0)]+r
    for (n,t,x),(m,u,y) in zip(r,r[1:]): seen[n]+=1; got.setdefault((n,seen[n]),[]).append(u-t); flt.setdefault((n,seen[n]),[]).append(y-x)
print(MAIN,mode,'ALL',int(mid(alls)),'us; from being made to the last tick',int(mid([r[-1][1] for r in runs]))); at=0; small=0
for (n,k),v in got.items():
    x=mid(v) if len(v)*2>len(runs) else 0
    if x>=least: print('%8d %6d  %-26s %s'%(x,mid(flt[(n,k)]),n+('#%d'%k if k>1 else ''),names.get(n,'')))
    else: small+=x
print('%8d  in smaller ones'%small)

for n,v in parts.items():
    w=[mid([x[i] for x in v]) for i in range(4)]
    if w[0]>=least/4: print('   part %8d whole %8d own %6d calls %6d faults  %s %s'%(*w,n,names.get(n,'')))
