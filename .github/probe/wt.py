# wt.py NOX N: times of the compiler on itself, on any system: from nothing, unchanged, a body edit, a new field of a struct; debug, -O fast, check; then NOX_TIME of a body edit
import subprocess,sys,os,time,shutil,re,platform
B=os.path.abspath(sys.argv[1]); N=int(sys.argv[2]); W=os.path.abspath('../nt'); shutil.rmtree(W,ignore_errors=True); shutil.copytree('compiler',W+'/compiler'); shutil.copytree('lib',W+'/lib'); os.chdir(W)
E=dict(os.environ,NOX_CACHE_DIR=W+'/cache'); X='.exe' if os.name=='nt' else ''; k=0
def run(m,env={}):
    a=[B,'check','compiler/nox.nox'] if m=='check' else [B,'build','compiler/nox.nox','-O',m,'-o','out'+X]
    s=time.perf_counter(); r=subprocess.run(a,env=dict(E,**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('FAILED',a,r.stderr.decode()[-600:]); sys.exit(1)
    return t,r.stderr.decode()
def edit(f,pat,add):
    global k; k+=1; s=open(f,encoding='utf-8',newline='').read(); i=s.index(pat); j=s.index('\n',i)+1; open(f,'w',encoding='utf-8',newline='').write(s[:j]+add%k+s[j:])
body=lambda: edit('compiler/check_stmt.nox','\nChecker.stmt := proc','    _ = %d;\n')
field=lambda: edit('compiler/ir.nox','\nInst := struct {','    zz%d: u8 = 0,\n')
def pat1(f,p):  # (the pattern starts with a line break: skip it)
    pass
_e=edit
def edit(f,pat,add):
    global k; k+=1; s=open(f,encoding='utf-8',newline='').read(); i=s.index(pat)+1; j=s.index('\n',i)+1; open(f,'w',encoding='utf-8',newline='').write(s[:j]+add%k+s[j:])
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
print(platform.platform(),os.cpu_count(),'cpus; ms, least/median')
if len(sys.argv)>3:       # (where the time goes)
    for m in ('debug','fast'):
        for i in range(2):
            shutil.rmtree(W+'/cache',ignore_errors=True); t,o=run(m,{'NOX_TIME':'1','NOX_REUSE_REPORT':'1'}); print(m,'nothing',int(t)); print(o.strip().replace('\r','')[:3000],flush=True)
        for i in range(2): field(); t,o=run(m,{'NOX_TIME':'1','NOX_REUSE_REPORT':'1'}); print(m,'field',int(t)); print(o.strip().replace('\r','')[:3000],flush=True)
    sys.exit()
for m in ('debug','fast','check'):
    c=[]
    for i in range(2): shutil.rmtree(W+'/cache',ignore_errors=True); c.append(run(m)[0])
    u=[run(m)[0] for i in range(N)]; b=[]
    for i in range(N+1): body(); b.append(run(m)[0])
    f=[]
    for i in range(3): field(); f.append(run(m)[0])
    print(m,'nothing',med(c),'unchanged',med(u),'body',med(b[1:]),'field',med(f),flush=True)
    body(); print(run(m,{'NOX_TIME':'1'})[1].strip().replace('\n','\n   '),flush=True)
