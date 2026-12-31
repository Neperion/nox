# on GitHub's Mac: main's compiler and the new one in turns (two.py), then days of work on the compiler and on ui (osday.py)
exec 2>&1
P="$GITHUB_WORKSPACE/.github/probe"; chmod +x $P/*.mac; sw_vers | tr '\n' ' '; sysctl -n machdep.cpu.brand_string hw.ncpu; df -T apfs / | tail -1
export WORK=$HOME/two; python3 $P/two.py "$GITHUB_WORKSPACE" 15 $P/base.mac $P/new.mac
mkdir -p $HOME/b/nox; cp -r compiler lib tests $HOME/b/nox/; cd $HOME/b; for p in media ui gpu; do git clone -q --depth 1 https://github.com/Neperion/$p; done
printf 'deps := .{\n    .gpu = .{ .path = "../gpu" },\n    .media = .{ .path = "../media" },\n};\n' > ui/build.nox
export BASE=$HOME/b WORK=$HOME/w
python3 $P/osday.py nox $P/new.mac 1 90; python3 $P/osday.py ui $P/new.mac 2 70
