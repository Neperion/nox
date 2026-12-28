# wt5.py: what file operations cost on Windows, and hello world's steps
import subprocess,os,time,shutil
X='.exe'; B=os.path.abspath('bin/new.exe'); R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True); os.makedirs(R)
print(subprocess.run([os.path.abspath('bin/probe.exe'),os.path.abspath('lib/std')],capture_output=True).stdout.decode())
med=lambda v: '%.1f/%.1f'%(min(v),sorted(v)[len(v)//2])
def t(a,n=15,**k):
    v=[]
    for _ in range(n): s=time.perf_counter(); subprocess.run(a,capture_output=True,**k); v.append((time.perf_counter()-s)*1000)
    return med(v)
print('COSTS starting: version',t([B,'--version']),'cmd',t(['cmd','/c','exit']),'gcc -dumpversion',t(['gcc','-dumpversion']),'probe',flush=True)
f=R+'/hello.nox'; open(f,'w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    println("hello"&);\n};\n')
def run(m,env={}):
    e=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env); s=time.perf_counter(); r=subprocess.run([B,'build','hello.nox','-O',m,'-o','out'+X],cwd=R,env=e,capture_output=True); return (time.perf_counter()-s)*1000,r.stderr.decode()
for m in ('debug','fast'):
    for w in ('nothing','edit','same'):
        for i in range(4):
            if w=='nothing': shutil.rmtree(R+'/cache',ignore_errors=True)
            if w=='edit': open(f,'a').write('// x\n')
            ms,o=run(m,{'NOX_TIME':'1'} if i else {})
        print('STEPS',m,w,'%.1f'%ms); print(o.replace('\r','')[:2500],flush=True)
