# coldp.py BIN N WORK SRC PROJ/MAIN[:ARGS].. (env MODES): middle ms of checks and builds from nothing; the compiler is copied beside the library
import sys,subprocess,time,os,shutil
B,N,W,S,*P=sys.argv[1:]; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'/bin')
for x in os.listdir(S): shutil.copytree(S+'/'+x,W+'/'+x)
B=shutil.copy(B,W+'/bin'); C=W+'/coldc'
for p in P:
    p,_,A=p.partition(':'); d,_,M=p.partition('/'); out=[]
    for m in os.environ.get('MODES','check,debug,safe').split(','):
        v=[]
        for i in range(int(N)):
            shutil.rmtree(C,ignore_errors=True); t=time.perf_counter()
            r=subprocess.run([B]+(['check',M] if m=='check' else ['build',M,'-O',m,'-o',W+'/cold.exe'])+A.split(),env=dict(os.environ,NOX_CACHE_DIR=C),cwd=W+'/'+d,capture_output=True); v.append((time.perf_counter()-t)*1000)
            if r.returncode: print(r.stderr.decode(errors='replace')[-300:]); sys.exit(1)
        out.append('%s %.0f'%(m,sorted(v)[len(v)//2]))
    print('cold',p,A,'  '.join(out),flush=True)
