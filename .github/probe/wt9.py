# wt9.py N: what Windows' (or Linux's) first builds of the compiler spend in the system: user and kernel time, page faults; and what fresh memory costs
import subprocess,sys,os,time,shutil,platform,ctypes,threading
N=int(sys.argv[1]); W=os.name=='nt'; X='.exe' if W else ''; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin'); B=R+'/bin/nox'+X; shutil.copy('bin/new'+(X or '.lin'),B); os.chmod(B,0o755)
print(platform.platform(),os.cpu_count(),flush=True)
if W:
    k=ctypes.WinDLL('kernel32')
    class FT(ctypes.Structure): _fields_=[('v',ctypes.c_ulonglong)]
    class MC(ctypes.Structure): _fields_=[('cb',ctypes.c_uint),('faults',ctypes.c_uint)]+[(n,ctypes.c_size_t) for n in 'peak ws a b c d pf peakpf'.split()]
    k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.c_void_p]*4
    k.K32GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint]
    k.VirtualAlloc.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,ctypes.c_uint]; k.VirtualAlloc.restype=ctypes.c_void_p
    k.VirtualFree.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint]
    def fresh(n): return k.VirtualAlloc(None,n,0x3000,4)
    def gone(p,n): k.VirtualFree(p,0,0x8000)
else:
    c=ctypes.CDLL(None); c.mmap.restype=ctypes.c_void_p; c.mmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t]+[ctypes.c_int]*3+[ctypes.c_long]; c.munmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    def fresh(n): return c.mmap(None,n,3,0x22,-1,0)
    def gone(p,n): c.munmap(p,n)
def one(args,env):
    shutil.rmtree(R+'/cache',ignore_errors=True)
    s=time.perf_counter(); p=subprocess.Popen([B]+args,cwd=R,env=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if W:
        p.wait(); t=(time.perf_counter()-s)*1000; h=int(p._handle); a=[FT() for _ in range(4)]; k.GetProcessTimes(h,*[ctypes.addressof(x) for x in a]); m=MC(); m.cb=ctypes.sizeof(m); k.K32GetProcessMemoryInfo(h,ctypes.addressof(m),m.cb)
        return t,a[3].v/1e4,a[2].v/1e4,m.faults,m.peak>>20
    _,st,u=os.wait4(p.pid,0); return (time.perf_counter()-s)*1000,u.ru_utime*1e3,u.ru_stime*1e3,u.ru_minflt,u.ru_maxrss>>10
C='compiler/nox.nox'
for name,A in (('check',['check',C]),('debug',['build',C,'-o','c.exe']),('safe',['build',C,'-O','safe','-o','c.exe'])):
    for m in ('0',''):
        T=sorted(one(A,{'NOX_APART':m} if m else {}) for i in range(N if name!='safe' else 2)); print('TIMES',name,'one process' if m else 'copies','wall %d user %d kernel %d ms faults %d peak %d MB'%T[len(T)//2],flush=True)
S=512<<20
for th in (1,2,4):
    p=fresh(S); part=S//th
    for what in ('first','again'):
        s=time.perf_counter(); L=[threading.Thread(target=ctypes.memset,args=(p+i*part,1,part)) for i in range(th)]; [x.start() for x in L]; [x.join() for x in L]
        print('TIMES memory',th,'threads',what,'%.0f ms for 512 MB'%((time.perf_counter()-s)*1e3),flush=True)
    s=time.perf_counter(); gone(p,S); print('TIMES memory given back %.0f ms'%((time.perf_counter()-s)*1e3))
