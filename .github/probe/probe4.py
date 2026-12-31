# probe4.py SRC WORK EXE..: ms, faults, kernel/user time and peak memory of starting nox, telling that nothing changed, and a check of hello after an edit: compilers in turns
import ctypes,sys,os,shutil,time,statistics as st
from ctypes import wintypes as w
k=ctypes.WinDLL('kernel32',use_last_error=True)
class SI(ctypes.Structure): _fields_=[('cb',w.DWORD),('a',w.LPWSTR),('b',w.LPWSTR),('c',w.LPWSTR)]+[('d%d'%i,w.DWORD) for i in range(8)]+[('e',w.WORD),('f',w.WORD),('g',ctypes.c_void_p),('i',w.HANDLE),('o',w.HANDLE),('r',w.HANDLE)]
class PI(ctypes.Structure): _fields_=[('p',w.HANDLE),('t',w.HANDLE),('pid',w.DWORD),('tid',w.DWORD)]
class MC(ctypes.Structure): _fields_=[('cb',w.DWORD),('faults',w.DWORD)]+[(n,ctypes.c_size_t) for n in ('peak','ws','qpp','qp','qpn','qn','pf','ppf')]
k.CreateProcessW.argtypes=[w.LPCWSTR,w.LPWSTR,ctypes.c_void_p,ctypes.c_void_p,w.BOOL,w.DWORD,ctypes.c_void_p,w.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p]
k.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD]; k.CloseHandle.argtypes=[w.HANDLE]
k.K32GetProcessMemoryInfo.argtypes=[w.HANDLE,ctypes.c_void_p,w.DWORD]; k.GetProcessTimes.argtypes=[w.HANDLE]+[ctypes.c_void_p]*4; k.GetExitCodeProcess.argtypes=[w.HANDLE,ctypes.c_void_p]
nul=open('NUL','w'); import msvcrt; h=msvcrt.get_osfhandle(nul.fileno()); os.set_handle_inheritable(h,True)
def run(cmd,cwd):
    si=SI(); si.cb=ctypes.sizeof(SI); si.a=None; si.d7=0x100; si.i=si.o=si.r=h; pi=PI()
    t=time.perf_counter()
    if not k.CreateProcessW(None,cmd,None,None,True,0,None,cwd,ctypes.byref(si),ctypes.byref(pi)): raise SystemExit(ctypes.get_last_error())
    made=time.perf_counter(); k.WaitForSingleObject(pi.p,0xffffffff); e=time.perf_counter()
    mc=MC(); mc.cb=ctypes.sizeof(MC); k.K32GetProcessMemoryInfo(pi.p,ctypes.byref(mc),mc.cb)
    f=[w.FILETIME() for _ in range(4)]; k.GetProcessTimes(pi.p,*[ctypes.byref(x) for x in f]); u=lambda x:(x.dwHighDateTime<<32|x.dwLowDateTime)/1e4
    c=w.DWORD(); k.GetExitCodeProcess(pi.p,ctypes.byref(c)); k.CloseHandle(pi.p); k.CloseHandle(pi.t)
    return (e-t)*1e3,(made-t)*1e3,(u(f[1])-u(f[0])),mc.faults,mc.peak/1e6,c.value
src,W=sys.argv[1:3]; exes=sys.argv[3:]; shutil.rmtree(W,ignore_errors=True); os.makedirs(W+'/bin'); shutil.copytree(src+'/lib',W+'/lib'); shutil.copytree(src+'/hello',W+'/hello')
exes=[shutil.copy(x,W+'/bin') for x in exes]; F=W+'/hello/hello.nox'; o=open(F,encoding='utf-8').read(); j=o.index('{\n',o.index('main := proc'))+2
def show(what,x,rs):
    m=lambda i: st.median(r[i] for r in rs); print('%-10s %-8s %6.2f ms (least %.2f; made in %.2f, alive %.2f) %6d faults %5.1f MB exit %s'%(what,os.path.basename(x),m(0),min(r[0] for r in rs),m(1),m(2),m(3),m(4),{r[5] for r in rs}),flush=True)
got={x:[] for x in exes}
for i in range(43):
    for x in (exes if i%2 else exes[::-1]):
        r=run(f'"{x}" version',W); 
        if i>2: got[x].append(r)
for x in exes: show('version',x,got[x])
exes=[x for x in exes if 'nil' not in x]
for what in ('unchanged','edited'):
    got={x:[] for x in exes}
    if what=='unchanged': time.sleep(2.3)
    for i in range(28):
        if what=='edited': open(F,'w',newline='\n',encoding='utf-8').write(o[:j]+f'    odd_one: u32 = {7**(i%9)*(i+3)}; _ = odd_one;\n'+o[j:]); time.sleep(0.4)
        for x in (exes if i%2 else exes[::-1]):
            os.environ['NOX_CACHE_DIR']=W+'/cc-'+os.path.basename(x); r=run(f'"{x}" check hello.nox',W+'/hello')
            if i>3: got[x].append(r)
    for x in exes: show(what,x,got[x])
