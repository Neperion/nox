# fzed.py BIN SEED EDITS [TARGET]: a program edited at random, built for `nox test --fuzz`: what a build with a cache makes against one from nothing
import random,subprocess,sys,os,hashlib,shutil
b,seed,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); target=sys.argv[4:5]
rnd=random.Random(seed); d='/tmp/q/pic/fz2/ed/w%d'%seed; shutil.rmtree(d,ignore_errors=True); os.makedirs(d); os.chdir(d)
procs=[dict(k=rnd.randrange(100),ex=rnd.random()<.4,kind=rnd.randrange(10),mod=rnd.randrange(2),id=i) for i in range(12)]
nxt=12
def body(p):
    k=p['k']; i=p['id']
    call=[q for q in procs if q['mod']==p['mod'] and q['id']<i]
    more='' if not call else ' +%% 1' and ''
    c='' 
    if call:
        q=call[k%len(call)]; c='    n = x%d(n & 1023);\n'%q['id']
    return {0:c+'    return n + %d;\n'%k,
     1:c+'    seen%d += n & 255;\n    return seen%d + %d;\n'%(p['mod'],p['mod'],k),
     2:c+'    println(f"at %d: {n}");\n    return n;\n'%k,
     3:c+'    xs: [16]i32 = undefined;\n    for x: in xs mut&, j: in 0.. {\n        x* = i32.truncate(j) * %d;\n    }\n    return xs[usize.truncate(u32.bitcast(n & 15))] + (n & 7);\n'%k,
     4:c+'    a := std.heap.allocator;\n    s := f"{n} %d".allocate(a).ok orelse return %d;\n    defer a.free(s);\n    return i32.truncate(s.len);\n'%(k,k),
     5:c+'    total%d += 1;\n    return total%d * (n & 3) + %d;\n'%(p['mod'],p['mod'],k),
     6:c+'    if n > %d {\n        seen%d += 1;\n        return 3;\n    }\n    switch n {\n        1 do { return 7 }\n        2 do { return 9 }\n        3 do { return 11 }\n        4, 5 do { return 13 }\n        7 do { return %d }\n        else { return n * 2 }\n    }\n    return 0;\n'%(k*7,p['mod'],k),
     7:c+'    k: i32 = 0;\n    while k < n & 31 {\n        k += 1;\n        if k == %d {\n            break;\n        }\n    }\n    return k;\n'%k,
     8:c+'    a := std.heap.allocator;\n    s := f"{n}".allocate(a).ok orelse return 1;\n    defer a.free(s);\n    return 5 if s.eq("%d"&) else 6;\n'%k,
     9:c+'    f := proc(x: i32) -> i32 {\n        return x if x < %d else -x;\n    };\n    g := proc(x: i32) -> i32 {\n        return 4 if x == %d and x != 3 else 5;\n    };\n    return f(n) + g(n);\n'%(k,k)}[p['kind']]
def write():
    for m,f in ((0,'main.nox'),(1,'part.nox')):
        t='std := import("std.nox");\nusing std.prelude;\n'
        if m==0: t+='part := import("part.nox");\ntest_main := proc() -> Result(Error) {\n    try std.testing.expect(part.any(3) > 0);\n    return .ok;\n};\n'
        else: t+='export { any }\n\nany := proc(v: i32) -> i32 { return v + total1; };\n'
        t+='static.thread seen%d: i32 = %d;\nstatic total%d: i32 = 3;\n'%(m,7,m)
        for p in procs:
            if p['mod']==m: t+=('extern ' if p['ex'] else '')+'x%d := proc(v: i32) -> i32 {\n    n := v;\n'%p['id']+body(p)+'};\n\n'
        if m==0: t+='test_all := proc() -> Result(Error) {\n    n: i32 = 0;\n'+''.join('    n += x%d(%d) & 1023;\n'%(p['id'],p['id']) for p in procs if p['mod']==0)+'    println(f"{n}");\n    return .ok;\n};\n'
        else: t=t.replace('return v + total1;','return v + total1'+''.join(' + (x%d(v) & 1023)'%p['id'] for p in procs if p['mod']==1)+';')
        open(f,'w').write(t)
def run(kind,mode,env,out):
    r=subprocess.run([b,'test','main.nox','--fuzz=1s','-O',mode,'-o','out/'+out]+(['--target',target[0]] if target else []),env={**os.environ,**env},capture_output=True,text=True,stdin=subprocess.DEVNULL)
    if not os.path.exists('out/'+out): return r.stderr
    x=open('out/'+out,'rb').read(); os.remove('out/'+out); return hashlib.sha1(x).hexdigest()
os.makedirs('out'); bad=0
write()
for k in range(n):
    for _ in range(rnd.choice((1,1,2,4))):
        w=rnd.randrange(6); p=rnd.choice(procs)
        if w<2: p['k']=rnd.randrange(100)
        elif w==2: p['ex']=not p['ex']
        elif w==3: p['kind']=rnd.randrange(10)
        elif w==4: procs.insert(rnd.randrange(len(procs)),dict(k=rnd.randrange(100),ex=rnd.random()<.4,kind=rnd.randrange(10),mod=rnd.randrange(2),id=nxt)); nxt+=1
        elif len(procs)>4:
            procs.remove(p)
    write()
    kind=rnd.choice(('--lib','--shared')); mode=rnd.choice(('debug','debug','safe','fast','small'))
    x=run(kind,mode,{'NOX_CACHE_DIR':d+'/cache'},'l.o1'); y=run(kind,mode,{'NOX_CACHE':'off'},'l.o1')
    if x!=y:
        bad+=1; print('DIFFERENT',seed,k,kind,mode,x[:300],'|',y[:300]); shutil.copytree('.', '/tmp/q/pic/fz2/ed/bad-%d-%d'%(seed,k),dirs_exist_ok=True); break
    if len(x)!=40: print('refused',seed,k,x[:400]); break
print('seed',seed,'edits',k+1,'bad',bad)
