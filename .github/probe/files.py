import os,time,shutil,threading,queue,subprocess
D=os.path.abspath('../ft'); N=640; B=os.urandom(150000)
def fresh(): shutil.rmtree(D,ignore_errors=True); os.makedirs(D)
def par(n,f,items):
    q=queue.Queue(); [q.put(i) for i in items]
    def go():
        while True:
            try: i=q.get_nowait()
            except queue.Empty: return
            f(i)
    t=[threading.Thread(target=go) for _ in range(n)]; [x.start() for x in t]; [x.join() for x in t]
def many(i):
    p=D+'/%064d'%i
    with open(p+'.tmp','wb',buffering=0) as f: f.write(B)
    os.replace(p+'.tmp',p)
def direct(i):
    with open(D+'/%064d'%i,'wb',buffering=0) as f: f.write(B)
def pack(k):
    p=D+'/pack%d'%k
    with open(p+'.tmp','wb',buffering=0) as f:
        for i in range(N//4): f.write(B)
    os.replace(p+'.tmp',p)
def rd(i): open(D+'/%064d'%i,'rb',buffering=0).read()
def rdp(k):
    f=os.open(D+'/pack%d'%k,os.O_RDONLY|getattr(os,'O_BINARY',0))
    for i in range(50): os.lseek(f,i*150000,0); os.read(f,150000)
    os.close(f)
def t(name,f):
    v=[]
    for _ in range(3): s=time.perf_counter(); f(); v.append((time.perf_counter()-s)*1000)
    print('TIMES files',name,'%.0f %.0f %.0f'%tuple(v),flush=True)
def W(g): fresh(); s=time.perf_counter(); g(); return (time.perf_counter()-s)*1000
def tw(name,g): print('TIMES files',name,' '.join('%.0f'%W(g) for _ in range(3)),flush=True)
tw('640 tmp+rename, 3 threads',lambda: par(3,many,range(N)))
tw('640 direct, 3 threads',lambda: par(3,direct,range(N)))
tw('640 tmp+rename, 1 thread',lambda: par(1,many,range(N)))
tw('4 packs, 1 thread',lambda: par(1,pack,range(4)))
tw('4 packs, 4 threads',lambda: par(4,pack,range(4)))
fresh(); par(3,many,range(N)); t('read 200, 4 threads',lambda: par(4,rd,range(200)))
fresh(); par(3,pack,range(4)); t('read 200 of 4 packs, 4 threads',lambda: par(4,rdp,range(4)))
fresh(); par(3,many,range(N)); t('listing',lambda: list(os.scandir(D)))
if os.name=='nt': print(subprocess.run(['powershell','-c','Get-MpComputerStatus | Select RealTimeProtectionEnabled,AntivirusEnabled,OnAccessProtectionEnabled | Format-List; (Get-MpPreference).ExclusionPath'],capture_output=True,text=True).stdout)
