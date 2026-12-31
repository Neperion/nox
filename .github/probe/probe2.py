# probe2.py DIR: the first start of a changed program: what the virus protection's time depends on
import os,sys,time,subprocess,shutil
B=os.path.dirname(os.path.abspath(__file__)); D=sys.argv[1]; os.makedirs(D,exist_ok=True); os.chdir(D); t=time.perf_counter
V=[]
for n in 'hello','safe','safe-strip','dbg','dbg-nodebug','dbg-strip': V.append((n,open(f'{B}/{n}.exe','rb').read(),['version'] if n!='hello' else []))
h=V[0][1]; V.append(('hello and 20 MB of zeros',h+bytes(20<<20),[])); V.append(('hello and 20 MB of noise',h+os.urandom(20<<20),[])); V.append(('hello and the text of safe',h+V[1][1],[]))
for n,p,a in ('python',sys.executable,['-I','-S','-c','0']),('node',shutil.which('node'),['-v']),('git',shutil.which('git'),['--version']),('go',shutil.which('go'),['version']),('rustc',shutil.which('rustup'),['--version']):
    if p and p.lower().endswith('.exe'):
        try: V.append((n+' (a copy)',open(p,'rb').read(),a))
        except OSError as e: print(e)
mid=lambda v:'%7.1f'%sorted(v)[len(v)//2]
def run(p,a):
    s=t(); r=subprocess.run([p]+a,capture_output=True); return (t()-s)*1e3,r.returncode
for n,b,a in V:
    f=[];g=[];o=[]
    for i in range(5):
        p='p%d.exe'%i
        if os.path.exists(p): os.remove(p)
        open(p,'wb').write(b+os.urandom(16)); time.sleep(.5)
        x,c=run(p,a); y,_=run(p,a); f.append(x); g.append(y); os.remove(p)
        open('q.bin','wb').write(b+os.urandom(16)); time.sleep(.5); s=t(); open('q.bin','rb').read(1); o.append((t()-s)*1e3)
    print('PROBE %-28s %6.1f MB  first start %s ms, second %s, opened to read %s  (exit %d)'%(n,len(b)/1e6,mid(f),mid(g),mid(o),c),flush=True)
