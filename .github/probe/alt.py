# alt.py PROJ FILE N MODE[,..] TARGET|- BIN..: ms of a check or build after an edit of main, compilers in turns
import subprocess,time,sys,os,shutil,statistics as st
proj,f,N,modes,target=sys.argv[1:6]; bins=sys.argv[6:]; W=os.environ.get('WORK','/tmp/q/wt/mac/altw'); shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
SRC=os.environ.get('SRC','/tmp/q/wt/mac/wui')
for x in os.environ.get('DIRS','lib media gpu ui http hello').split(): shutil.copytree(SRC+'/'+x,W+'/'+x,symlinks=True)
H=W if os.path.exists(W+'/lib') else W+'/'+proj; os.makedirs(H+'/bin',exist_ok=True); bins=[shutil.copy(b,H+'/bin') for b in bins]; os.chdir(W+'/'+proj); o=open(f,encoding='utf-8').read(); p=o.index('\nmain := proc'); j=o.index('{\n',p)+2; tg=[] if target=='-' else ['--target',target]
for mode in modes.split(','):
    t={b:[] for b in bins}
    for i in range(int(N)+2):
        text=o if i==0 else o[:j]+f'    odd_one: u32 = {7**(i%9)*(i+3)}; _ = odd_one;\n'+o[j:]
        open(f,'w',newline='\n',encoding='utf-8').write(text); time.sleep(float(os.environ.get('PAUSE','2.2')))
        for b in (bins if i%2 else bins[::-1]):
            env=dict(os.environ,NOX_CACHE_DIR=W+'/cc-'+str(bins.index(b)),NOX_CACHE_SIZE='1500')
            cmd=[b,'check',f] if mode=='check' else [b,'build','-O',mode,f,'-o',W+'/out-'+str(bins.index(b))+'.exe']
            s=time.perf_counter(); r=subprocess.run(cmd+tg,capture_output=True,env=env); s=time.perf_counter()-s
            if r.returncode: print(r.stderr.decode()[-600:]); sys.exit(1)
            if i>1: t[b].append(s*1000)
    print(proj,mode,target,*(f'{os.path.basename(b)} {st.median(v):.1f} ({min(v):.1f})' for b,v in t.items()),flush=True)
