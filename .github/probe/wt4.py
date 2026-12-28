# wt4.py N BIN..: compilers in turns, least/median ms: hello and the compiler itself from nothing, after a body edit, after a field edit, nothing changed; and with NOX_TIME
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); BS=[os.path.abspath(b) for b in sys.argv[2:]]; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True); X='.exe' if os.name=='nt' else ''; k=0
W={}
for b in BS:
    w=W[b]=R+'/'+os.path.basename(b).split('.')[0]; shutil.copytree('compiler',w+'/compiler'); shutil.copytree('lib',w+'/lib')
    open(w+'/hello.nox','w').write('std := import("std.nox");\nusing std.prelude;\nmain := proc() {\n    println("hello"&);\n};\n')
def run(b,m,f,env={}):
    s=time.perf_counter(); r=subprocess.run([b,'build',f,'-O',m,'-o','out'+X],cwd=W[b],env=dict(os.environ,NOX_CACHE_DIR=W[b]+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print('FAILED',f,m,r.stderr.decode()[-600:]); sys.exit(1)
    return t,r.stderr.decode()
def edit(b,f,pat,add):
    global k; k+=1; f=W[b]+'/'+f; s=open(f,encoding='utf-8',newline='').read(); i=s.index(pat)+1; j=s.index('\n',i)+1; open(f,'w',encoding='utf-8',newline='').write(s[:j]+add%k+s[j:])
P='compiler/nox.nox'
E={('hello.nox','body'):lambda b: edit(b,'hello.nox','\nmain :=','    _ = %d;\n'),(P,'body'):lambda b: edit(b,'compiler/check_stmt.nox','\nChecker.stmt := proc','    _ = %d;\n'),(P,'field'):lambda b: edit(b,'compiler/ir.nox','\nInst := struct {','    zz%d: u8 = 0,\n')}
med=lambda v: '%d/%d'%(min(v),sorted(v)[len(v)//2])
print(platform.platform(),os.cpu_count(),'cpus; ms, least/median',flush=True)
for f,m,c in (('hello.nox','debug',9),('hello.nox','fast',9),(P,'debug',5),(P,'fast',4)):
    T={}
    def note(b,w,t): T.setdefault((b,w),[]).append(t)
    for i in range(c):
        for b in (BS if i%2 else BS[::-1]): shutil.rmtree(W[b]+'/cache',ignore_errors=True); note(b,'nothing',run(b,m,f)[0])
    for w in ('body','field'):
        if (f,w) in E:
            for b in BS: E[f,w](b); run(b,m,f)
            for i in range(N):
                for b in BS: E[f,w](b); note(b,w,run(b,m,f)[0])
    for i in range(N):
        for b in BS: note(b,'same',run(b,m,f)[0])
    if f=='hello.nox':
        for i in range(N):
            for b in BS: h=open(W[b]+'/hello.nox').read(); n=f'other{m}{i}.nox'; open(W[b]+'/'+n,'w').write(h+f'// {i}\n'); note(b,'new',run(b,m,n)[0])
    for b in BS: print('TIMES',f,m,os.path.basename(b),' '.join(w+' '+med(T[b,w]) for w in ('nothing','body','field','same','new') if (b,w) in T),len(os.listdir(W[b]+'/cache/lowered')),'files',flush=True)
for f in ('hello.nox',P):
    for b in BS: shutil.rmtree(W[b]+'/cache',ignore_errors=True); t,o=run(b,'debug',f,{'NOX_TIME':'1'}); print(f,os.path.basename(b),int(t)); print(o.strip().replace('\r','')[:3000],flush=True)
