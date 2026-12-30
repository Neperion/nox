# firsts.py BASE BIN: the first check, debug and safe build of the compiler: walls with and without copies, and each step's time (NOX_TIME)
import subprocess,sys,os,time,shutil,re
B=os.path.abspath(sys.argv[1]); E=os.path.abspath(sys.argv[2]); win=os.name=='nt'; W=('C:\\t\\fi' if win else os.path.expanduser('~/t/fi')); shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'/bin')
for d in ('compiler','lib'): shutil.copytree(B+'/nox/'+d,W+'/'+d)
N=os.path.join(W,'bin','nox.exe' if win else 'nox'); shutil.copy(E,N); os.chmod(N,0o755); mid=lambda v: sorted(v)[len(v)//2]
def go(cmd,env):
    shutil.rmtree(W+'/c',ignore_errors=True); time.sleep(.3)
    s=time.perf_counter(); r=subprocess.run([N]+cmd,cwd=W,env=dict(os.environ,NOX_CACHE_DIR=W+'/c',**env),capture_output=True); return (time.perf_counter()-s)*1000,r.stderr.decode(errors='replace')
print('TIMES cpus',os.cpu_count()); out='a.exe' if win else 'a'
subprocess.run([N,'version'],cwd=W)
for name,cmd in (('check',['check','compiler/nox.nox']),('debug',['build','compiler/nox.nox','-o',out]),('safe',['build','-O','safe','compiler/nox.nox','-o',out])):
    for how,env in (('as it is',{}),('no copies',{'NOX_APART':'0'}),('no cache',{'NOX_CACHE':'off'}),('one thread, no copies',{'NOX_APART':'0','NOX_NATIVE_THREADS':'1','NOX_CHECK_THREADS':'1'})):
        t=[go(cmd,env)[0] for k in range(int(os.environ.get("K","3")) if name!='safe' else 2)]; print('TIMES %s %-22s %s'%(name,how,' '.join('%.0f'%x for x in t))); sys.stdout.flush()
    for how,env in (('as it is',{}),('no copies',{'NOX_APART':'0'})):
        t,e=go(cmd,dict(env,NOX_TIME='1')); print('TIMES %s steps, %s: wall %.0f'%(name,how,t))
        for m in re.finditer(r'time: (.*?) (\d+) us',e):
            if int(m[2])>=8000: print('TIMES   %-60s %7.1f'%(m[1][:60],int(m[2])/1000))
        sys.stdout.flush()
