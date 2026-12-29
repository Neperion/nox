# wt6.py N: programs without MinGW: what they do with their arguments, the tests with no C compiler on the PATH, times against the old compiler
import subprocess,sys,os,time,shutil,platform,glob
N=int(sys.argv[1]); R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True); BS=[os.path.abspath('bin/old.exe'),os.path.abspath('bin/new.exe')]; W={}; k=0
for b in BS:
    w=W[b]=R+'/'+os.path.basename(b)[:3]; shutil.copytree('lib',w+'/lib'); os.makedirs(w+'/bin'); shutil.copy(b,w+'/bin/nox.exe')
    open(w+'/hello.nox','w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    println("hello"&);\n};\n')
    open(w+'/args.nox','w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    for a: in std.os.args() {\n        println(f"[{a*#s}] {a*.len}");\n    }\n};\n')
bare=os.environ['SystemRoot']+'\\System32'
print(platform.platform(),shutil.which('gcc'),subprocess.run(['gcc','--version'],capture_output=True).stdout.decode()[:60],flush=True)
def run(b,args,env={},**k):
    s=time.perf_counter(); r=subprocess.run([W[b]+'/bin/nox.exe']+args,cwd=W[b],env=dict(os.environ,NOX_CACHE_DIR=W[b]+'/cache',**env),capture_output=True,**k); t=(time.perf_counter()-s)*1000
    return t,r.returncode,(r.stdout+r.stderr).decode(errors='replace')
for b in BS:
    t,c,o=run(b,['build','args.nox','-o','args.exe'],{'NOX_LINK_REPORT':'1'} if b==BS[1] else {}); print('ARGS',os.path.basename(b),c,o[-300:])
    r=subprocess.run([W[b]+'/args.exe','*.nox','a b','"q"','\u00fc\u4e2d','c\\'],cwd=W[b],capture_output=True); print(r.returncode,r.stdout,r.stderr,flush=True)
b=BS[1]
t,c,o=run(b,['run','hello.nox'],{'PATH':bare}); print('NOCC',c,o)
fs=sorted(glob.glob('tests/std/*.nox')+glob.glob('tests/lang/*.nox'))
from concurrent.futures import ThreadPoolExecutor
def one(f):
    try: t,c,o=run(b,['test',os.path.abspath(f)],{'PATH':bare,'NOX_LINK_REPORT':'1'},timeout=150)
    except subprocess.TimeoutExpired: return f,-1,'timeout'
    return f,c,o
if len(sys.argv)<3:
    ok=0
    with ThreadPoolExecutor(4) as p:
        for f,c,o in p.map(one,fs):
            if c==0: ok+=1
            else: print('FAILED',f,c,o[-700:].replace('\r',''),flush=True)
    print('TESTS',ok,'of',len(fs),flush=True)
T={}
def note(b,w,t): T.setdefault((b,w),[]).append(t)
def edit(b):
    global k; k+=1; open(W[b]+'/hello.nox','a').write(f'// {k}\n')
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
for m in ('debug','fast'):
    T.clear(); A=['build','hello.nox','-O',m,'-o','h.exe']
    for i in range(9):
        for b in (BS if i%2 else BS[::-1]):
            shutil.rmtree(W[b]+'/cache',ignore_errors=True); t,c,o=run(b,A); note(b,'first',t); assert c==0,o
            for d in os.listdir(W[b]+'/cache'):
                if d not in ('c-compilers','c-links'):
                    p=W[b]+'/cache/'+d; shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
            note(b,'nothing',run(b,A)[0])
    for i in range(N):
        for b in BS: edit(b); note(b,'edit',run(b,A)[0])
    for i in range(N):
        for b in BS: note(b,'same',run(b,A)[0])
    for i in range(N):
        for b in BS: s=time.perf_counter(); subprocess.run([W[b]+'/h.exe'],capture_output=True); note(b,'start',(time.perf_counter()-s)*1000)
    for b in BS: print('TIMES',m,os.path.basename(b),' '.join(w+' '+med(T[b,w]) for w in ('first','nothing','edit','same','start')),os.path.getsize(W[b]+'/h.exe'),'bytes',flush=True)
