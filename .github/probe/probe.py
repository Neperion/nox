# probe.py DIR: what this Windows does with mapped files (deleted, replaced), and what reading, mapping and writing 48 MB cost
import ctypes as C,os,sys,time,mmap,threading
from ctypes import wintypes as w
k=C.WinDLL('kernel32',use_last_error=True); D=sys.argv[1]; __file__=os.path.abspath(__file__); os.makedirs(D,exist_ok=True); os.chdir(D)
H=w.HANDLE; P=C.c_void_p
for n,r,a in [('CreateFileW',H,[w.LPCWSTR,w.DWORD,w.DWORD,P,w.DWORD,w.DWORD,H]),('CreateFileMappingW',H,[H,P,w.DWORD,w.DWORD,w.DWORD,w.LPCWSTR]),('MapViewOfFile',P,[H,w.DWORD,w.DWORD,w.DWORD,C.c_size_t]),('UnmapViewOfFile',w.BOOL,[P]),('CloseHandle',w.BOOL,[H]),('VirtualAlloc',P,[P,C.c_size_t,w.DWORD,w.DWORD]),('VirtualFree',w.BOOL,[P,C.c_size_t,w.DWORD]),('ReadFile',w.BOOL,[H,P,w.DWORD,P,P]),('WriteFile',w.BOOL,[H,P,w.DWORD,P,P]),('SetFilePointerEx',w.BOOL,[H,C.c_longlong,P,w.DWORD]),('PrefetchVirtualMemory',w.BOOL,[H,C.c_size_t,P,w.DWORD]),('GetCurrentProcess',H,[])]:
    f=getattr(k,n); f.restype=r; f.argtypes=a
R,W=0x80000000,0x40000000; ALL=7; BAD=H(-1).value
def op(p,acc,how=3):
    h=k.CreateFileW(p,acc,ALL,None,how,0x80,None)
    if h==BAD or h is None: raise C.WinError(C.get_last_error())
    return h
def mapped(p,size,write=False):
    h=op(p,R|W if write else R,3); m=k.CreateFileMappingW(h,None,4 if write else 2,0,size if write else 0,None); v=k.MapViewOfFile(m,2 if write else 4,0,0,0); k.CloseHandle(m); k.CloseHandle(h); assert v; return v
def attempt(what,f):
    try: f(); print('PROBE',what,'ok')
    except OSError as e: print('PROBE',what,'refused',e.winerror)
def put(p,b=b'a',n=1<<20): open(p,'wb').write(b*n)
put('m1'); v=mapped('m1',1<<20); C.string_at(v,1); attempt('delete a mapped file',lambda: os.remove('m1')); print('PROBE   still there',os.path.exists('m1'),'its bytes',C.string_at(v+5000,1)); attempt('   make another of that name',lambda: put('m1',b'b')); k.UnmapViewOfFile(v)
put('m2'); put('m3',b'c'); v=mapped('m2',1<<20); C.string_at(v,1); attempt('rename onto a mapped file',lambda: os.replace('m3','m2')); print('PROBE   there now',open('m2','rb').read(1),'mapped',C.string_at(v+5000,1)); k.UnmapViewOfFile(v)
put('m4'); v=mapped('m4',1<<20); C.string_at(v,1); attempt('rename a mapped file away',lambda: os.rename('m4','m5')); k.UnmapViewOfFile(v)
N=48<<20; blob=os.urandom(1<<20)*48; src=C.create_string_buffer(blob,N); S=C.addressof(src); t=time.perf_counter
def ms(f,n=7):
    v=[]
    for i in range(n): s=t(); f(i); v.append((t()-s)*1e3)
    return '%.1f'%sorted(v)[n//2]
open('big','wb').write(blob); time.sleep(3); done=w.DWORD()
touch=C.create_string_buffer(N)
def fresh(i):
    p=k.VirtualAlloc(None,N,0x3000,4); h=op('big',R); k.ReadFile(h,p,N,C.byref(done),None); k.CloseHandle(h); assert done.value==N; k.VirtualFree(p,0,0x8000)
def used(i):
    h=op('big',R); k.ReadFile(h,C.addressof(touch),N,C.byref(done),None); k.CloseHandle(h)
class Range(C.Structure): _fields_=[('at',P),('size',C.c_size_t)]
def viewed(i,ahead=False,part=1):
    v=mapped('big',N)
    if ahead: r=Range(v,N); k.PrefetchVirtualMemory(k.GetCurrentProcess(),1,C.byref(r),0)
    C.memmove(C.addressof(touch),v,N//part); k.UnmapViewOfFile(v)
print('PROBE 48 MB read into new memory',ms(fresh),'ms, into used memory',ms(used),', mapped and copied into used memory',ms(viewed),', the same asked for ahead',ms(lambda i:viewed(i,True)),', mapped and an 8th of it copied',ms(lambda i:viewed(i,False,8)),', copied from memory',ms(lambda i:C.memmove(C.addressof(touch),S,N)))
exe=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'nox-tk.exe'),'rb').read(); M=len(exe); src2=C.create_string_buffer(exe,M); S=C.addressof(src2)
def newmap(i):
    if os.path.exists('p.exe'): os.remove('p.exe')
    h=op('p.exe',R|W,1); m=k.CreateFileMappingW(h,None,4,0,M,None); v=k.MapViewOfFile(m,2,0,0,0); C.memmove(v,S,M); k.UnmapViewOfFile(v); k.CloseHandle(m); k.CloseHandle(h)
def newwrite(i):
    if os.path.exists('p.exe'): os.remove('p.exe')
    h=op('p.exe',W,1); k.WriteFile(h,S,M,C.byref(done),None); k.CloseHandle(h)
steps=[[],[],[]]
def over(acc):
    def f(i):
        a=t(); h=op('p.exe',acc); b=t()
        for j in range(60): k.SetFilePointerEx(h,(j*7919%4000)*4096,None,0); k.WriteFile(h,S+j*4096+i,4096+100*i,C.byref(done),None)
        c=t(); k.CloseHandle(h); d=t(); steps[0].append((b-a)*1e3); steps[1].append((c-b)*1e3); steps[2].append((d-c)*1e3)
    return f
mid=lambda v:'%.1f'%sorted(v)[len(v)//2]
for pause in 0,1.0:
    def slow(f): return (lambda i:(time.sleep(pause),f(i)))
    def one(what,f,n=7):
        v=[]
        for i in range(n): time.sleep(pause); s=t(); f(i); v.append((t()-s)*1e3)
        print('PROBE pause',pause,what,mid(v),'ms')
    one('20 MB program new, mapped',newmap); one('new, written',newwrite)
    for name,acc in ('written over (opened to write)',W),('written over (opened to read and write)',R|W):
        for x in steps: x.clear()
        one('60 pieces of 4 KB '+name,over(acc)); print('PROBE    open',mid(steps[0]),'write',mid(steps[1]),'close',mid(steps[2]))
    # what the next to open it to run it waits
    def runs(f):
        v=[]
        for i in range(5): f(i); time.sleep(pause); s=t(); h=op('p.exe',R|0x20000000); k.CloseHandle(h); v.append((t()-s)*1e3)
        return mid(v)
    print('PROBE pause',pause,'opened to read and run: after new',runs(newwrite),'after written over',runs(over(W)))
