# wt16.py N: how long a process of each of dll\*.exe takes from start to end, and nox's shortest commands
import subprocess,os,sys,time,glob
N=int(sys.argv[1]); P=sorted(glob.glob('.github/probe/dll/*.exe')); L=[[os.path.abspath(p)] for p in P]+[[os.path.abspath('.github/probe/new.exe'),'version'],[os.path.abspath('.github/probe/new.exe'),'fmt','--check','compiler/deep.nox']]
T={k:[] for k in range(len(L))}
for i in range(N):
    for k,c in enumerate(L):
        s=time.perf_counter(); subprocess.run(c,capture_output=True); T[k].append((time.perf_counter()-s)*1000)
for k,c in enumerate(L): v=sorted(T[k]); print('TIMES %-12s %s best %.1f middle %.1f ms'%(os.path.basename(c[0]),' '.join(c[1:2]),v[0],v[len(v)//2]),flush=True)
