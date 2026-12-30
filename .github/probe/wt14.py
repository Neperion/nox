# wt14.py N BIN: rebuilds of the compiler after kinds of edits, each a new one: best and middle ms; then one of each with what NOX_TIME says
import subprocess,sys,os,time,shutil,platform
N=int(sys.argv[1]); B=sys.argv[2:]; print(platform.platform(),os.cpu_count(),flush=True); C='compiler/nox.nox'
EDITS={'body':('compiler/check_stmt.nox','Checker.if_stmt := proc(','    // %s\n',None),'check.Checker':('compiler/check.nox','Checker := struct {\n','    more_%s: u32 = 0,\n',None),'ir.Inst':('compiler/ir.nox','Inst := struct {\n','    more_%s: u32 = 0,\n',None),'lower.Native':('compiler/lower.nox','Native := struct {\n','    more_%s: u32 = 0,\n',None)}
for b in B:
    R=os.path.abspath('../nt-'+b); shutil.rmtree(R,ignore_errors=True)
    shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin'); shutil.copy('.github/probe/'+b+'.exe',R+'/bin/'+b+'.exe')
    def run(args,env={}):
        s=time.perf_counter(); r=subprocess.run([R+'/bin/'+b+'.exe']+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env),capture_output=True); t=(time.perf_counter()-s)*1000
        if r.returncode: print('TIMES',b,args,r.returncode,(r.stdout+r.stderr)[-300:],flush=True)
        return t,(r.stdout+r.stderr).decode(errors='replace').replace('\r','')
    for mode,A in (('debug',['build',C,'-o','c.exe']),('safe',['build',C,'-O','safe','-o','c.exe']),('check',['check',C])):
        run(A); run(A); again=sorted(run(A)[0] for _ in range(N))
        print('TIMES %s %s nothing: best %d middle %d ms'%(b,mode,again[0],again[len(again)//2]),flush=True)
        for name,(f,at,line,_) in EDITS.items():
            old=open(R+'/'+f,encoding='utf-8',newline='').read(); assert old.count(at)==1,(name,old.count(at)); T=[]
            def edit(k):
                if name=='body':
                    # a statement more in the procedure's body
                    i=old.index(at); j=old.index('{\n',i)+2; new=old[:j]+'    if this*.told_late == %d { this*.told_late += 1; }\n'%(1000+k)+old[j:]
                else: new=old.replace(at,at+line%k)
                open(R+'/'+f,'w',encoding='utf-8',newline='').write(new); time.sleep(0.05)
            for k in range(N): edit(k); T.append(run(A)[0])
            T.sort(); print('TIMES %s %s %s: best %d middle %d ms'%(b,mode,name,T[0],T[len(T)//2]),flush=True)
            edit(N+1); t,o=run(A,{'NOX_TIME':'1'}); print('TIMES line',round(t)); print('\n'.join('TIMES   '+l[:150] for l in o.split('\n') if 'time:' in l and 'entry' not in l),flush=True)
            open(R+'/'+f,'w',encoding='utf-8',newline='').write(old); run(A)
