set -x
sysctl -n hw.ncpu machdep.cpu.brand_string; sw_vers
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
bin/nox run tests/run.nox -- --backend native "again after an edit" 2>&1 | cut -c1-1500 | tail -30
echo "=== suite"
time $R "tests/" 2>&1 | grep -v ^PASS | cut -c1-600 | tail -80
grep -rn "linked by the C" /tmp/*.log 2>/dev/null | head
unset NOX_LINK_REPORT
echo "=== times"
for i in 1 2 3 4 5; do rm -rf /tmp/nc; NOX_CACHE_DIR=/tmp/nc NOX_TIME=1 /usr/bin/time bin/nox build /tmp/tl.nox -o /tmp/tl 2>&1 | grep -v "^time:  " ; done
cat /dev/null > /tmp/edits; N="bin/nox"; $N build compiler/nox.nox -O safe -o bin/nox-s; N=bin/nox-s
for k in own cc; do [ $k = cc ] && export NOX_LINK=cc; for m in debug safe; do for i in 1 2 3 4 5 6; do echo "// $i $k $m" >> compiler/ir.nox; echo "== $k $m $i"; NOX_TIME=1 NOX_CACHE_DIR=/tmp/nc2 /usr/bin/time $N build compiler/nox.nox -O $m -o /tmp/nx 2>&1 | grep -v "^time:  "; done; ls -la /tmp/nx; /tmp/nx --version; done; done; unset NOX_LINK
for i in 1 2 3 4 5; do NOX_CACHE_DIR=/tmp/nc4 /usr/bin/time $N build /tmp/tl.nox -o /tmp/tl4; echo "// $i" >> /tmp/tl.nox; done
S=$(xcrun --show-sdk-path); head -c 700 $S/usr/lib/libSystem.tbd; ls -la $S/usr/lib/libSystem*
