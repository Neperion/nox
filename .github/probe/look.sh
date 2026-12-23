set -x
sysctl -n hw.ncpu machdep.cpu.brand_string; sw_vers
which -a gcc cc clang ld; echo "TMPDIR $TMPDIR"
echo 'int main(void){return 0;}' > /tmp/h.c; cc -c /tmp/h.c -o /tmp/h.o; : > /tmp/none.o
F="-std=gnu11 -fwrapv -fno-strict-aliasing -ffp-contract=off -Wno-unused-label -Wno-unused-variable -Wno-attributes -Wno-parentheses-equality"
gcc $F -O0 -g -fno-eliminate-unused-debug-types -### /tmp/none.o -o nox-program -lm
gcc $F -O3 -### /tmp/none.o -o nox-program -lm
gcc $F -O3 -### /tmp/h.o -o nox-program -lm
export NOX_LINK_REPORT=1
cat > /tmp/tl.nox <<'N'
std := import("std.nox");
using std.prelude;
Thread := std.thread.Thread;
static.thread mine: i32 = 5;
static.thread zero: [10]u64 = undefined;
static.thread name: *str = "start"&;
add := proc(to: *mut i32) { mine += 1; zero[3] += 2; to* += mine + i32.truncate(zero[3]) + i32.truncate(name.len); };
main := proc() {
    x: i32 = 1;
    t := Thread.spawn(std.heap.allocator, add, (x mut&,)).ok orelse return;
    t.join();
    println(f"{x} {mine} {zero[3]} {name}");
};
N
bin/nox build /tmp/tl.nox -o /tmp/tl0 2>&1 | tee /tmp/said
if grep -q "linked by the C" /tmp/said; then
# (the rest with a compiler that shows the plain command, to see the linker at work all the same)
mkdir -p /tmp/ccw; cat > /tmp/ccw/gcc <<'N'
#!/bin/bash
case " $* " in *" -### "*) for a in "$@"; do case $a in *.o) h=$a;; esac; done
/usr/bin/gcc -### /tmp/h.o -o nox-program -lm 2>&1 | sed "s#/tmp/h.o#$h#" >&2; exit 0;; esac
exec /usr/bin/gcc "$@"
N
chmod +x /tmp/ccw/gcc; export PATH=/tmp/ccw:$PATH; rm -rf ~/.cache/nox ~/Library/Caches/nox; bin/nox build /tmp/tl.nox -o /tmp/tl0
fi
cat > /tmp/side.c <<'N'
#include <stdio.h>
#include <string.h>
static __thread int calls; extern int side_of(int); const char *names[] = {"one","two","three"}; static int table[300]; int big_common[50];
double scale(double x) { return x * 1.2345 + 3.0; }
__attribute__((constructor)) static void early(void) { table[5] = 7; }
int from_c(int n) { calls++; switch (n) { case 0: return 5; case 1: return side_of(3); case 2: return (int)strlen(names[n]); case 3: return puts("three!"); case 4: return printf("%d %s\n", n, names[1]); case 5: return table[5]; case 6: return 11; case 7: return 1; } table[n % 300] += calls; return table[n % 300]; }
int (*pick(int k))(int) { return k ? from_c : side_of; }
N
cat > /tmp/wc.nox <<'N'
std := import("std.nox");
using std.prelude;
c := import("c");
extern from_c: proc(n: c.int) -> c.int;
extern pick: proc(k: c.int) -> *proc(n: c.int) -> c.int;
extern scale: proc(x: f64) -> f64;
extern side_of := proc(n: c.int) -> c.int { return n * 100; };
main := proc() { for k: c.int in 0..12 { println(f"{k} {from_c(k)}"); } println(f"{pick(0)*(4)} {pick(1)*(500)} {scale(2.5)}"); };
N
for m in debug safe fast small; do bin/nox build /tmp/wc.nox /tmp/side.c -O $m --backend native -o /tmp/wc-$m && /tmp/wc-$m | md5; echo "exit $?"; codesign --verify --strict --verbose=4 /tmp/wc-$m; done; NOX_LINK=cc bin/nox build /tmp/wc.nox /tmp/side.c --backend native -o /tmp/wc-cc && /tmp/wc-cc | md5; dyld_info -validate_only /tmp/wc-debug
for m in debug safe fast small; do bin/nox build /tmp/tl.nox -O $m --backend native -o /tmp/tl-$m && /tmp/tl-$m; echo "exit $?"; codesign --verify --strict --verbose=4 /tmp/tl-$m; done
otool -l /tmp/tl-debug | grep -A6 "LC_UUID\|LC_BUILD\|LC_MAIN\|LC_LOAD_DYLIB"; codesign -dvvv /tmp/tl-debug; dyld_info -validate_only /tmp/tl-debug; dyld_info -fixups -exports /tmp/tl-debug | tail -40; nm -m /tmp/tl-debug | tail -20; nm /tmp/tl-debug | wc -l
cp /tmp/tl-debug /tmp/st; strip /tmp/st; echo "strip $?"; codesign -f -s - /tmp/st; echo "codesign $?"; /tmp/st; echo "exit $?"
cp /tmp/tl-debug /tmp/rp; install_name_tool -add_rpath /tmp/x /tmp/rp; echo "rpath $?"; /tmp/rp; echo "exit $?"
xcrun objdump --macho --unwind-info /tmp/tl-debug | head -30
lldb -b -o "breakpoint set -n nox_std_panic" -o run -o bt -o quit bin/nox -- run /tmp/none.nox 2>&1 | tail -8
R="bin/nox run tests/run.nox -- --backend native"
bin/nox run tests/run.nox -- --backend native "made without compiling C" 2>&1 | tail -5
for p in null_pointer stack_overflow thread_stack_overflow fiber_stack_overflow user_panic write_after_free_page; do bin/nox run tests/panics/$p.nox --backend native; echo "exit $?"; done
bin/nox run tests/run.nox -- --backend native "programs linked here" 2>&1 | cut -c1-1500 | tail -30

