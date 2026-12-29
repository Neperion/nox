# wt7.py N: first checks and builds (an empty cache) of the compiler, a tool and hello: old and new compiler in turns
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True); BS=[os.path.abspath('bin/old.exe'),os.path.abspath('bin/new.exe')]; W={}
for b in BS:
    w=W[b]=R+'/'+os.path.basename(b)[:3]; shutil.copytree('lib',w+'/lib'); shutil.copytree('compiler',w+'/compiler'); os.makedirs(w+'/bin'); shutil.copy(b,w+'/bin/nox.exe')
    open(w+'/hello.nox','w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    println("hello"&);\n};\n')
print(platform.platform(),os.cpu_count(),flush=True)
def run(b,args,env={}):
    shutil.rmtree(W[b]+'/cache',ignore_errors=True)
    s=time.perf_counter(); r=subprocess.run([W[b]+'/bin/nox.exe']+args,cwd=W[b],env=dict(os.environ,NOX_CACHE_DIR=W[b]+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print(args,r.returncode,(r.stdout+r.stderr)[-500:],flush=True)
    return t
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
for name,A,n in (('check compiler',['check','compiler/nox.nox'],3*N),('build compiler',['build','compiler/nox.nox','-o','c.exe'],N),) or (('check compiler',['check','compiler/nox.nox'],N),('check compiler alone',['check','compiler/nox.nox'],N//2),('build compiler',['build','compiler/nox.nox','-o','c.exe'],N//2),('check hello',['check','hello.nox'],2*N),('build hello',['build','hello.nox','-o','h.exe'],2*N)):
    T={b:[] for b in BS}
    for i in range(n):
        for b in (BS if i%2 else BS[::-1]): T[b].append(run(b,A,{'NOX_APART':'0'} if 'alone' in name else {}))
    print('TIMES',name,'old',med(T[BS[0]]),'new',med(T[BS[1]]),'ms (best/middle)',flush=True)
