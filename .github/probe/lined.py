# lined.py N MODE BIN..: body edits (each another size) of the compiler by each BIN in turns, each in a tree of its own: middle ms, and `nothing changed`
import subprocess,sys,os,time,shutil
N,mode,B=int(sys.argv[1]),sys.argv[2],sys.argv[3:]; C='compiler/nox.nox'
A={'debug':['build',C,'-o','c.out'],'safe':['build',C,'-O','safe','-o','c.out'],'check':['check',C]}[mode]
F=os.environ.get('EDIT','compiler/check_stmt.nox:Checker.if_stmt := proc(').split(':',1); SRC=os.environ.get('SRC','/tmp/dcr-op'); W=os.environ.get('W','/tmp/q/wt/led'); shutil.rmtree(W,ignore_errors=True)
X='.exe' if os.name=='nt' else ''
R={}
for b in B:
    R[b]=W+'/'+os.path.basename(b); os.makedirs(R[b]+'/bin'); shutil.copytree(SRC+'/compiler',R[b]+'/compiler'); shutil.copytree(SRC+'/lib',R[b]+'/lib'); shutil.copy(b,R[b]+'/bin/nox'+X)
def run(b):
    s=time.perf_counter(); r=subprocess.run([R[b]+'/bin/nox'+X]+A,cwd=R[b],env=dict(os.environ,NOX_CACHE_DIR=R[b]+'/c'),capture_output=True); t=(time.perf_counter()-s)*1000
    if r.returncode: print(b,(r.stdout+r.stderr)[-400:]); sys.exit(1)
    return t
T={b:[] for b in B}; Z={b:[] for b in B}
for b in B: run(b); run(b)
old=open(SRC+'/'+F[0],encoding='utf-8',newline='').read(); i=old.index(F[1]); j=old.index('{\n',i)+2
for k in range(N):
    for b in B[k%len(B):]+B[:k%len(B)]:
        open(R[b]+'/'+F[0],'w',encoding='utf-8',newline='').write(old[:j]+'    // %s\n    if %d == %d { return null; }\n'%('x'*(k+1),k,k+1)+old[j:]); time.sleep(0.03); T[b].append(run(b)); Z[b].append(run(b))
for b in B: v=sorted(T[b]); z=sorted(Z[b]); print('TIMES %-6s %-10s edit best %.0f middle %.0f ms; again best %.0f middle %.0f'%(mode,os.path.basename(b),v[0],v[len(v)//2],z[0],z[len(z)//2]),flush=True)
