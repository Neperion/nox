# wt12.py N: first debug builds of the compiler by new.*: its time lines about keeping, whole times, with virus protection on and off
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); X='.exe' if os.name=='nt' else ''; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin')
shutil.copy('.github/probe/new'+(X or '.lin'),R+'/bin/new'+X); os.chmod(R+'/bin/new'+X,0o755)
print(platform.platform(),os.cpu_count(),flush=True); C='compiler/nox.nox'
def run(b,args,env={}):
    shutil.rmtree(R+'/cache',ignore_errors=True)
    s=time.perf_counter(); r=subprocess.run([R+'/bin/'+b+X]+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('TIMES',b,args,r.returncode,(r.stdout+r.stderr)[-300:],flush=True)
    return t,(r.stdout+r.stderr).decode(errors='replace').replace('\r','')
tw={} if X else {'NOX_APART':'3t'}
def go(what):
    for i in range(N):
        t,o=run('new',['build',C,'-o','c.exe'],dict(tw,NOX_TIME='1')); print('TIMES',what,'line',round(t)); print('\n'.join('TIMES   '+l[:150] for l in o.split('\n') if 'keeping' in l and '186' not in l and len(l)<90 or 'time: ' in l and '(' not in l[:12]),flush=True)
go('as it is')
if X:
    subprocess.run(['powershell','-c','Set-MpPreference -DisableRealtimeMonitoring $true'])
    go('without virus protection')
