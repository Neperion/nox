# runw.py BASE BIN: ways to write a program that is started at once, on Windows: ms to write, to start, both
import subprocess,sys,os,time,shutil,mmap,ctypes,threading
from ctypes import wintypes as w
B=os.path.abspath(sys.argv[1]); E=os.path.abspath(sys.argv[2]); W=sys.argv[3]+'\\t\\rw'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'\\bin'); os.chdir(W)
shutil.copytree(B+'\\nox\\compiler',W+'\\compiler'); shutil.copytree(B+'\\nox\\lib',W+'\\lib'); shutil.copy(E,W+'\\bin\\nox.exe'); shutil.copytree(B+'\\nox\\tests',W+'\\tests')
k=ctypes.WinDLL('kernel32',use_last_error=True); k.CreateFileW.restype=w.HANDLE; k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]; k.FlushViewOfFile.argtypes=[ctypes.c_void_p,ctypes.c_size_t]; k.WriteFile.argtypes=[w.HANDLE,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD),w.LPVOID]; k.VirtualAlloc.restype=ctypes.c_void_p; k.VirtualAlloc.argtypes=[ctypes.c_void_p,ctypes.c_size_t,w.DWORD,w.DWORD]
class OV(ctypes.Structure): _fields_=[('i',ctypes.c_void_p),('ih',ctypes.c_void_p),('off',w.DWORD),('offh',w.DWORD),('ev',w.HANDLE)]
def start(p):
    s=time.perf_counter(); subprocess.run([p,'version'],capture_output=True); return (time.perf_counter()-s)*1000
def mapped(p,d,flush=0):
    f=open(p,'w+b'); f.truncate(len(d)); m=mmap.mmap(f.fileno(),len(d)); m[:]=d
    if flush:
        b=ctypes.addressof(ctypes.c_char.from_buffer(m)); n=(len(d)//flush+0xffff)&~0xffff; T=[threading.Thread(target=lambda i=i: k.FlushViewOfFile(b+i*n,min(n,len(d)-i*n))) for i in range(flush) if i*n<len(d)]; [t.start() for t in T]; [t.join() for t in T]
    try: m.close()
    except BufferError: pass
    f.close()
def pieces(p,d,n=1<<20):
    f=os.open(p,os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_BINARY); v=memoryview(d)
    for i in range(0,len(d),n): os.write(f,v[i:i+n])
    os.close(f)
def direct(p,d,threads=4,n=1<<20):
    size=(len(d)+4095)&~4095; f=open(p,'wb'); f.truncate(size); f.close(); buf=k.VirtualAlloc(None,size,0x3000,4); ctypes.memmove(buf,d,len(d))
    h=k.CreateFileW(p,0x40000000,3,None,3,0x20000000|0x40000000,None); lock=threading.Lock(); at=[0]
    def go():
        ev=k.CreateEventW(None,True,False,None)
        while True:
            with lock: i=at[0]; at[0]+=n
            if i>=size: break
            o=OV(); o.off=i; o.ev=ev; g=w.DWORD(); k.WriteFile(h,ctypes.c_void_p(buf+i),min(n,size-i),None,ctypes.byref(o)); k.GetOverlappedResult(w.HANDLE(h),ctypes.byref(o),ctypes.byref(g),True)
    T=[threading.Thread(target=go) for _ in range(threads)]; [t.start() for t in T]; [t.join() for t in T]; k.CloseHandle(w.HANDLE(h)); os.truncate(p,len(d)); k.VirtualFree(ctypes.c_void_p(buf),0,0x8000)
def inplace(p,d,part):
    f=open(p,'r+b'); m=mmap.mmap(f.fileno(),0); n=len(d)
    for i in range(0,n,4096):
        if m[i:i+4096]==d[i:i+4096] and (i>>12)%part: continue
        m[i:i+4096]=d[i:i+4096]
    m.close(); f.close()
mid=lambda v: sorted(v)[len(v)//2]
N='bin\\nox.exe'; env=dict(os.environ,NOX_CACHE_DIR=W+'\\c')
subprocess.run([N,'build','compiler/nox.nox','-o','big.exe'],env=env); subprocess.run([N,'build','tests/std/format.nox','-o','small.exe'],env=env)
for name in ['big','small']:
    D=open(name+'.exe','rb').read(); print('TIMES',name,len(D),flush=True); R={}
    ways={'mapped':mapped,'mapped, flushed by 1':lambda p,d: mapped(p,d,1),'mapped, flushed by 4':lambda p,d: mapped(p,d,4),'mapped, flushed by 16':lambda p,d: mapped(p,d,16),'written 1 MB':pieces,'written 64 KB':lambda p,d: pieces(p,d,1<<16),'written at once':lambda p,d: pieces(p,d,1<<30),'direct 1':lambda p,d: direct(p,d,1),'direct 4':direct,'direct 8':lambda p,d: direct(p,d,8),'direct 8 of 256 KB':lambda p,d: direct(p,d,8,1<<18)}
    for r in range(5):
        for x,f in ways.items():
            p='%s_%d_%d.exe'%(name,r,len(R)+r*100); d=D[:-8]+os.urandom(8); s=time.perf_counter(); f(p,d); t=(time.perf_counter()-s)*1000; R.setdefault(x,[]).append((t,start(p),start(p))); os.remove(p)
        for part in (4,20,1000000):
            p='%s_in.exe'%name; pieces(p,D); start(p); time.sleep(1.2); d=D[:-8]+os.urandom(8); s=time.perf_counter(); inplace(p,d,part); t=(time.perf_counter()-s)*1000; R.setdefault('in place, 1 page of %d'%part,[]).append((t,start(p),start(p)))
    for x,v in R.items(): print('TIMES %-26s write %4.0f, start %4.0f, start again %4.0f'%(x,mid([a[0] for a in v]),mid([a[1] for a in v]),mid([a[2] for a in v])),flush=True)
