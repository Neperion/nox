# wt2.py N BIN..: compilers in turns on the compiler itself: a new field of a struct, a body edit, from nothing (least/median ms); then NOX_TIME of each
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); BS=[os.path.abspath(b) for b in sys.argv[2:]]; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True); X='.exe' if os.name=='nt' else ''; k=0
W={}
for b in BS:
    w=W[b]=R+'/'+os.path.basename(b).split('.')[0]; shutil.copytree('compiler',w+'/compiler'); shutil.copytree('lib',w+'/lib')
def run(b,m,env={}):
    a=[b,'check','compiler/nox.nox'] if m=='check' else [b,'build','compiler/nox.nox','-O',m,'-o','out'+X]
    s=time.perf_counter(); r=subprocess.run(a,cwd=W[b],env=dict(os.environ,NOX_CACHE_DIR=W[b]+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('FAILED',a,r.stderr.decode()[-600:]); sys.exit(1)
    return t,r.stderr.decode()
def edit(b,f,pat,add):
    global k; k+=1; f=W[b]+'/'+f; s=open(f,encoding='utf-8',newline='').read(); i=s.index(pat)+1; j=s.index('\n',i)+1; open(f,'w',encoding='utf-8',newline='').write(s[:j]+add%k+s[j:])
body=lambda b: edit(b,'compiler/check_stmt.nox','\nChecker.stmt := proc','    _ = %d;\n')
field=lambda b: edit(b,'compiler/ir.nox','\nInst := struct {','    zz%d: u8 = 0,\n')
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
print(platform.platform(),os.cpu_count(),'cpus; ms, least/median',flush=True)
for m in ('debug','fast'):
    T={(b,w):[] for b in BS for w in 'nbf'}
    for i in range(3):
        for b in BS: shutil.rmtree(W[b]+'/cache',ignore_errors=True); T[b,'n'].append(run(b,m)[0])
    for i in range(N):
        for b in BS: body(b); T[b,'b'].append(run(b,m)[0])
    for i in range(N):
        for b in BS: field(b); T[b,'f'].append(run(b,m)[0])
    for b in BS: print('TIMES',m,os.path.basename(b),'nothing',med(T[b,'n']),'body',med(T[b,'b'][1:]),'field',med(T[b,'f'][1:]),flush=True)
    for b in BS:
        for w,f in (('body',body),('field',field)): f(b); t,o=run(b,m,{'NOX_TIME':'1'}); print(m,os.path.basename(b),w,int(t)); print(o.strip().replace('\r','')[:3000],flush=True)
