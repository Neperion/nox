# prb.py PROBE EXE: middle times of probe.nox's ways; EXE is the program that is in the file before
import subprocess,sys,os,time,shutil,collections
P,E=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); E2=os.path.abspath(sys.argv[3]); W='C:/t/prb' if os.name=='nt' else '/tmp/q/wt/prb/w'
shutil.rmtree(W,ignore_errors=True); os.makedirs(W); os.chdir(W)
CH=False
def go(what,mb,before,N=7):
    S=collections.OrderedDict()
    for k in range(N):
        if before:
            for f in ('w.exe',):
                if os.path.exists(f): os.remove(f)
            shutil.copyfile(E,'w.exe')
            if before=='run': subprocess.run(['./w.exe' if os.name=='nt' else 'true','version'],stdout=subprocess.DEVNULL)
            time.sleep(3)
        p=time.perf_counter(); q=subprocess.Popen([P,what,str(mb)]+(['chunks'] if CH else []),stdout=subprocess.PIPE,text=True); o=q.stdout.read().split('\n')
        e=time.perf_counter(); q.wait(); z=time.perf_counter()
        for l in o:
            w=l.strip().split(' ',2)
            if w[0]=='MARK' and len(w)>2: S.setdefault(w[2],[]).append(int(w[1])/1000)
        S.setdefault('end',[]).append((z-e)*1000); S.setdefault('all',[]).append((z-p)*1000)
        if before=='run' or before:
            p=time.perf_counter(); 
            if what in ('new','over','map','map4') : open('w.exe','rb').read(100); S.setdefault('(first open after)',[]).append((time.perf_counter()-p)*1000)
    print('TIMES',what,mb,before or '','; '.join('%s %.1f'%(k,sorted(v)[len(v)//2]) for k,v in S.items()),flush=True)

def go2(args,N=9):
    go(args[0],args[1],'run',N)
import ctypes
def mem(h):
    class C(ctypes.Structure): _fields_=[('cb',ctypes.c_uint32),('faults',ctypes.c_uint32)]+[(n,ctypes.c_size_t) for n in 'pw w qpp qp qpn qn pf ppf'.split()]
    c=C(); c.cb=ctypes.sizeof(c); ctypes.windll.kernel32.K32GetProcessMemoryInfo(ctypes.c_void_p(h),ctypes.byref(c),c.cb); return c
def comp(exe,args,N=9):
    R='C:/t/prc'; shutil.rmtree(R,ignore_errors=True); shutil.copytree(S0+'/lib',R+'/lib'); shutil.copytree(S0+'/compiler',R+'/compiler'); os.makedirs(R+'/bin'); shutil.copy(exe,R+'/bin/n.exe')
    f=R+'/compiler/check_stmt.nox'; old=open(f,encoding='utf-8',newline='').read(); i=old.index('Checker.if_stmt := proc('); j=old.index('{\n',i)+2; O=[]
    for k in range(N+2):
        if k: open(f,'w',encoding='utf-8',newline='').write(old[:j]+'    if this*.told_late == %d { this*.told_late += 1; }\n'%(1000+k)+old[j:])
        time.sleep(0.5); p=time.perf_counter(); q=subprocess.Popen([R+'/bin/n.exe']+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        o=q.stdout.read(); e=time.perf_counter(); q.wait(); z=time.perf_counter(); c=mem(int(q._handle))
        if q.returncode: print('TIMES bad',o[-300:])
        if k>1: O.append((z-p,z-e,c.faults,c.pw>>20,c.ppf>>20))
    O.sort(); m=O[len(O)//2]; print('TIMES %s all %.0f ms, end after output closed %.1f ms, faults %d, most memory %d MB, own %d MB'%(' '.join(args[:4]),m[0]*1000,m[1]*1000,m[2],m[3],m[4]),flush=True)
S0=os.environ.get('SRC0','C:/t/w')
CH=True; go('new',24,'run'); CH=False
for w in ('new','map1','map2','map3','map4'): go(w,24,'run')
for a in (['check','compiler/nox.nox'],['build','compiler/nox.nox','-o','c.exe'],['build','compiler/nox.nox','-O','safe','-o','c.exe']): comp(E2,a)
