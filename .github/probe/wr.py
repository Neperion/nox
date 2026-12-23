import subprocess, os
exec(open(".github/probe/edits.py").read()) if os.name == "nt" else None
for k in range(2): print(subprocess.run([os.path.abspath(".github/probe/wr.exe")], capture_output=True, text=True).stdout, flush=True)
