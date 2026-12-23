import os, subprocess, sys, time, shutil
root = os.getcwd(); probe = os.path.join(root, ".github", "probe")
nox = os.path.join(root, "bin", "nox-w.exe" if os.name == "nt" else "nox-l")
os.makedirs(os.path.join(root, "bin"), exist_ok=True)
shutil.copy(os.path.join(probe, os.path.basename(nox)), nox)
work = os.path.join(root, "probe-work"); os.makedirs(work, exist_ok=True)
subprocess.run([sys.executable, ".github/probe/gen.py", work, "101", "100"], check=True)
cache = os.path.join(work, "cache")
def ats(name, args, cwd, env):
    shutil.rmtree(cache, ignore_errors=True)
    r = subprocess.run([nox] + args, cwd=cwd, env=dict(os.environ, NOX_CACHE_DIR=cache, NOX_AT="1", **env), capture_output=True, text=True, errors="replace")
    l = sorted((int(x.split(":")[0][3:]), x.split(": ", 1)[1]) for x in r.stderr.splitlines() if x.startswith("at "))
    print("====", name, " | ".join(f"{(a - l[0][0]) / 10:.0f} {b}" for a, b in l if b not in ("options", "check_file", "first lint")), flush=True)
def samp(name, args, cwd, env, top=45):
    shutil.rmtree(cache, ignore_errors=True)
    r = subprocess.run([os.path.join(probe, "samp.exe"), os.path.join(probe, "map"), str(top), nox] + args, cwd=cwd, env=dict(os.environ, NOX_CACHE_DIR=cache, **env), capture_output=True, text=True, errors="replace")
    print("\n========", name, "\n", r.stdout, r.returncode, r.stderr[-500:], flush=True)
for title, cwd, main in [("350k", os.path.join(work, "nox"), "main.nox"), ("compiler", root, "compiler/nox.nox")]:
    for n in ["0", "3", "4", "4"]:
        ats(f"{title} {n}", ["check", main], cwd, {"NOX_APART": n} if os.name == "nt" else {"NOX_APART": n, "NOX_TWINS": "1"})
    if os.name == "nt":
        samp(f"{title}: a twin", ["check", main], cwd, {"SAMP_CHILD": "1"})
        samp(f"{title}: debug, the main process", ["build", main, "-o", os.path.join(work, "x.exe")], cwd, {})
