# runp.py BASE BIN: what starting a program just built costs on Windows
import subprocess,sys,os,time,shutil,random
B=os.path.abspath(sys.argv[1]); E=os.path.abspath(sys.argv[2]); W='C:\\t\\rp'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'\\bin'); H=os.path.dirname(os.path.abspath(__file__))
shutil.copytree(B+'\\nox\\compiler',W+'\\compiler'); shutil.copytree(B+'\\nox\\lib',W+'\\lib'); shutil.copy(E,W+'\\bin\\nox.exe'); N=W+'\\bin\\nox.exe'
def t(cmd,**k):
    s=time.perf_counter(); r=subprocess.run(cmd,cwd=W,env=dict(os.environ,NOX_CACHE_DIR=W+'\\c',**k),capture_output=True); return (time.perf_counter()-s)*1000,r
def say(*x): print('TIMES',*x,flush=True)
open(W+'\\hello.nox','w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    println("hello"&);\n};\n')
t([N,'version'])
for o in ['debug','safe','fast']: x=t([N,'build','compiler/nox.nox','-O',o,'-o',o+'.exe']); say('built',o,'%.0f'%x[0],os.path.getsize(W+'\\'+o+'.exe'))
t([N,'build','hello.nox','-o','hello.exe']); say('hello',os.path.getsize(W+'\\hello.exe'))
mid=lambda v: sorted(v)[len(v)//2]
for name in ['hello','fast','safe','debug']:
    fresh=[];again=[];rd=[];ov=[]
    data=open(W+'\\'+name+'.exe','rb').read()
    for k in range(7):
        p=W+'\\n%s%d.exe'%(name,k); open(p,'wb').write(data[:-8]+os.urandom(8)); fresh.append(t([p,'version'])[0]); again.append(t([p,'version'])[0])
        # over one that was run
        time.sleep(.05)
        with open(p,'r+b') as f: f.seek(len(data)//3); f.write(b''); f.seek(len(data)-8); f.write(os.urandom(8))
        ov.append(t([p,'version'])[0])
        q=W+'\\r%s%d.exe'%(name,k); open(q,'wb').write(data[:-8]+os.urandom(8)); s=time.perf_counter(); open(q,'rb').read(); rd.append((time.perf_counter()-s)*1000)
    say(name,'started: new %.0f, again %.0f, bytes changed in place %.0f; read first %.0f'%(mid(fresh),mid(again),mid(ov),mid(rd)))
old=open(W+'\\compiler\\check_stmt.nox',encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2
def edit(k): open(W+'\\compiler\\check_stmt.nox','w',encoding='utf-8',newline='').write(old[:j]+'    // %s\n    if %d == %d { return null; }\n'%('x'*(k+1),k,k+1)+old[j:]); time.sleep(.03)
b=[];s1=[];s2=[];r=[];rr=[]
for k in range(9):
    edit(2*k); b.append(t([N,'build','compiler/nox.nox','-o','e.exe'])[0]); s1.append(t([W+'\\e.exe','version'])[0]); s2.append(t([W+'\\e.exe','version'])[0])
    edit(2*k+1); x=t([N,'run','compiler/nox.nox','--','version'],NOX_TIME='1'); r.append(x[0]); rr.append(t([N,'run','compiler/nox.nox','--','version'])[0])
say('build after an edit %.0f, its first start %.0f, second %.0f; run after an edit %.0f, again %.0f'%tuple(map(mid,(b,s1,s2,r,rr))))
for l in x[1].stderr.decode(errors='replace').split('\n')[-40:]: say('   ',l.strip()[:120])
