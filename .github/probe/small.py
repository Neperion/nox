import os, subprocess, sys, time, shutil, statistics
exec(open(".github/probe/times.py").read())
print("=== small programs", flush=True)
progs = {
 "hello": 'std := import("std.nox");\nusing std.prelude;\nmain := proc() { println("hello"); };\n',
 "c": 'std := import("std.nox");\nusing std.prelude;\nextern putchar: proc(b: i32) -> i32;\nmain := proc() { _ = putchar(65); println("hello"); };\n',
}
d = os.path.join(work, "small"); os.makedirs(d, exist_ok=True)
def ms(args, env):
    t = time.perf_counter(); r = subprocess.run([nox] + args, cwd=d, env=dict(os.environ, **env), capture_output=True, text=True, errors="replace")
    if r.returncode: print(r.stderr[-800:])
    return (time.perf_counter() - t) * 1000, r.stderr
for name, text in progs.items():
    first, edit, run_, nothing = [], [], [], []
    for k in range(7):
        c = os.path.join(d, f"c{name}{k}"); env = {"NOX_CACHE_DIR": c}; f = os.path.join(d, name + ".nox")
        open(f, "w").write(text); first.append(ms(["build", f, "-o", "p.exe"], env)[0])
        nothing.append(ms(["build", f, "-o", "p.exe"], env)[0])
        for j in range(3):
            open(f, "w").write(text.replace("hello", f"hello{j}")); edit.append(ms(["build", f, "-o", "p.exe"], env)[0])
        open(f, "w").write(text.replace("hello", "x")); t, e = ms(["build", f, "-o", "p.exe"], dict(env, NOX_TIME="1")); 
        shutil.rmtree(c, ignore_errors=True)
    print(name, "first %.0f, nothing changed %.0f, edited %.0f ms (medians)" % tuple(statistics.median(x) for x in (first, nothing, edit)), flush=True); print(e)
