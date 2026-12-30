# runf.py BASE: what it costs to look at and read a project's files on Windows
import os,sys,time,ctypes,threading
from ctypes import wintypes as w
from concurrent.futures import ThreadPoolExecutor
D=sys.argv[1]+'\\nox\\compiler'; F=[D+'\\'+f for f in os.listdir(D) if f.endswith('.nox')]; k=ctypes.WinDLL('kernel32',use_last_error=True); mid=lambda v: sorted(v)[len(v)//2]
k.CreateFileW.restype=ctypes.c_void_p; k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]; H=ctypes.c_void_p
k.CloseHandle.argtypes=[H]; k.ReadFile.argtypes=[H,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD),w.LPVOID]; k.GetFileSizeEx.argtypes=[H,ctypes.POINTER(ctypes.c_longlong)]; k.GetFileAttributesExW.argtypes=[w.LPCWSTR,ctypes.c_int,ctypes.c_void_p]
buf=[ctypes.create_string_buffer(1<<20) for _ in range(9)]; ab=ctypes.create_string_buffer(64)
R={}
def add(n,f):
    v=[]
    for r in range(9): s=time.perf_counter(); f(); v.append((time.perf_counter()-s)*1000)
    R[n]=mid(v); print('TIMES %-46s %7.2f ms, most %7.2f'%(n,mid(v),max(v)),flush=True)
def attrs(l):
    for f in l: k.GetFileAttributesExW(f,0,ab)
def opn(l,acc=0x80000000):
    for f in l: h=k.CreateFileW(f,acc,7,None,3,0x80,None); k.CloseHandle(h)
parts={'open':0,'size':0,'read':0,'close':0}
def rd(l,b=0,T=None):
    n=w.DWORD(); z=ctypes.c_longlong(); p=time.perf_counter
    for f in l:
        a=p(); h=k.CreateFileW(f,0x80000000,7,None,3,0x80,None); c=p(); k.GetFileSizeEx(h,ctypes.byref(z)); d=p(); k.ReadFile(h,buf[b],1<<20,ctypes.byref(n),None); e=p(); k.CloseHandle(h); g=p()
        if T is not None: T['open']+=c-a; T['size']+=d-c; T['read']+=e-d; T['close']+=g-e
def par(f,n):
    T=[threading.Thread(target=f,args=(F[i::n],i)) for i in range(n)]; [t.start() for t in T]; [t.join() for t in T]
def scan(d):
    n=0
    for e in os.scandir(d): s=e.stat(); n+=s.st_size
def tree(d):
    for r,ds,fs in os.walk(d): scan(r)
print('TIMES files',len(F),sum(os.path.getsize(f) for f in F),'cpus',os.cpu_count(),flush=True)
add('GetFileAttributesEx of each',lambda: attrs(F)); add('os.stat of each',lambda: [os.stat(f) for f in F])
add('open for nothing (access 0) and close',lambda: opn(F,0)); add('open for attributes and close',lambda: opn(F,0x80)); add('open for reading and close',lambda: opn(F))
add('open, size, read, close',lambda: rd(F)); add('the same on 2 threads',lambda: par(rd,2)); add('the same on 4 threads',lambda: par(rd,4)); rd(F,0,parts); print('TIMES  ',', '.join('%s %.2f'%(a,b*1000) for a,b in parts.items()))
add('the folder listed with sizes and times',lambda: scan(D)); add('lib and its folders listed',lambda: tree(sys.argv[1]+'\\nox\\lib')); L=[os.path.join(r,f) for r,ds,fs in os.walk(sys.argv[1]+'\\nox\\lib') for f in fs]; print('TIMES files of lib',len(L)); add('GetFileAttributesEx of each of lib',lambda: attrs(L))
# a file as large as all of them
big=sys.argv[1]+'\\all.bin'; open(big,'wb').write(b''.join(open(f,'rb').read() for f in F)); B=ctypes.create_string_buffer(16<<20)
def one():
    n=w.DWORD(); h=k.CreateFileW(big,0x80000000,7,None,3,0x80,None); k.ReadFile(h,B,16<<20,ctypes.byref(n),None); k.CloseHandle(h)
one(); add('all their bytes from one file',one)
