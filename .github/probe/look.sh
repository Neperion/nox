# on GitHub's Mac: libraries built with no C compiler to be found
exec 2>&1
export NOX_CACHE_DIR=$HOME/noxc
R=$PWD; W=$HOME/w; mkdir -p $W/farm $W/old
sysctl -n machdep.cpu.brand_string; sw_vers -productVersion
bin/nox build -O safe compiler/nox.nox -o bin/nox-new
git fetch -q --depth 1 origin mac-alone && git worktree add -q $W/old FETCH_HEAD
mkdir -p $W/old/bin; cp bin/nox-new $W/old/bin/nox; ( cd $W/old && bin/nox build -O safe compiler/nox.nox -o bin/nox-old ); OLD=$W/old/bin/nox-old; NEW=$R/bin/nox-new
echo "== the tests"
for b in native c; do bin/nox run tests/run.nox -- --compiler bin/nox-new --backend $b -j 3 "libraries made" "tests/lib" "without a C compiler" 2>&1 | tail -30; done
echo "== by hand"
for f in /bin/* /usr/bin/*; do ln -s $f $W/farm/ 2>/dev/null; done
for f in cc c++ gcc g++ clang clang++ cpp ld as xcrun xcodebuild xcode-select ar libtool c89 c99; do rm -f $W/farm/$f; done
cd $W; T=$R/tests/alone
for m in debug safe fast small; do
  for f in first second plugin; do PATH=$W/farm NOX_LINK_REPORT=1 $NEW build --lib -O $m $T/$f.nox -o lib$f-$m.a; PATH=$W/farm NOX_LINK_REPORT=1 $NEW build --shared -O $m $T/$f.nox -o lib$f-$m.dylib; dyld_info -validate_only lib$f-$m.dylib; done
  cc $T/both.c libfirst-$m.a libsecond-$m.a -o both-$m && ./both-$m | tail -1; cc $T/both.c libfirst-$m.dylib libsecond-$m.dylib -o both2-$m && ./both2-$m | tail -1
  cc -Wl,-ld_classic $T/both.c libfirst-$m.a libsecond-$m.a -o both3-$m 2>/dev/null && ./both3-$m | tail -1
  $NEW build -O $m $T/host.nox -o host-$m; ./host-$m ./libplugin-$m.dylib | md5; codesign -v libplugin-$m.dylib && echo signed
done
otool -L libplugin-debug.dylib; nm -gU libplugin-debug.dylib; dyld_info -validate_only libplugin-debug.dylib 2>&1 | tail -3; nm -s __TEXT __text libfirst-debug.a 2>/dev/null | head -5; ar t libfirst-debug.a; ranlib libfirst-debug.a && echo ranlib; 
echo "== leaks and threads"; cat > dl.c <<'X'
#include <dlfcn.h>
#include <stdio.h>
#include <pthread.h>
static int (*run)(unsigned long, int (*)(int));
static int says(int n) { return n; }
static void *th(void *p) { (void)p; run(2, says); return 0; }
int main(int c, char **v) { (void)c; for (int i = 0; i < 50; i++) { void *h = dlopen(v[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
  run = (int (*)(unsigned long, int (*)(int)))dlsym(h, "plugin_run"); run(0, says); pthread_t t; pthread_create(&t, 0, th, 0); pthread_join(t, 0); ((int (*)(void))dlsym(h, "plugin_threads"))(); if (dlclose(h)) return 2; }
  puts("fifty times"); return 0; }
X
cc dl.c -o dl && for m in debug fast; do ./dl ./libplugin-$m.dylib | tail -2; done
echo "== done"
