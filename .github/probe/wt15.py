# wt15.py BIN N MODE: body edits of the compiler with NOX_TIC: the middle time of each step
import subprocess,sys,os,time,shutil,platform,collections
b,N,mode=sys.argv[1],int(sys.argv[2]),sys.argv[3]; X='.exe' if os.name=='nt' else ''; C='compiler/nox.nox'
A={'debug':['build',C,'-o','c.exe'],'safe':['build',C,'-O','safe','-o','c.exe'],'check':['check',C]}[mode]
R=os.path.abspath('../ntt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin'); shutil.copy(b,R+'/bin/n'+X)
def run():
    s=time.time(); p=time.perf_counter(); r=subprocess.run([R+'/bin/n'+X]+A,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',NOX_TIC='1'),capture_output=True); t=(time.perf_counter()-p)*1000; e=time.time()
    if r.returncode: print('TIMES',r.returncode,(r.stdout+r.stderr)[-300:],flush=True)
    return t,s,(r.stdout+r.stderr).decode(errors='replace').replace('\r','')
run(); run()
f=R+'/compiler/check_stmt.nox'; old=open(f,encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2
S=collections.OrderedDict(); T=[]
for k in range(N):
    open(f,'w',encoding='utf-8',newline='').write(old[:j]+'    if this*.told_late == %d { this*.told_late += 1; }\n'%(1000+k)+old[j:]); time.sleep(0.05)
    t,s,o=run(); T.append(t); one=collections.OrderedDict(); total=0
    for l in o.split('\n'):
        w=l.split(' ',2)
        if w[0]!='tic': continue
        if w[1]=='at': one['process start']=int(w[2])/1000-s*1000; continue
        one[w[2]]=one.get(w[2],0)+int(w[1])/1000; total+=int(w[1])/1000
    one['process end']=t-total-one.get('process start',0)
    for x,y in one.items(): S.setdefault(x,[]).append(y)
T.sort(); print('TIMES %s middle %.0f ms'%(mode,T[len(T)//2]))
for x,y in S.items(): y.sort(); print('TIMES   %7.1f %s'%(y[len(y)//2],x))
