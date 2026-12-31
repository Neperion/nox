import ctypes as C, ctypes.wintypes as W, os, time, sys
k=C.WinDLL('kernel32',use_last_error=True); H=C.c_void_p
k.CreateFileW.argtypes=[C.c_wchar_p,W.DWORD,W.DWORD,H,W.DWORD,W.DWORD,H]; k.CreateFileW.restype=H
k.WriteFile.argtypes=[H,C.c_char_p,W.DWORD,H,H]; k.CloseHandle.argtypes=[H]; k.MoveFileExW.argtypes=[C.c_wchar_p,C.c_wchar_p,W.DWORD]
k.SetFileInformationByHandle.argtypes=[H,C.c_int,H,W.DWORD]; k.SetEndOfFile.argtypes=[H]
k.LoadLibraryExW.argtypes=[C.c_wchar_p,H,W.DWORD]; k.LoadLibraryExW.restype=H; k.GetProcAddress.argtypes=[H,C.c_char_p]; k.GetProcAddress.restype=H; k.FreeLibrary.argtypes=[H]
now=lambda: time.perf_counter()*1e6; mid=lambda v: sorted(v)[len(v)//2]
D=r'C:\t\p3'; os.makedirs(D,exist_ok=True); n=C.c_ulong()
def ren(h,to,cls,flags):
    b=to.encode('utf-16le'); buf=C.create_string_buffer(20+len(b)+2); C.c_uint32.from_buffer(buf,0).value=flags; C.c_uint32.from_buffer(buf,16).value=len(b); buf[20:20+len(b)]=b
    if not k.SetFileInformationByHandle(h,cls,buf,len(buf)): print('rename failed',C.get_last_error()); sys.exit(1)
def one(kind,i,data,to):
    t=[now()]; tmp=D+'\\%s-%d.tmp'%(kind,i)
    if kind=='over': h=k.CreateFileW(to,0x40000000,7,None,4,0x80,None)
    elif kind=='move': h=k.CreateFileW(tmp,0x40000000,7,None,2,0x80,None)
    else: h=k.CreateFileW(tmp,0x40000000|0x10000,7,None,2,0x80,None)
    t.append(now()); k.WriteFile(h,data,len(data),C.byref(n),None); t.append(now())
    if kind=='over': k.SetEndOfFile(h)
    if kind=='posix': ren(h,to,22,3)
    if kind=='info': ren(h,to,3,1)
    t.append(now()); k.CloseHandle(h); t.append(now())
    if kind=='move' and not k.MoveFileExW(tmp,to,1): print('move failed',C.get_last_error())
    t.append(now()); return t
for size in 5000,200000:
    for kind in 'move','posix','info','over','move','posix':
        rows=[]
        for i in range(40):
            time.sleep(0.02); data=os.urandom(size//2)+bytes(size//2); t=one(kind,i,data,D+'\\entry-%d'%(i%3)); rows.append([b-a for a,b in zip(t,t[1:])]+[t[-1]-t[0]])
        print('PROBE %6d %-6s'%(size,kind),'open %5.0f write %5.0f rename %5.0f close %5.0f move %5.0f   all %5.0f us'%tuple(mid([r[j] for r in rows]) for j in range(6)))
for f in 'user32 gdi32 ole32 shell32 dwrite d3d11 dxgi mfplat hid setupapi imm32 winmm advapi32 ws2_32 bcrypt uiautomationcore dwmapi shcore windowscodecs xinput1_4 cfgmgr32'.split():
    t0=now(); h=k.LoadLibraryExW(f+'.dll',None,0x800); t1=now(); p=r'C:\Windows\System32\%s.dll'%f
    st=os.stat(p); t2=now(); h2=k.LoadLibraryExW(p,None,2|0x20); t3=now(); d=open(p,'rb'); d.read(4096); d.close(); t4=now()
    print('PROBE %-18s load %6.0f  stat %4.0f  as data %6.0f  opened and read %6.0f us, %d KB'%(f,t1-t0,t2-t1,t3-t2,t4-t3,st.st_size>>10), 'ok' if h else 'none')
