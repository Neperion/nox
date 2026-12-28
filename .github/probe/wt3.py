# wt3.py BIN: where the time of builds from nothing goes on Windows
import subprocess,sys,os,time,shutil,platform
B=os.path.abspath(sys.argv[1]); R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True); X='.exe' if os.name=='nt' else ''
W=R+'/w'; shutil.copytree('compiler',W+'/compiler'); shutil.copytree('lib',W+'/lib')
os.makedirs(R+'/h'); open(R+'/h/hello.nox','w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    println("hello"&);\n};\n')
def run(w,a,env={},cache=True):
    e=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env)
    if not cache: shutil.rmtree(R+'/cache',ignore_errors=True)
    s=time.perf_counter(); r=subprocess.run([B]+a,cwd=w,env=e,capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('FAILED',a,r.stderr.decode()[-600:]); sys.exit(1)
    return t,r.stderr.decode()
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
print(platform.platform(),os.cpu_count(),'cpus; ms, least/median',flush=True)
print('TIMES version',med([run(W,['--version'])[0] for _ in range(15)]))
C=[('compiler check',W,['check','compiler/nox.nox']),('compiler debug',W,['build','compiler/nox.nox','-O','debug','-o','out'+X]),('compiler fast',W,['build','compiler/nox.nox','-O','fast','-o','out'+X]),('hello check',R+'/h',['check','hello.nox']),('hello debug',R+'/h',['build','hello.nox','-O','debug','-o','out'+X]),('hello fast',R+'/h',['build','hello.nox','-O','fast','-o','out'+X])]
for n,w,a in C:
    if n.endswith('check'): continue
    for r in range(2 if 'compiler' in n else 3):
        t,o=run(w,a,{'NOX_TIME':'1'},cache=False); print(n,int(t)); print(o.strip().replace('\r','')[:4000],flush=True)
    f=w+('/compiler/check_stmt.nox' if 'compiler' in n else '/hello.nox')
    for r in range(3):
        open(f,'a').write('// x\n'); t,o=run(w,a,{'NOX_TIME':'1'}); print(n,'edit',int(t)); print(o.strip().replace('\r','')[:4000],flush=True)
