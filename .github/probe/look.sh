# on GitHub's Mac: programs built with no C compiler to be found
exec 2>&1
export NOX_CACHE_DIR=$HOME/noxc
R=$PWD; W=$HOME/w; mkdir -p $W/farm $W/old
now() { perl -MTime::HiRes=time -e 'printf "%d\n", time*1000'; }
sysctl -n machdep.cpu.brand_string; sw_vers -productVersion; xcrun --show-sdk-version
t=$(now); bin/nox build -O safe compiler/nox.nox -o $W/m1; echo "the compiler by itself: $(( $(now) - t )) ms"
mkdir -p $W/new/bin; cp -R lib $W/new/lib; cp $W/m1 $W/new/bin/nox; NEW=$W/new/bin/nox; cp $W/m1 bin/nox-new
git fetch -q --depth 1 origin errors-kept && git worktree add -q $W/old FETCH_HEAD
cp $W/m1 $W/old/bin/nox 2>/dev/null || { mkdir -p $W/old/bin; cp $W/m1 $W/old/bin/nox; }
( cd $W/old && bin/nox build -O safe compiler/nox.nox -o bin/nox-old ); OLD=$W/old/bin/nox-old; ls -la $OLD $NEW
for f in /bin/* /usr/bin/*; do ln -s $f $W/farm/ 2>/dev/null; done
for f in cc c++ gcc g++ clang clang++ cpp ld as xcrun xcodebuild xcode-select ar libtool c89 c99; do rm -f $W/farm/$f; done
echo "== hello with no C compiler"
cat > $W/hello.nox <<'X'
std := import("std.nox");
using std.prelude;

main := proc() {
    println("hello");
};
X
cd $W; for m in debug safe fast small; do rm -rf $NOX_CACHE_DIR; PATH=$W/farm NOX_LINK_REPORT=1 $NEW build -O $m hello.nox -o h-$m; ./h-$m; codesign -v h-$m && echo signed; done; otool -l h-debug | grep -A5 "BUILD_VERSION\|LOAD_DYLIB" | grep "minos\|sdk\|name"
echo "== times (ms, medians of 15)"
cat > t.py <<'X'
import subprocess,time,sys,os,shutil,statistics as st
N=15; W=os.environ["W"]; C=os.environ["NOX_CACHE_DIR"]
farm=dict(os.environ,PATH=W+"/farm")
bins=[("old",sys.argv[1],os.environ),("new",sys.argv[2],os.environ),("new, no cc",sys.argv[2],farm)]
def run(b,env,*w):
    t=time.time(); r=subprocess.run([b,*w],env=env,capture_output=True,text=True); d=(time.time()-t)*1000
    if r.returncode: print(b,w,r.stdout[-300:],r.stderr[-300:]); sys.exit(1)
    return d
src=open("hello.nox").read()
for mode in ("debug","fast"):
    got={n:([],[],[],[]) for n,_,_ in bins}
    for k in range(N):
        for n,b,env in bins:
            d=C+"-"+n.replace(" ","_").replace(",",""); e=dict(env,NOX_CACHE_DIR=d)
            shutil.rmtree(d,ignore_errors=True)
            open("hello.nox","w").write(src)
            got[n][0].append(run(b,e,"build","-O",mode,"hello.nox","-o","hh"))
            got[n][1].append(run(b,e,"build","-O",mode,"hello.nox","-o","hh"))
            open("hello.nox","w").write(src.replace("hello","hello %d"%k))
            got[n][2].append(run(b,e,"build","-O",mode,"hello.nox","-o","hh"))
            open("other.nox","w").write(src.replace("println","print"))
            got[n][3].append(run(b,e,"build","-O",mode,"other.nox","-o","hh2"))
    for n,_,_ in bins: print("%-6s %-11s from nothing %6.1f  unchanged %6.1f  edited %6.1f  another program %6.1f"%(mode,n,*[st.median(x) for x in got[n]]))
X
export W; python3 t.py $OLD $NEW
cd $R
echo "== growth (check, NOX_CACHE=off)"
( mkdir -p $W/gr; cd $W/gr; python3 $R/.github/probe/long.py; cat > t.py <<'X'
import subprocess,time,sys,statistics as st,os
e=dict(os.environ,NOX_CACHE="off")
def t(b,f):
    s=time.time(); r=subprocess.run([b,"check",f],env=e,capture_output=True); assert r.returncode==0,r.stderr[:300]; return (time.time()-s)*1000
got={}
for k in range(9):
    for b in sys.argv[1:]:
        for n in (1000,8000): got.setdefault((b,n),[]).append(t(b,"long%d.nox"%n))
for b in sys.argv[1:]: print(b[-12:], *["%d: %.0f (%.0f..%.0f)"%(n,st.median(got[b,n]),min(got[b,n]),max(got[b,n])) for n in (1000,8000)])
X
python3 t.py $OLD $NEW )
echo "== the seed, written here"
bin/nox-new c compiler/nox.nox -O fast -o $W/seed.c && shasum -a 256 $W/seed.c
echo "== the same bytes as on Linux?"
for m in debug fast; do bash .github/probe/all.sh $R bin/nox-new $m $W/o-$m > $W/all-$m.txt 2>&1; grep -c FAIL $W/all-$m.txt; ( cd $W/o-$m; shasum -a 256 *.bin | sort -k2 ) > $W/sums-$m; sort -k2 .github/probe/sums-$m | diff - $W/sums-$m | grep -c '^[<>]'; wc -l < $W/sums-$m; done
echo "== tests with no C compiler"
rm -rf $NOX_CACHE_DIR
cat > $W/one.sh <<'X'
l=$W/t-$(echo $1 | tr / _).log
PATH=$W/farm $W/new/bin/nox test $1 > $l 2>&1 || echo "FAILED $1: $(grep -m1 -i 'error\|failed\|panic' $l | cut -c1-160)"
X
ls tests/std/*.nox tests/lang/*.nox | xargs -P 3 -n 1 bash $W/one.sh
grep -h " passed, " $W/t-*.log | awk '{p+=$1; f+=$3} END {print p, "passed,", f, "failed"}'
echo "== headers"; bin/nox-new test tests/lang/macos_headers.nox | tail -3; bin/nox-new test --backend c tests/lang/macos_headers.nox | tail -3
echo "== done"
