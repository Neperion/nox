# wt10.py N: first builds of the compiler with so many twins: wall, and user, kernel time and page faults of all processes together (a job); time lines; with the virus protection off
import subprocess,sys,os,time,shutil,platform,ctypes
N=int(sys.argv[1]); W=os.name=='nt'; X='.exe' if W else ''; R=os.path.abspath('../nt'); shutil.rmtree(R,ignore_errors=True)
shutil.copytree('lib',R+'/lib'); shutil.copytree('compiler',R+'/compiler'); os.makedirs(R+'/bin'); B=R+'/bin/nox'+X; shutil.copy('bin/new'+(X or '.lin'),B); os.chmod(B,0o755)
print(platform.platform(),os.cpu_count(),flush=True)
if W:
    k=ctypes.WinDLL('kernel32')
    class ACC(ctypes.Structure): _fields_=[('user',ctypes.c_longlong),('kernel',ctypes.c_longlong),('pu',ctypes.c_longlong),('pk',ctypes.c_longlong),('faults',ctypes.c_uint),('procs',ctypes.c_uint),('act',ctypes.c_uint),('term',ctypes.c_uint)]+[('io%d'%i,ctypes.c_ulonglong) for i in range(6)]
    k.CreateJobObjectW.restype=ctypes.c_void_p; k.CreateJobObjectW.argtypes=[ctypes.c_void_p]*2; k.AssignProcessToJobObject.argtypes=[ctypes.c_void_p]*2; k.QueryInformationJobObject.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p]; k.CloseHandle.argtypes=[ctypes.c_void_p]
    nt=ctypes.WinDLL('ntdll'); nt.NtResumeProcess.argtypes=[ctypes.c_void_p]
def one(args,env,out=False):
    shutil.rmtree(R+'/cache',ignore_errors=True); e=dict(os.environ,NOX_CACHE_DIR=R+'/cache',**env)
    s=time.perf_counter()
    if out:
        r=subprocess.run([B]+args,cwd=R,env=e,capture_output=True); return (r.stdout+r.stderr).decode(errors='replace').replace('\r','')
    if W:
        j=k.CreateJobObjectW(None,None); p=subprocess.Popen([B]+args,cwd=R,env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=4); k.AssignProcessToJobObject(j,int(p._handle)); nt.NtResumeProcess(int(p._handle))
        p.wait(); t=(time.perf_counter()-s)*1000; a=ACC(); k.QueryInformationJobObject(j,8,ctypes.addressof(a),ctypes.sizeof(a),None); k.CloseHandle(j)
        return t,a.user/1e4,a.kernel/1e4,a.faults,a.procs,a.io3>>20,a.io4>>20,a.io0,a.io1,a.io2
    p=subprocess.Popen([B]+args,cwd=R,env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); _,st,u=os.wait4(p.pid,0); return (time.perf_counter()-s)*1000,u.ru_utime*1e3,u.ru_stime*1e3,u.ru_minflt,0,0,0,0,0,0
C='compiler/nox.nox'; CH=['check',C]; D=['build',C,'-o','c.exe']
def rows(tag,ms,n):
    for name,A in (('check',CH),('debug',D)):
        for m in ms:
            T=sorted(one(A,{'NOX_APART':m}) for i in range(n)); print('TIMES',tag,name,'%-3s'%m,'wall %d user %d kernel %d ms faults %d procs %d read %d MB written %d MB ops %d %d %d'%T[len(T)//2],flush=True)
rows('',('0','2t','3t','4t'),N)
for m in ('0','3t'):
    print('TIMES line',m); print('\n'.join('TIMES   '+l[:150] for l in one(D,{'NOX_TIME':'1','NOX_APART':m},True).split('\n') if 'time:' in l),flush=True)
if W:
    r=subprocess.run(['powershell','-Command','Set-MpPreference -DisableRealtimeMonitoring $true; Start-Sleep 3; (Get-MpComputerStatus).RealTimeProtectionEnabled'],capture_output=True); print('TIMES protection on:',r.stdout.decode().strip(),r.stderr.decode()[:200].strip())
    rows('unguarded',('0','3t'),N)
