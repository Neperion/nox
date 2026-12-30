# devd.py BASE BIN DRIVE..: builds and runs after an edit, the program and the cache on each drive
import subprocess,sys,os,time,shutil
B=os.path.abspath(sys.argv[1]); E=os.path.abspath(sys.argv[2]); mid=lambda v: sorted(v)[len(v)//2]
for D in sys.argv[3:]:
    if not os.path.isdir(D+'\\'): print('TIMES no drive',D); continue
    W=D+'\\dv'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'\\bin')
    for d in ('compiler','lib'): shutil.copytree(B+'\\nox\\'+d,W+'\\'+d)
    N=W+'\\bin\\nox.exe'; shutil.copy(E,N); open(W+'\\h.nox','w').write('std := import("std.nox");\n\nmain := proc() { std.println("0"); };\n'); subprocess.run([N,'version'],cwd=W,capture_output=True)
    f=W+'\\compiler\\check_stmt.nox'; old=open(f,encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2; K=0
    def go(cmd):
        s=time.perf_counter(); r=subprocess.run([N]+cmd,cwd=W,env=dict(os.environ,NOX_CACHE_DIR=W+'\\c'),capture_output=True); t=(time.perf_counter()-s)*1000
        if r.returncode: print('TIMES exit',r.returncode,cmd,r.stderr[-200:])
        return t
    def edit():
        global K
        K+=1; open(f,'w',encoding='utf-8',newline='').write(old[:j]+'    // %s\n    if %d == %d { return null; }\n'%('x'*(K%60+1),K,K+1)+old[j:]); open(W+'\\h.nox','w').write('std := import("std.nox");\n\nmain := proc() { std.println("%d"); };\n'%K); time.sleep(.05)
    first=[]
    for k in range(2):
        shutil.rmtree(W+'\\c',ignore_errors=True); time.sleep(.5); first.append((go(['check','compiler/nox.nox']),go(['build','compiler/nox.nox','-o','a.exe'])))
    R={}
    for k in range(13):
        for name,cmd in (('check',['check','compiler/nox.nox']),('debug build',['build','compiler/nox.nox','-o','a.exe']),('run',['run','compiler/nox.nox','--','version']),('run hello',['run','h.nox'])):
            edit(); t=go(cmd)
            if k>1: R.setdefault(name,[]).append(t)
    print('TIMES %s first check %.0f, then debug build %.0f; after an edit: %s'%(D,min(x[0] for x in first),min(x[1] for x in first),', '.join('%s %.0f'%(n,mid(v)) for n,v in R.items()))); sys.stdout.flush()
