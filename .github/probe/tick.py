# tick.py: do files made one after another get times (ChangeTime) of their own on this Windows, and their numbers
import ctypes,os,sys,time
from ctypes import wintypes as w
k=ctypes.windll.kernel32; k.CreateFileW.restype=w.HANDLE
class B(ctypes.Structure): _fields_=[(n,ctypes.c_int64) for n in ('created','accessed','written','changed')]+[('a',w.DWORD)]
def changed(p):
    h=k.CreateFileW(p,0x80,7,None,3,0x02000000,None); b=B(); k.GetFileInformationByHandleEx(w.HANDLE(h),0,ctypes.byref(b),ctypes.sizeof(b)); k.CloseHandle(w.HANDLE(h)); return b.changed
d=sys.argv[1]; os.makedirs(d,exist_ok=True); ps=[os.path.join(d,'f%d'%i) for i in range(1000)]
for p in ps: open(p,'w').write('x')
t=[changed(p) for p in ps]; same=sum(a==b for a,b in zip(t,t[1:])); print('TICK files 1000, distinct times',len(set(t)),'neighbours with the same',same,'span ms',(t[-1]-t[0])/1e4)
