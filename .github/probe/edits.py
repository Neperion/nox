# where the time of a rebuild after an edit goes: medians per step
import os, subprocess, sys, time, shutil, statistics, re, collections
root = os.getcwd(); probe = os.path.join(root, ".github", "probe")
nox = os.path.join(root, "bin", "nox-w.exe" if os.name == "nt" else "nox-l")
os.makedirs(os.path.join(root, "bin"), exist_ok=True); shutil.copy(os.path.join(probe, os.path.basename(nox)), nox)
work = os.path.join(root, "probe-work"); os.makedirs(work, exist_ok=True)
subprocess.run([sys.executable, ".github/probe/gen.py", work, "101", "100"], check=True)
def run(args, cwd, env):
    t = time.perf_counter(); r = subprocess.run([nox] + args, cwd=cwd, env=dict(os.environ, **env), capture_output=True, text=True, errors="replace")
    if r.returncode: print("EXIT", r.returncode, r.stderr[-1500:])
    return (time.perf_counter() - t) * 1000, r.stderr
def steps(title, args, cwd, path, make, env, n=9):
    text = open(path, newline="").read(); total = []; rows = collections.OrderedDict()
    try:
        for k in range(n):
            open(path, "w", newline="").write(make(text, k)); total.append(run(args, cwd, env)[0])
        for k in range(n):
            open(path, "w", newline="").write(make(text, k + 100)); seen = collections.Counter()
            for l in run(args, cwd, dict(env, NOX_TIME="1"))[1].splitlines():
                m = re.match(r"time: (.*?) (\d+) ms", l)
                if m and not m[1].startswith("  ("):
                    seen[m[1]] += 1; rows.setdefault((m[1], seen[m[1]]), []).append(int(m[2]))
    finally: open(path, "w", newline="").write(text)
    print(f"== {title}: {statistics.median(total):.0f} ms ({min(total):.0f} to {max(total):.0f})")
    print("   " + ", ".join(f"{a.strip()}{'#' + str(b) if b > 1 else ''} {statistics.median(v):.0f}" for (a, b), v in rows.items() if statistics.median(v) > 0), flush=True)
def body(text, k):
    at = re.search(r"^[\w.]+ := proc\([^\n]*\{\r?\n", text, re.M).end()
    return text[:at] + f"    probe: u64 = {k + 5};\n    _ = probe;\n" + text[at:]
for title, cwd, main, edit in [("compiler", root, "compiler/nox.nox", "compiler/fmt.nox"), ("350k lines", os.path.join(work, "nox"), "main.nox", "m10.nox")]:
    for mode in ["debug", "safe"]:
        cache = os.path.join(work, "cache"); shutil.rmtree(cache, ignore_errors=True); env = {"NOX_CACHE_DIR": cache}
        args = ["build", main, "-O", mode, "-o", os.path.join(work, "prog.exe")]
        run(args, cwd, env); steps(f"{title}, {mode}", args, cwd, os.path.join(cwd, edit), body, env)
d = os.path.join(work, "small"); os.makedirs(d, exist_ok=True)
for name, text in {
 "hello": 'std := import("std.nox");\nusing std.prelude;\nmain := proc() { println("hello"); };\n',
 "c": 'std := import("std.nox");\nusing std.prelude;\nextern putchar: proc(b: i32) -> i32;\nmain := proc() { _ = putchar(65); println("hello"); };\n'}.items():
    cache = os.path.join(work, "cache"); shutil.rmtree(cache, ignore_errors=True); env = {"NOX_CACHE_DIR": cache}
    f = os.path.join(d, name + ".nox"); open(f, "w").write(text); args = ["build", f, "-o", os.path.join(d, "p.exe")]
    run(args, d, env); steps(name, args, d, f, lambda t, k: t.replace("hello", f"hello{k}"), env)
