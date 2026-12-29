# on GitHub's Mac: what Clang makes of a comparison in a fuzz build
exec 2>&1
export NOX_CACHE_DIR=$HOME/noxc
R=$PWD; W=$HOME/w; mkdir -p $W/f; cc --version | head -1
bin/nox build -O fast compiler/nox.nox -o bin/nox-new; NEW=$R/bin/nox-new
cp $R/tests/testing/fuzz_words.nox $W/f; cd $W/f
for m in debug safe fast small; do rm -rf testdata; echo "== $m"; $NEW test fuzz_words.nox --fuzz=6s --backend c -O $m -o x-$m 2>&1 | grep "fuzz: " | tail -1 | cut -c1-150; otool -tvV x-$m > x-$m.s; grep -n "0x1092\|#4242" x-$m.s | cut -c1-120 | head; done
L=$(grep -n "0x1092\|#4242" x-safe.s | head -1 | cut -d: -f1); [ -n "$L" ] && sed -n "$((L-60)),$((L+25))p" x-safe.s | cut -c1-110
