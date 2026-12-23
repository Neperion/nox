import os, subprocess, sys, shutil
root = os.getcwd()
probe = os.path.join(root, ".github", "probe")
os.makedirs(os.path.join(root, "bin"), exist_ok=True)
windows = os.name == "nt"
nox = os.path.join(root, "bin", "nox-w.exe" if windows else "nox-l")
shutil.copy(os.path.join(probe, os.path.basename(nox)), nox)
work = os.path.join(root, "probe-work")
os.makedirs(work, exist_ok=True)
subprocess.run([sys.executable, os.path.join(probe, "gen.py"), work, "101", "100"], check=True)
def look(name, args, cwd, env, top=45):
    print(f"\n======== {name}", flush=True)
    r = subprocess.run(([os.path.join(probe, "samp.exe"), os.path.join(probe, "map"), str(top)] if windows else []) + [nox] + args, cwd=cwd, env=dict(os.environ, **env), capture_output=True, text=True, errors="replace")
    print(r.stdout, "\n".join(l for l in r.stderr.splitlines() if "time:" in l or "error" in l), flush=True)
for title, cwd, main, edit in [("compiler", root, "compiler/nox.nox", "compiler/fmt.nox"), ("350k lines", os.path.join(work, "nox"), "main.nox", "m10.nox")]:
    cache = os.path.join(work, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    env = {"NOX_CACHE_DIR": cache, "NOX_TIME": "1"}
    out = os.path.join(work, "prog.exe")
    path = os.path.join(cwd, edit)
    look(f"{title}: debug build, cold", ["build", main, "-o", out], cwd, env)
    for k in range(2):
        text = open(path, newline="").read()
        open(path, "w", newline="").write(text + f"\n_probe{k} := proc(x: u64) -> u64 {{ return x + {k}; }};\n")
        look(f"{title}: debug build, after edit {k}", ["build", main, "-o", out], cwd, env)
        open(path, "w", newline="").write(text)
    look(f"{title}: -O safe, cold", ["build", main, "-O", "safe", "-o", out], cwd, env)
