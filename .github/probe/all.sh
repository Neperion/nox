#!/bin/bash
# all.sh TREE BIN(relative) MODE OUTDIR: every test and example built for
# macOS with no C compiler to be found, then each program's names looked up
# in Apple's list of libSystem's
cd $1; export B=$PWD/$2 M=$3 O=$4 ; mkdir -p $O
one() { f=$1; n=$(echo $f | tr / _ | sed 's/\.nox$//'); dir=$(dirname $f)
  t=$f
  if ! grep -q "^main := proc" $f; then
    t=$dir/__mac$M_$n.nox; sed 's/^\/\/ link:.*//' $f > $t
    { echo "main := proc() {"; grep -o "^test_[a-zA-Z0-9_]* := proc()" $f | sed 's/ := proc()//' | while read p; do echo "    _ = $p();"; done; echo "};"; } >> $t
  fi
  NOX_LINK_REPORT=1 NOX_NATIVE_THREADS=1 PATH=/none NOX_CACHE=off $B build $t -O $M --target aarch64-macos -o $O/$n.bin > $O/$n.log 2>&1 || echo "FAIL $f: $(/usr/bin/grep -m1 'error' $O/$n.log | /usr/bin/cut -c1-150)"
  case $t in */__mac*) rm -f $t;; esac; }
export -f one
ls tests/lang/*.nox tests/std/*.nox examples/*.nox | xargs -P 4 -I{} bash -c 'one {}'
