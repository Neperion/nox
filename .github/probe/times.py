import os, subprocess, sys, time, shutil
root = os.getcwd()
nox = os.path.join(root, "bin", "nox-w.exe" if os.name == "nt" else "nox-l")
os.makedirs(os.path.join(root, "bin"), exist_ok=True)
shutil.copy(os.path.join(".github", "probe", os.path.basename(nox)), nox)
print("cores", os.cpu_count(), flush=True)
work = os.path.join(root, "probe-work")
os.makedirs(work, exist_ok=True)
subprocess.run([sys.executable, ".github/probe/gen.py", work, "101", "100"], check=True)

def run(name, args, cwd, env, show=False):
    e = dict(os.environ, **env)
    t = time.perf_counter()
    r = subprocess.run([nox] + args, cwd=cwd, env=e, capture_output=True, text=True, errors="replace")
    ms = (time.perf_counter() - t) * 1000
    print(f"{name:34} {ms:7.0f} ms{'' if r.returncode == 0 else ' EXIT ' + str(r.returncode)}", flush=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
    elif show:
        print("\n".join("      " + l for l in r.stderr.splitlines() if "time:" in l), flush=True)

for title, cwd, main, edit in [("compiler", root, "compiler/nox.nox", "compiler/fmt.nox"), ("350k lines", os.path.join(work, "nox"), "main.nox", "m10.nox")]:
    for k in range(3):
        cache = os.path.join(work, f"cache{k}")
        shutil.rmtree(cache, ignore_errors=True)
        env = {"NOX_CACHE_DIR": cache, "NOX_TIME": "1" if k == 2 else "0"}
        if k < 2:
            env.pop("NOX_TIME")
        show = k == 2
        out = os.path.join(work, "prog.exe")
        run(f"{title}: check, cold", ["check", main], cwd, env, show)
        shutil.rmtree(cache, ignore_errors=True)
        run(f"{title}: debug build, cold", ["build", main, "-o", out], cwd, env, show)
        run(f"{title}: again, unchanged", ["build", main, "-o", out], cwd, env, show)
        path = os.path.join(cwd, edit)
        text = open(path, newline="").read()
        open(path, "w", newline="").write(text + f"\n_probe{k} := proc(x: u64) -> u64 {{ return x + {k}; }};\n")
        run(f"{title}: debug build, after an edit", ["build", main, "-o", out], cwd, env, show)
        run(f"{title}: check, after that", ["check", main], cwd, env, show)
        import re
        at = re.search(r"^[\w.]+ := proc\([^\n]*\{\r?\n", text, re.M).end()
        for j in range(2):
            open(path, "w", newline="").write(text[:at] + f"    probe: u64 = {j + 5};\n    _ = probe;\n" + text[at:])
            run(f"{title}: debug build, a body edited", ["build", main, "-o", out], cwd, env, show and j == 1)
        open(path, "w", newline="").write(text)
        run(f"{title}: -O safe, cold", ["build", main, "-O", "safe", "-o", out], cwd, env, show)
    print()
