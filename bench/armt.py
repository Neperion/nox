import subprocess,sys,time,os,shutil,statistics as st
names=sys.argv[1:]
HELLO='std := import("std.nox");\n\nmain := proc() {\n    std.println("hello %d");\n};\n'
def run(n,args,cache,**kw):
    env=dict(os.environ,NOX_CACHE_DIR=os.path.abspath(cache)); env.update(kw)
    t=time.perf_counter(); r=subprocess.run(['cc/%s/bin/nox'%n]+args,capture_output=True,text=True,env=env); d=time.perf_counter()-t
    if r.returncode: print(n,args,r.returncode,(r.stdout+r.stderr)[-600:]); 
    return d*1000
res={}
def note(w,n,v): res.setdefault(w,{}).setdefault(n,[]).append(v)
for k in range(15):
    for n in names:
        shutil.rmtree('c-'+n,ignore_errors=True); os.makedirs('w-'+n,exist_ok=True); f='w-%s/hello.nox'%n; o='w-%s/hello'%n
        open(f,'w').write(HELLO%k)
        note('hello, nothing kept',n,run(n,['build',f,'-o',o],'c-'+n))
        note('hello again, nothing changed',n,run(n,['build',f,'-o',o],'c-'+n))
        open(f,'w').write(HELLO%(k+100))
        note('hello after an edit',n,run(n,['build',f,'-o',o],'c-'+n))
        shutil.rmtree('c-'+n,ignore_errors=True)
        note('hello -O fast, nothing kept',n,run(n,['build',f,'-O','fast','-o',o+'f'],'c-'+n))
        t=time.perf_counter()
        for _ in range(20): subprocess.run([o],stdout=subprocess.DEVNULL)
        note('running hello',n,(time.perf_counter()-t)*50)
for k in range(5):
    for n in names:
        shutil.rmtree('c-'+n,ignore_errors=True)
        note('compiler, debug, nothing kept',n,run(n,['build','cc/compiler/nox.nox','-o','w-%s/n'%n],'c-'+n))
        s=open('cc/compiler/lexer.nox').read(); open('cc/compiler/lexer.nox','w').write(s+'\n// %d\n'%k)
        note('compiler, debug, a comment',n,run(n,['build','cc/compiler/nox.nox','-o','w-%s/n'%n],'c-'+n))
        open('cc/compiler/lexer.nox','w').write(s)
        shutil.rmtree('c-'+n,ignore_errors=True)
        note('compiler, -O fast, nothing kept',n,run(n,['build','cc/compiler/nox.nox','-O','fast','-o','w-%s/nf'%n],'c-'+n))
print('%-34s'%'== median ms (least)',*['%16s'%n for n in names])
for w in res: print('%-34s'%w,*['%9.1f (%.1f)'%(st.median(res[w][n]),min(res[w][n])) for n in names])
for n in names: print(n,'hello',os.path.getsize('w-%s/hello'%n),'fast',os.path.getsize('w-%s/hellof'%n),'compiler',os.path.getsize('w-%s/nf'%n))
