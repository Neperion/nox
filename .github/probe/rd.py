import subprocess, os
if os.name == "nt":
    for k in range(3): print(subprocess.run([os.path.abspath(".github/probe/rd.exe")], capture_output=True, text=True).stdout, flush=True)
