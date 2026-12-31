# two.py REPO N BIN..: edits of the compiler, each checked (and built) by the compilers in turns; ms
import sys,os,shutil,subprocess,time
repo,N,bs=os.path.abspath(sys.argv[1]),int(sys.argv[2]),[os.path.abspath(b) for b in sys.argv[3:]]
W=os.path.abspath(os.environ.get('WORK','two')); E=[('compiler/text.nox','lossy := proc'),('compiler/check_stmt.nox','Checker.stmt := proc')]
for cmd in os.environ.get('CMDS','check,debug,safe,again,wrong').split(','):
    for F,H in E:
        t={b:[] for b in bs}
        for k,b in enumerate(bs):
            d=f'{W}/{k}'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
            for x in 'compiler','lib': shutil.copytree(f'{repo}/{x}',f'{d}/{x}')
        o=open(f'{repo}/{F}',newline='').read(); p=o.index('\n'+H); j=o.index('{\n',p)+2 if '{\n' in o[p:] else o.index('{\r\n',p)+3
        if cmd=='wrong': o=o[:j]+'    nope();\n'+o[j:]
        time.sleep(2.5)
        for i in range(N+3):
            for k,b in enumerate(bs):
                d=f'{W}/{k}'; (cmd!='again' or i==0) and open(f'{d}/{F}','w',newline='').write(o if i==0 else o[:j]+f'    _ = {i};\n'+o[j:])
                if cmd=='again' and i==1 and k==0: time.sleep(2.5)
                a=[b,'check','compiler/nox.nox'] if cmd in ('check','again','wrong') else [b,'build','compiler/nox.nox','-O',cmd,'-o','x.exe']
                s=time.perf_counter(); r=subprocess.run(a,cwd=d,env=dict(os.environ,NOX_CACHE_DIR=d+'/cc'),capture_output=True); e=(time.perf_counter()-s)*1000
                if r.returncode and cmd!='wrong': print(r.stderr[-400:],r.stdout[-200:]); sys.exit(1)
                if i>2: t[b].append(e)
        for b in bs:
            x=sorted(t[b]); print(f'{cmd:6} {F:24} {os.path.basename(b):10} least {x[0]:7.1f} middle {x[len(x)//2]:7.1f}',flush=True)
