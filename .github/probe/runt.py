# runt.py BASE BIN: each step's time (NOX_TIME of a compiler with more marks) after an edit, middle of several; and small facts of the system
import subprocess,sys,os,time,shutil,re
B=os.path.abspath(sys.argv[1]); E=os.path.abspath(sys.argv[2]); win=os.name=='nt'; W=('C:\\t\\rt' if win else os.path.expanduser('~/t/rt')); shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'/bin')
for d in ('compiler','lib'): shutil.copytree(B+'/nox/'+d,W+'/'+d)
N=os.path.join(W,'bin','nox.exe' if win else 'nox'); shutil.copy(E,N); os.chmod(N,0o755)
f=W+'/compiler/check_stmt.nox'; old=open(f,encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2; mid=lambda v: sorted(v)[len(v)//2]
def go(cmd,env):
    s=time.perf_counter(); r=subprocess.run([N]+cmd,cwd=W,env=dict(os.environ,NOX_CACHE_DIR=W+'/c',**env),capture_output=True); return (time.perf_counter()-s)*1000,r.stderr.decode(errors='replace')
for name,cmd in (('check',['check','compiler/nox.nox']),('debug',['build','compiler/nox.nox','-o','a.exe' if win else 'a'])):
    R={}; O=[]; wall=[]; plain=[]
    for k in range(27):
        K=k+(100 if name=='debug' else 0); open(f,'w',encoding='utf-8',newline='').write(old[:j]+'    // %s\n    if %d == %d { return null; }\n'%('x'*(K%60+1),K,K+1)+old[j:]); time.sleep(.02)
        t,e=go(cmd,{'NOX_TIME':'1'} if k%3 else {})
        if k<3: continue
        if k%3==0: plain.append(t); continue
        seen={}; total=0; wall.append(t)
        for m in re.finditer(r'time: (.*?) (\d+) us',e):
            if m[1].startswith('  (') or m[1].startswith('(') : continue
            n=m[1].strip(); seen[n]=seen.get(n,0)+1; n=n+('' if seen[n]==1 else ' #%d'%seen[n]); total+=int(m[2])
            if n not in R: R[n]=[]; O.append(n)
            R[n].append(int(m[2]))
        R.setdefault('OUTSIDE',[]).append(t*1000-total)
    print('TIMES %s wall %.1f (without marks %.1f), outside the marks %.1f'%(name,mid(wall),mid(plain),mid(R['OUTSIDE'])/1000))
    for n in O: print('TIMES   %-34s %6.1f'%(n,mid(R[n])/1000))
    sys.stdout.flush()
r=[]
for k in range(9): r.append(go(['version'],{})[0])
print('TIMES version %.1f'%mid(r))
