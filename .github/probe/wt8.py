# wt8.py N: first builds of the compiler: the time line (NOX_TIME) and the middle times; the same on Windows and Linux
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); X='.exe' if os.name=='nt' else ''; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin'); B=R+'/bin/nox'+X; shutil.copy('bin/new'+(X or '.lin'),B); os.chmod(B,0o755)
print(platform.platform(),os.cpu_count(),flush=True)
def run(args,env={},keep=False):
    if not keep: shutil.rmtree(R+'/cache',ignore_errors=True)
    s=time.perf_counter(); r=subprocess.run([B]+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    o=(r.stdout+r.stderr).decode(errors='replace')
    if r.returncode: print(args,r.returncode,o[-500:],flush=True)
    return t,o
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
C='compiler/nox.nox'
for name,A in (('check',['check',C]),('debug',['build',C,'-o','c.exe']),('safe',['build',C,'-O','safe','-o','c.exe']),('fast',['build',C,'-O','fast','-o','c.exe'])):
    n=N if name in('check','debug') else N//2
    for m in ('','0') if name in('check','debug') else ('',):
        T=[run(A,{'NOX_APART':m} if m else {})[0] for i in range(n)]
        print('TIMES',name,'one process' if m else 'copies/twins',med(T),flush=True)
    for i in range(2):
        t,o=run(A,{'NOX_TIME':'1'}); print('TIMES line of',name,round(t)); print('\n'.join('TIMES   '+l[:150] for l in o.replace('\r','').split('\n') if 'time:' in l),flush=True)
