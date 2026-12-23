set -x
sysctl -n hw.ncpu machdep.cpu.brand_string; sw_vers; cc --version; ld -v 2>&1 | head -5
export NOX_LINK_REPORT=1
R="bin/nox run tests/run.nox -- --backend native"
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
for m in debug safe fast small; do bin/nox build /tmp/tl.nox -O $m --backend native -o /tmp/tl && /tmp/tl; done
bin/nox run tests/run.nox -- --backend native "made without compiling C" 2>&1 | tail -5
for t in thread_kinds threads statics; do [ -f tests/lang/$t.nox ] && bin/nox test tests/lang/$t.nox --backend native; done
for p in null_pointer stack_overflow thread_stack_overflow fiber_stack_overflow user_panic write_after_free_page; do bin/nox run tests/panics/$p.nox --backend native; echo "exit $?"; done
$R "tests/panics/" 2>&1 | tail -30
$R "tests/lang/" 2>&1 | grep -v ^PASS | tail -60
$R "tests/std/" 2>&1 | grep -v ^PASS | tail -40
unset NOX_LINK_REPORT
echo "=== times"
for i in 1 2 3 4 5; do rm -rf /tmp/nc; NOX_CACHE_DIR=/tmp/nc NOX_TIME=1 /usr/bin/time bin/nox build /tmp/tl.nox -o /tmp/tl 2>&1 | grep -v "^time:  " ; done
for i in 1 2 3; do NOX_TIME=1 NOX_CACHE_DIR=/tmp/nc2 /usr/bin/time bin/nox build compiler/nox.nox -o /tmp/nx 2>&1 | grep -v "^time:  "; echo "// $i" >> compiler/ir.nox; done
echo "=== link"
cc -### /tmp/x.o -o /tmp/x 2>&1 | head; echo 'int main(void){return 0;}' > /tmp/h.c; cc -c /tmp/h.c -o /tmp/h.o; cc -### /tmp/h.o -o /tmp/h
time cc /tmp/h.o -o /tmp/h
S=$(xcrun --show-sdk-path); echo $S; ls -la $S/usr/lib/libSystem* $S/usr/lib/system | head -60; head -c 1500 $S/usr/lib/libSystem.tbd; grep -c . $S/usr/lib/libSystem.tbd
otool -l /tmp/h; codesign -dvvv /tmp/h; dyld_info -fixups -exports -imports /tmp/tl | head -40
otool -l /tmp/tl | head -200
echo "=== sample"; gzip -9 < /tmp/h | base64; echo "=== end"
echo "=== sample2"; bin/nox build /tmp/tl.nox -O small --backend native -o /tmp/tls; ls -la /tmp/tls; gzip -9 < /tmp/tls | base64; echo "=== end"
