#!/bin/bash
# cmp.sh RUNS PROG..: the best of each line
n=$1; shift
python3 - "$n" "$@" <<'P'
import subprocess,sys
n=int(sys.argv[1]);best={}
for r in range(n):
    for p in sys.argv[2:]:
        for l in subprocess.run([p],capture_output=True,text=True).stdout.splitlines():
            a=l.split()
            k=(a[0],p); best[k]=min(best.get(k,1<<60),int(a[1]))
names=[]
for (a,p) in best:
    if a not in names:names.append(a)
print('%-8s'%'',*['%14s'%p.split('/')[-1] for p in sys.argv[2:]])
for a in names: print('%-8s'%a,*['%14d'%best[a,p] for p in sys.argv[2:]])
P