echo "=== suite"
$R "C files kept" 2>&1 | cut -c1-1500 | tail -10
$R "builds skipped" 2>&1 | cut -c1-1500 | tail -30
time $R "tests/" 2>&1 | grep -v ^PASS | cut -c1-600 | tail -80
grep -rn "linked by the C" /tmp/*.log 2>/dev/null | head
unset NOX_LINK_REPORT
echo "=== times"
for i in 1 2 3 4 5; do rm -rf /tmp/nc; NOX_CACHE_DIR=/tmp/nc NOX_TIME=1 /usr/bin/time bin/nox build /tmp/tl.nox -o /tmp/tl 2>&1 | grep -v "^time:  " ; done
cat /dev/null > /tmp/edits; N="bin/nox"; $N build compiler/nox.nox -O safe -o bin/nox-s; N=bin/nox-s
for k in own cc; do [ $k = cc ] && export NOX_LINK=cc; for m in debug safe; do for i in 1 2 3 4 5 6; do echo "// $i $k $m" >> compiler/ir.nox; echo "== $k $m $i"; NOX_TIME=1 NOX_CACHE_DIR=/tmp/nc2 /usr/bin/time $N build compiler/nox.nox -O $m -o /tmp/nx 2>&1 | grep -v "^time:  "; done; ls -la /tmp/nx; /tmp/nx --version; done; done; unset NOX_LINK
for i in 1 2 3 4 5; do NOX_CACHE_DIR=/tmp/nc4 /usr/bin/time $N build /tmp/tl.nox -o /tmp/tl4; echo "// $i" >> /tmp/tl.nox; done
for i in 1 2 3 4 5; do NOX_CACHE_DIR=/tmp/nc5 NOX_REUSE_REPORT=1 /usr/bin/time $N build /tmp/wc.nox /tmp/side.c -o /tmp/wc5 2>&1 | grep "C files\|real\|linked"; echo "// $i" >> /tmp/wc.nox; done
S=$(xcrun --show-sdk-path); head -c 700 $S/usr/lib/libSystem.tbd; ls -la $S/usr/lib/libSystem*
