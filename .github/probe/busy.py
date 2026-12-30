# busy.py BIN: a build over a program that is running, and after it ended
import subprocess,sys,os,time,shutil
B=os.path.abspath(sys.argv[1]); R='C:/t/bsy'; shutil.rmtree(R,ignore_errors=True); shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin'); shutil.copy(B,R+'/bin/n.exe')
E=dict(os.environ,NOX_CACHE_DIR=R+'/cache')
def b(): 
    r=subprocess.run([R+'/bin/n.exe','build','compiler/nox.nox','-o','c.exe'],cwd=R,env=E,capture_output=True,text=True); print('TIMES busy: exit',r.returncode,(r.stdout+r.stderr).strip()[-200:],os.path.getsize(R+'/c.exe') if os.path.exists(R+'/c.exe') else 'gone',flush=True)
b(); b()
p=subprocess.Popen([R+'/c.exe','lsp'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL); time.sleep(1)
f=R+'/compiler/check_stmt.nox'; t=open(f,encoding='utf-8',newline='').read(); i=t.index('{\n',t.index('Checker.if_stmt := proc('))+2
open(f,'w',encoding='utf-8',newline='').write(t[:i]+'    if this*.told_late == 1000 { this*.told_late += 1; }\n'+t[i:])
b(); p.kill(); p.wait(); time.sleep(0.5); b()
print('TIMES busy:',subprocess.run([R+'/c.exe','version'],capture_output=True,text=True).stdout.strip(),flush=True)
