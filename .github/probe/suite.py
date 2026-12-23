import os, subprocess, shutil
root = os.getcwd(); probe = os.path.join(root, ".github", "probe")
nox = os.path.join(root, "bin", "nox-w.exe" if os.name == "nt" else "nox-l")
os.makedirs(os.path.join(root, "bin"), exist_ok=True)
shutil.copy(os.path.join(probe, os.path.basename(nox)), nox)
for pattern in open(os.path.join(probe, "patterns")).read().splitlines():
    r = subprocess.run([nox, "run", "tests/run.nox", "--", "--compiler", nox, "--backend", "native", "-j", "4", pattern], capture_output=True, text=True, errors="replace")
    print("SUITE", pattern, r.returncode, "\n", r.stdout[-9000:], r.stderr[-3000:], flush=True)
