import os, subprocess, sys, time, shutil
root = os.getcwd()
nox = os.path.join(root, "bin", "nox-w.exe" if os.name == "nt" else "nox-l")
os.makedirs(os.path.join(root, "bin"), exist_ok=True)
shutil.copy(os.path.join(".github", "probe", os.path.basename(nox)), nox)
work = os.path.join(root, "probe-work")
os.makedirs(work, exist_ok=True)
subprocess.run([sys.executable, ".github/probe/gen.py", work, "101", "100"], check=True)
def run(name, args, cwd, env, show):
    e = dict(os.environ, **env)
    t = time.perf_counter()
    r = subprocess.run([nox] + args, cwd=cwd, env=e, capture_output=True, text=True, errors="replace")
    ms = (time.perf_counter() - t) * 1000
    print(f"{name:44} {ms:7.0f} ms{'' if r.returncode == 0 else ' EXIT ' + str(r.returncode)}", flush=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
    elif show:
        print("\n".join("      " + l for l in r.stderr.splitlines() if "time:" in l or l.startswith("at ")), flush=True)
ways = [("alone", {"NOX_APART": "0"}), ("twins" if os.name == "nt" else "copies", {})]
if os.name != "nt":
    ways.append(("twins", {"NOX_TWINS": "1"}))
for title, cwd, main in [("compiler", root, "compiler/nox.nox"), ("350k lines", os.path.join(work, "nox"), "main.nox")]:
    for k in range(3):
        for way, more in ways:
            for what, args in [("check", ["check", main]), ("debug", ["build", main, "-o", "OUT"]), ("-O safe", ["build", main, "-O", "safe", "-o", "OUT"])]:
                cache = os.path.join(work, "cache")
                shutil.rmtree(cache, ignore_errors=True)
                out = os.path.join(work, f"{way}-{what.strip('- ')}.exe")
                env = dict(more, NOX_CACHE_DIR=cache)
                if k == 2:
                    env["NOX_AT" if what == "check" else "NOX_TIME"] = "1"
                run(f"{title}: {what}, cold, {way}", [out if a == "OUT" else a for a in args], cwd, env, k == 2)
    for what in ["debug", "O safe"]:
        texts = [open(os.path.join(work, f"{way}-{what}.exe"), "rb").read() for way, _ in ways]
        print(title, what, "the same program:", all(t == texts[0] for t in texts), flush=True)
