# wt13.py N BIN..: first builds of the compiler by each of BIN in turns: best and middle ms; then what told.exe says of its waits
import subprocess,sys,os,time,shutil,platform,re
N=int(sys.argv[1]); B=sys.argv[2:]; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin')
for k in B+['told']: shutil.copy('.github/probe/'+k+'.exe',R+'/bin/'+k+'.exe')
print(platform.platform(),os.cpu_count(),flush=True); C='compiler/nox.nox'
def run(b,args,env={}):
    shutil.rmtree(R+'/cache',ignore_errors=True)
    s=time.perf_counter(); r=subprocess.run([R+'/bin/'+b+'.exe']+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('TIMES',b,args,r.returncode,(r.stdout+r.stderr)[-300:],flush=True)
    return t,(r.stdout+r.stderr).decode(errors='replace').replace('\r','')
for name,A,n in (('debug',['build',C,'-o','c.exe'],N),('check',['check',C],N),('safe',['build',C,'-O','safe','-o','c.exe'],N//3)):
    T={b:[] for b in B}
    for i in range(n):
        for b in B[i%len(B):]+B[:i%len(B)]: T[b].append(run(b,A)[0])
    for b in B: v=sorted(T[b]); print('TIMES %s %s best %d middle %d ms'%(name,b,v[0],v[len(v)//2]),flush=True)
for i in range(4):
    t,o=run('told',['build',C,'-o','c.exe'] if i<3 else ['check',C],{'NOX_TIME':'1'}); print('TIMES line',round(t)); L=o.split('\n')
    w=[int(m) for m in re.findall(r'written (\d+) tenths',o)]; g=[(int(a),int(b)) for a,b in re.findall(r'named (\d+), refused (\d+)',o)]
    print('TIMES   entries',len(w),'written sum',sum(w),'most',max(w or [0]),'named sum',sum(a for a,b in g),'most',max([a for a,b in g] or [0]),'refused',max([b for a,b in g] or [0]),flush=True)
    print('\n'.join('TIMES   '+l[:150] for l in L if 'time:' in l and 'entry' not in l),flush=True)
