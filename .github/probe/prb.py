# prb.py PROBE EXE: middle times of probe.nox's ways; EXE is the program that is in the file before
import subprocess,sys,os,time,shutil,collections
P,E=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); W='C:/t/prb' if os.name=='nt' else '/tmp/q/wt/prb/w'
shutil.rmtree(W,ignore_errors=True); os.makedirs(W); os.chdir(W)
def go(what,mb,before,N=11):
    S=collections.OrderedDict()
    for k in range(N):
        if before:
            for f in ('w.exe',):
                if os.path.exists(f): os.remove(f)
            shutil.copyfile(E,'w.exe')
            if before=='run': subprocess.run(['./w.exe' if os.name=='nt' else 'true','version'],stdout=subprocess.DEVNULL)
            time.sleep(0.4)
        p=time.perf_counter(); q=subprocess.Popen([P,what,str(mb)],stdout=subprocess.PIPE,text=True); o=q.stdout.read().split('\n')
        e=time.perf_counter(); q.wait(); z=time.perf_counter()
        for l in o:
            w=l.strip().split(' ',2)
            if w[0]=='MARK' and len(w)>2: S.setdefault(w[2],[]).append(int(w[1])/1000)
        S.setdefault('end',[]).append((z-e)*1000); S.setdefault('all',[]).append((z-p)*1000)
        if before=='run' or before:
            p=time.perf_counter(); 
            if what in ('new','over','map','map4') : open('w.exe','rb').read(100); S.setdefault('(first open after)',[]).append((time.perf_counter()-p)*1000)
    print('TIMES',what,mb,before or '','; '.join('%s %.1f'%(k,sorted(v)[len(v)//2]) for k,v in S.items()),flush=True)
for w in 'fill','ahead','free','free4': go(w,200,None)
go('fill',1,None)
for b in 'there','run':
    for w in 'new','over','map','map4': go(w,24,b)
