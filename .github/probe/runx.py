# runx.py BASE BIN..: an edit, a build and the first start of the program, with several compilers in turns, on each disk
import subprocess,sys,os,time,shutil
B=os.path.abspath(sys.argv[1]); mid=lambda v: sorted(v)[len(v)//2]
for disk in ['C:','D:']:
    if not os.path.isdir(disk+'\\'): print('TIMES no',disk); continue
    S=[]
    for n,e in enumerate(sys.argv[2:]):
        W=disk+'\\t\\rx%d'%n; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'\\bin'); shutil.copytree(B+'\\nox\\compiler',W+'\\compiler'); shutil.copytree(B+'\\nox\\lib',W+'\\lib'); shutil.copy(e,W+'\\bin\\nox.exe'); S.append((W,{}))
    old=open(S[0][0]+'\\compiler\\check_stmt.nox',encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2; K=0
    def t(W,cmd):
        s=time.perf_counter(); r=subprocess.run(cmd,cwd=W,env=dict(os.environ,NOX_CACHE_DIR=W+'\\c'),capture_output=True)
        if r.returncode: print('TIMES failed',cmd,r.stderr[:300])
        return (time.perf_counter()-s)*1000
    for k in range(16):
        K+=1
        for W,R in S:
            open(W+'\\compiler\\check_stmt.nox','w',encoding='utf-8',newline='').write(old[:j]+'    // %s\n    if %d == %d { return null; }\n'%('x'*(K%60+1),K,K+1)+old[j:]); time.sleep(.03); N=W+'\\bin\\nox.exe'
            if k%2: b=t(W,[N,'build','compiler/nox.nox','-o','a.exe']); f=t(W,[W+'\\a.exe','version']); g=t(W,[W+'\\a.exe','version']); X=[('build',b),('start',f),('both',b+f),('again',g)]
            else: X=[('nox run',t(W,[N,'run','compiler/nox.nox','--','version']))]
            if k>2:
                for q,v in X: R.setdefault(q,[]).append(v)
    for (W,R),e in zip(S,sys.argv[2:]): print('TIMES',disk,os.path.basename(e),', '.join('%s %.0f'%(q,mid(v)) for q,v in R.items()),flush=True)
