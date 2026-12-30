# runq.py BASE BIN: why the first start of a program just built takes long on Windows
import subprocess,sys,os,time,shutil
B=os.path.abspath(sys.argv[1]); E=os.path.abspath(sys.argv[2]); W='C:\\t\\rq'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'\\bin')
shutil.copytree(B+'\\nox\\compiler',W+'\\compiler'); shutil.copytree(B+'\\nox\\lib',W+'\\lib'); shutil.copy(E,W+'\\bin\\nox.exe'); N=W+'\\bin\\nox.exe'
def t(cmd,**k):
    s=time.perf_counter(); r=subprocess.run(cmd,cwd=W,env=dict(os.environ,NOX_CACHE_DIR=W+'\\c',**k),capture_output=True); return (time.perf_counter()-s)*1000
def say(*x): print('TIMES',*x,flush=True)
mid=lambda v: sorted(v)[len(v)//2]
old=open(W+'\\compiler\\check_stmt.nox',encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2; K=0
def edit():
    global K
    K+=1; open(W+'\\compiler\\check_stmt.nox','w',encoding='utf-8',newline='').write(old[:j]+'    // %s\n    if %d == %d { return null; }\n'%('x'*(K%60+1),K,K+1)+old[j:]); time.sleep(.03)
def build(o,*x): return t([N,'build','compiler/nox.nox','-o',o]+list(x))
def ps(c): return subprocess.run(['powershell','-NoProfile','-Command',c],capture_output=True,text=True).stdout.strip()
def rounds(what):
    R={}
    def add(k,v): R.setdefault(k,[]).append(v)
    build('a.exe'); t([W+'\\a.exe','version'])
    for k in range(7):
        edit(); add('build same name',build('a.exe')); add('start at once',t([W+'\\a.exe','version'])); add('second start',t([W+'\\a.exe','version']))
        edit(); build('a.exe'); time.sleep(1.5); add('start after 1.5 s',t([W+'\\a.exe','version']))
        edit(); build('a.exe'); s=time.perf_counter(); d=open(W+'\\a.exe','rb').read(); add('read first',(time.perf_counter()-s)*1000); add('then start',t([W+'\\a.exe','version']))
        edit(); add('build new name',build('n%d.exe'%K)); add('start new name',t([W+'\\n%d.exe'%K,'version'])); os.remove(W+'\\n%d.exe'%K)
        edit(); build('a.exe'); d=open(W+'\\a.exe','rb').read(); open(W+'\\p.exe','wb').write(d); add('start a copy of it',t([W+'\\p.exe','version']))
        edit(); build('a.exe'); s=time.perf_counter(); f=os.open(W+'\\a.exe',os.O_RDWR|os.O_BINARY); os.fsync(f); add('flush',(time.perf_counter()-s)*1000); os.close(f); add('start once flushed',t([W+'\\a.exe','version']))
    say(what,', '.join('%s %.0f'%(k,mid(v)) for k,v in R.items()))
rounds('watched:')
ps('Set-MpPreference -DisableRealtimeMonitoring $true'); time.sleep(3); say('monitoring',ps('(Get-MpComputerStatus).RealTimeProtectionEnabled'))
rounds('not watched:')
