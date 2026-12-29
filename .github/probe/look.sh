# on GitHub's Mac: is a library that is closed always gone?
exec 2>&1
export NOX_CACHE_DIR=$HOME/noxc
R=$PWD; W=$HOME/w; mkdir -p $W
sysctl -n machdep.cpu.brand_string; sw_vers -productVersion
bin/nox build -O safe compiler/nox.nox -o bin/nox-new; NEW=$R/bin/nox-new
cd $W; T=$R/tests/alone
for m in debug safe fast small; do $NEW build --shared -O $m $T/plugin.nox -o libplugin-$m.dylib; $NEW build -O $m $T/host.nox -o host-$m; done
cat > p.c <<'E'
#include <stdio.h>
#include <pthread.h>
#include <stdatomic.h>
static _Thread_local int seen = 5;
static _Thread_local char page[9000];
static int calls = 40;
static atomic_int total;
int plugin_run(unsigned long k, int (*says)(int)) { seen++; calls++; printf("plugin %lu: %d %d\n", k, seen, calls); fflush(stdout); return says(2 * seen); }
static void *count(void *n) { page[8000 + (long)n] = 1; seen += (int)(long)n + 1 - page[8000 + (long)n]; atomic_fetch_add(&total, seen); return 0; }
int plugin_threads(void) { pthread_t t[4]; for (long i = 0; i < 4; i++) pthread_create(&t[i], 0, count, (void *)i); for (int i = 0; i < 4; i++) pthread_join(t[i], 0); return atomic_load(&total); }
int plugin_item(unsigned long i) { static const int a[3] = {7, 8, 9}; return a[i]; }
E
cc -O2 -dynamiclib p.c -o libplugin-c.dylib
cat > h.c <<'E'
#include <stdio.h>
#include <pthread.h>
#include <dlfcn.h>
static int says(int n) { return n + 1000; }
static int (*run)(unsigned long, int (*)(int));
static void *apart(void *p) { (void)p; printf("apart: %d\n", run(2, says)); fflush(stdout); return 0; }
int main(int c, char **v) { (void)c; for (int i = 0; i < 2; i++) {
  void *h = dlopen(v[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
  run = (int (*)(unsigned long, int (*)(int)))dlsym(h, "plugin_run"); printf("%d\n", run(0, says)); fflush(stdout); printf("%d\n", run(1, says)); fflush(stdout);
  pthread_t t; pthread_create(&t, 0, apart, 0); pthread_join(t, 0);
  printf("threads: %d\n", ((int (*)(void))dlsym(h, "plugin_threads"))()); fflush(stdout);
  printf("item: %d\n", ((int (*)(unsigned long))dlsym(h, "plugin_item"))(2)); fflush(stdout);
  printf("closed: %d\n", dlclose(h) == 0); fflush(stdout); }
  return 0; }
E
cc -O2 h.c -o host-c
many() { # HOST PLUGIN N: how often the second time isn't like the first
  awk 'BEGIN{}' ; b=0; for i in $(seq $3); do ./$1 ./libplugin-$2.dylib > o.txt; n=$(wc -l < o.txt); head -$((n/2)) o.txt > o1; tail -$((n/2)) o.txt > o2; cmp -s o1 o2 || b=$((b+1)); done; echo "$1 $2: $b of $3 not unloaded"
}
for m in debug safe fast small; do many host-$m $m 150; done
many host-c c 300; many host-c small 150; many host-small c 150
echo "== with other work"
for i in 1 2 3 4; do (while :; do :; done) & done; P=$(jobs -p)
for m in debug small; do many host-$m $m 100; done; many host-c c 200
kill $P
echo "== what dyld says, a time it stayed"
for i in $(seq 200); do DYLD_PRINT_APIS=1 DYLD_PRINT_LIBRARIES=1 ./host-small ./libplugin-small.dylib > o.txt 2> e.txt; if grep -q " 8 44 \|\[41, 42, 43, 44\]" o.txt; then cat e.txt | tail -60; break; fi; done
echo "== a good one"; ./host-small ./libplugin-small.dylib > /dev/null; DYLD_PRINT_APIS=1 DYLD_PRINT_LIBRARIES=1 ./host-small ./libplugin-small.dylib 2>&1 >/dev/null | tail -40
echo "== fuzzing"
cd $R
for b in native c; do bin/nox run tests/run.nox -- --compiler bin/nox-new --backend $b -j 2 "nox test --fuzz" 2>&1 | tail -12; done
mkdir -p $W/farm $W/cr; for f in /bin/* /usr/bin/*; do ln -s $f $W/farm/ 2>/dev/null; done
for f in cc c++ gcc g++ clang clang++ cpp ld as xcrun xcodebuild xcode-select ar libtool c89 c99; do rm -f $W/farm/$f; done
cp $R/.github/probe/t.nox $R/.github/probe/j.nox $W/cr; cd $W/cr
for m in debug safe; do for t in segv deep leak; do rm -rf testdata; echo "-- $m $t"; PATH=$W/farm $NEW test t.nox --fuzz=8s --filter $t -O $m 2>&1 | grep -v "^ \|^$" | cut -c1-150 | tail -3; ls testdata/fuzz/* 2>/dev/null; done; done
for b in native c; do rm -rf testdata; $NEW test j.nox --fuzz=10s --backend $b 2>&1 | tail -3; done
for k in 1 2 3; do echo "" >> j.nox; perl -MTime::HiRes=time -e '$t=time; system(@ARGV); printf "%.0f ms\n", (time-$t)*1000' $NEW test j.nox --fuzz=1s 2>&1 | tail -1; done
NOX_CACHE=off perl -MTime::HiRes=time -e '$t=time; system(@ARGV); printf "from nothing %.0f ms\n", (time-$t)*1000' $NEW test j.nox --fuzz=1s 2>&1 | tail -1
NOX_CACHE=off perl -MTime::HiRes=time -e '$t=time; system(@ARGV); printf "from nothing, through C %.0f ms\n", (time-$t)*1000' $NEW test j.nox --fuzz=1s --backend c 2>&1 | tail -1
for s in 31 32; do python3 $R/.github/probe/fzed.py $NEW $s 25 2>&1 | tail -3 | cut -c1-400; done
