# wt11.py N [M]: first builds of the compiler by old.* and new.*, in turns: best and middle ms; time lines of the new one
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); X='.exe' if os.name=='nt' else ''; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin')
for k in ('old','new'): shutil.copy('.github/probe/'+k+(X or '.lin'),R+'/bin/'+k+X); os.chmod(R+'/bin/'+k+X,0o755)
print(platform.platform(),os.cpu_count(),flush=True); C='compiler/nox.nox'
def run(b,args,env={}):
    shutil.rmtree(R+'/cache',ignore_errors=True)
    s=time.perf_counter(); r=subprocess.run([R+'/bin/'+b+X]+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('TIMES',b,args,r.returncode,(r.stdout+r.stderr)[-300:],flush=True)
    return t,(r.stdout+r.stderr).decode(errors='replace').replace('\r','')
tw={} if X else {'NOX_APART':'3t'}
for name,A,n in (('check',['check',C],N),('debug',['build',C,'-o','c.exe'],N),('safe',['build',C,'-O','safe','-o','c.exe'],N//2),('hello',['build','h.nox','-o','h.exe'],N)):
    if name=='hello': open(R+'/h.nox','w').write('std := import("std.nox");\nmain := proc() {\n    std.println("hi"&);\n};\n')
    T={'old':[],'new':[]}
    for i in range(n):
        for b in ('old','new') if i%2 else ('new','old'): T[b].append(run(b,A,tw)[0])
    for b in ('old','new'): v=sorted(T[b]); print('TIMES %s %s best %d middle %d ms'%(name,b,v[0],v[len(v)//2]),flush=True)
for i in range(2):
    t,o=run('new',['build',C,'-o','c.exe'],dict(tw,NOX_TIME='1')); print('TIMES line',round(t)); print('\n'.join('TIMES   '+l[:150] for l in o.split('\n') if 'time:' in l),flush=True)
