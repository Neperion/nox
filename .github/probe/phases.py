# phases.py REPO N MODE BIN..: builds of the compiler after an edit, the compilers in turns (each second round backwards): the middle ms of each phase NOX_TIME prints
import sys,os,shutil,subprocess,time,re,collections
repo,N,mode,bs=os.path.abspath(sys.argv[1]),int(sys.argv[2]),sys.argv[3],[os.path.abspath(b) for b in sys.argv[4:]]
W=os.path.abspath(os.environ.get('WORK','ph')); F,H=os.environ.get('FILE','compiler/text.nox'),os.environ.get('HEAD_','lossy := proc'); res=[collections.defaultdict(list) for b in bs]; order=[]
for k,b in enumerate(bs):
    d=f'{W}/{k}'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    for x in 'compiler','lib': shutil.copytree(f'{repo}/{x}',f'{d}/{x}')
o=open(f'{repo}/{F}',newline='').read(); p=o.index('\n'+H); j=o.index('{\n',p)+2; time.sleep(2.5)
for i in range(N+3):
    for k,b in (list(enumerate(bs)) if i%2 else list(enumerate(bs))[::-1]):
        d=f'{W}/{k}'
        if i==1 and os.environ.get('FIELD'):      # FIELD='FILE|line|line with a field after it': a struct gets a field at the first edit
            f,x,y=os.environ['FIELD'].split('|'); t=open(f'{d}/{f}',newline='').read(); assert x in t; open(f'{d}/{f}','w',newline='').write(t.replace(x,x+'\n'+y,1))
        open(f'{d}/{F}','w',newline='').write(o if i==0 else o[:j]+f'    _ = {i};\n'+o[j:])
        a=[b,'check','compiler/nox.nox'] if mode=='check' else [b,'build','compiler/nox.nox','-O',mode,'-o','x.exe']
        s=time.perf_counter(); r=subprocess.run(a,cwd=d,env=dict(os.environ,NOX_CACHE_DIR=d+'/cc',NOX_TIME='1'),capture_output=True); e=(time.perf_counter()-s)*1000
        if r.returncode: print(r.stderr[-400:]); sys.exit(1)
        if i<3: continue
        got=collections.defaultdict(float); got['ALL']=e
        for l in r.stderr.decode(errors='replace').split('\n'):
            m=re.search(r'([\d.]+) ms',l)
            if l.startswith('time:') and m: got[re.sub(r'\d+','#',l[5:m.start()]+l[m.end():]).strip()[:70]]+=float(m[1])
        for q,v in got.items():
            if q not in order: order.append(q)
            res[k][q].append(v)
print(mode,F,*[os.path.basename(b) for b in bs])
for q in order:
    v=[(sorted(x[q])[len(x[q])//2] if x[q] else 0) for x in res]
    if max(v)>.4: print('  '+q.ljust(72),*['%8.1f'%x for x in v])
