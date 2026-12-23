#!/usr/bin/env python3
"""Generate the same program in Nox, C, C++, Rust, Zig and Go.

gen.py OUT M F   writes OUT/<lang>/ with M modules of F procedures each,
a shared module with a generic max, and a main that calls every module.
Every procedure is reached from main, so lazy languages analyze it all.
"""
import os, sys

out, M, F = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
MODES = ["idle", "run", "stop", "wait"]


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


# ---------------------------------------------------------------- Nox
def nox():
    d = f"{out}/nox"
    w(f"{d}/common.nox", """export { max_of }

with T: type {
    max_of := proc(a: T, b: T) -> T {
        if a > b {
            return a;
        }
        return b;
    };
}
""")
    for m in range(M):
        s = [f"""std := import("std.nox");
common := import("common.nox");

export {{ run }}

Mode := union {{ idle:, run:, stop:, wait: }};

State := struct {{
    total: i64,
    count: u32,
    mode: Mode,
    scale: f64,
}};
"""]
        for i in range(F):
            call = f"f_{i - 1}(s, xs, acc % 1000)" if i > 0 else "acc"
            arms = "\n".join(
                f"        .{a} do {{\n            s*.mode = .{MODES[(j + 1) % 4]};\n            acc += {j + i};\n        }}"
                for j, a in enumerate(MODES))
            s.append(f"""
f_{i} := proc(s: *mut State, xs: *[]i64, k: i64) -> i64 {{
    acc: i64 = k;
    for x: in xs {{
        if x* % 3 == {i % 3} {{
            acc = (acc + x* * {i + 2}) % 1000003;
        }} else {{
            acc = (acc + x* / 2 + {i}) % 1000003;
        }}
    }}
    switch s*.mode {{
{arms}
    }}
    top := common.max_of(acc, k);
    f := common.max_of(s*.scale, f64.from(acc) * 0.5);
    s*.scale = f / 2.0;
    s*.total = (s*.total + top) % 1000003;
    s*.count += 1;
    return {call};
}};
""")
        s.append(f"""
run := proc(seed: i64) -> i64 {{
    xs: [8]i64 = .{{ seed, seed + 1, seed + 2, seed + 3, seed + 4, seed + 5, seed + 6, seed + 7 }};
    st := State{{ .total = 0, .count = 0, .mode = .idle, .scale = 1.0 }};
    r := f_{F - 1}(st mut&, xs&, seed);
    std.println(f"m{m} {{r}} {{st.total}} {{st.count}}");
    return r;
}};
""")
        w(f"{d}/m{m}.nox", "".join(s))
    imps = "".join(f'm{m} := import("m{m}.nox");\n' for m in range(M))
    calls = "".join(f"    sum += m{m}.run({m});\n" for m in range(M))
    w(f"{d}/main.nox", f"""std := import("std.nox");
{imps}
main := proc() {{
    sum: i64 = 0;
{calls}    std.println(f"sum {{sum}}");
}};
""")


# ---------------------------------------------------------------- C / C++
def c_like(cpp):
    d = f"{out}/{'cpp' if cpp else 'c'}"
    ext = "cpp" if cpp else "c"
    inc = "#include <cstdio>\n#include <cstdint>\n" if cpp else "#include <stdio.h>\n#include <stdint.h>\n"
    if cpp:
        common = """#pragma once
template <typename T> static inline T max_of(T a, T b) { return a > b ? a : b; }
"""
    else:
        common = """#pragma once
static inline int64_t max_of_i64(int64_t a, int64_t b) { return a > b ? a : b; }
static inline double max_of_f64(double a, double b) { return a > b ? a : b; }
#define max_of(a, b) _Generic((a), int64_t: max_of_i64, double: max_of_f64)(a, b)
"""
    w(f"{d}/common.h", common)
    for m in range(M):
        w(f"{d}/m{m}.h", f"#pragma once\n#include <stdint.h>\nint64_t m{m}_run(int64_t seed);\n")
        enum = ("enum class Mode { idle, run, stop, wait };\n" if cpp else
                "typedef enum { MODE_idle, MODE_run, MODE_stop, MODE_wait } Mode;\n")
        pre = "Mode::" if cpp else "MODE_"
        s = [f'{inc}#include "common.h"\n#include "m{m}.h"\n\n{enum}\n'
             "typedef struct { int64_t total; uint32_t count; Mode mode; double scale; } State;\n"]
        for i in range(F):
            call = f"f_{i - 1}(s, xs, n, acc % 1000)" if i > 0 else "acc"
            arms = "\n".join(
                f"    case {pre}{a}:\n        s->mode = {pre}{MODES[(j + 1) % 4]};\n        acc += {j + i};\n        break;"
                for j, a in enumerate(MODES))
            s.append(f"""
static int64_t f_{i}(State *s, const int64_t *xs, size_t n, int64_t k) {{
    int64_t acc = k;
    for (size_t j = 0; j < n; j++) {{
        int64_t x = xs[j];
        if (x % 3 == {i % 3}) {{
            acc = (acc + x * {i + 2}) % 1000003;
        }} else {{
            acc = (acc + x / 2 + {i}) % 1000003;
        }}
    }}
    switch (s->mode) {{
{arms}
    }}
    int64_t top = max_of(acc, k);
    double f = max_of(s->scale, (double)acc * 0.5);
    s->scale = f / 2.0;
    s->total = (s->total + top) % 1000003;
    s->count += 1;
    return {call};
}}
""")
        s.append(f"""
int64_t m{m}_run(int64_t seed) {{
    int64_t xs[8] = {{ seed, seed + 1, seed + 2, seed + 3, seed + 4, seed + 5, seed + 6, seed + 7 }};
    State st = {{ 0, 0, {pre}idle, 1.0 }};
    int64_t r = f_{F - 1}(&st, xs, 8, seed);
    printf("m{m} %lld %lld %u\\n", (long long)r, (long long)st.total, st.count);
    return r;
}}
""")
        w(f"{d}/m{m}.{ext}", "".join(s))
    incs = "".join(f'#include "m{m}.h"\n' for m in range(M))
    calls = "".join(f"    sum += m{m}_run({m});\n" for m in range(M))
    w(f"{d}/main.{ext}", f"""{inc}{incs}
int main(void) {{
    int64_t sum = 0;
{calls}    printf("sum %lld\\n", (long long)sum);
    return 0;
}}
""")
    objs = " ".join(f"m{m}.o" for m in range(M))
    cc = "$(CXX)" if cpp else "$(CC)"
    w(f"{d}/Makefile", f"""OBJS = main.o {objs}
FLAGS ?= -O0 -g
prog: $(OBJS)
\t{cc} $(FLAGS) -o prog $(OBJS)
%.o: %.{ext}
\t{cc} $(FLAGS) -c $< -o $@
check:
\t@for f in *.{ext}; do echo $$f; done | xargs -P 4 -n 8 {cc.replace('$(', '').replace(')', '').lower().replace('cxx', 'g++').replace('cc', 'gcc')} -fsyntax-only
clean:
\trm -f *.o prog
""")


# ---------------------------------------------------------------- Rust
def rust():
    d = f"{out}/rust"
    w(f"{d}/Cargo.toml", """[package]
name = "bench"
version = "0.1.0"
edition = "2021"

[profile.release]
opt-level = 3
""")
    w(f"{d}/src/common.rs", """pub fn max_of<T: PartialOrd>(a: T, b: T) -> T {
    if a > b { a } else { b }
}
""")
    for m in range(M):
        s = ["use crate::common;\n\n#[derive(Clone, Copy)]\nenum Mode { Idle, Run, Stop, Wait }\n\n"
             "struct State { total: i64, count: u32, mode: Mode, scale: f64 }\n"]
        R = ["Idle", "Run", "Stop", "Wait"]
        for i in range(F):
            call = f"f_{i - 1}(s, xs, acc % 1000)" if i > 0 else "acc"
            arms = "\n".join(
                f"        Mode::{a} => {{\n            s.mode = Mode::{R[(j + 1) % 4]};\n            acc += {j + i};\n        }}"
                for j, a in enumerate(R))
            s.append(f"""
fn f_{i}(s: &mut State, xs: &[i64], k: i64) -> i64 {{
    let mut acc: i64 = k;
    for &x in xs {{
        if x % 3 == {i % 3} {{
            acc = (acc + x * {i + 2}) % 1000003;
        }} else {{
            acc = (acc + x / 2 + {i}) % 1000003;
        }}
    }}
    match s.mode {{
{arms}
    }}
    let top = common::max_of(acc, k);
    let f = common::max_of(s.scale, acc as f64 * 0.5);
    s.scale = f / 2.0;
    s.total = (s.total + top) % 1000003;
    s.count += 1;
    {call}
}}
""")
        s.append(f"""
pub fn run(seed: i64) -> i64 {{
    let xs: [i64; 8] = [seed, seed + 1, seed + 2, seed + 3, seed + 4, seed + 5, seed + 6, seed + 7];
    let mut st = State {{ total: 0, count: 0, mode: Mode::Idle, scale: 1.0 }};
    let r = f_{F - 1}(&mut st, &xs, seed);
    println!("m{m} {{}} {{}} {{}}", r, st.total, st.count);
    r
}}
""")
        w(f"{d}/src/m{m}.rs", "".join(s))
    mods = "".join(f"mod m{m};\n" for m in range(M))
    calls = "".join(f"    sum += m{m}::run({m});\n" for m in range(M))
    w(f"{d}/src/main.rs", f"""mod common;
{mods}
fn main() {{
    let mut sum: i64 = 0;
{calls}    println!("sum {{}}", sum);
}}
""")


# ---------------------------------------------------------------- Zig
def zig():
    d = f"{out}/zig"
    w(f"{d}/common.zig", """pub fn maxOf(comptime T: type, a: T, b: T) T {
    return if (a > b) a else b;
}
""")
    for m in range(M):
        s = ['const std = @import("std");\nconst common = @import("common.zig");\n\n'
             "const Mode = enum { idle, run, stop, wait };\n\n"
             "const State = struct { total: i64, count: u32, mode: Mode, scale: f64 };\n"]
        for i in range(F):
            call = f"f_{i - 1}(s, xs, @mod(acc, 1000))" if i > 0 else "acc"
            arms = "\n".join(
                f"        .{a} => {{\n            s.mode = .{MODES[(j + 1) % 4]};\n            acc += {j + i};\n        }},"
                for j, a in enumerate(MODES))
            s.append(f"""
fn f_{i}(s: *State, xs: []const i64, k: i64) i64 {{
    var acc: i64 = k;
    for (xs) |x| {{
        if (@mod(x, 3) == {i % 3}) {{
            acc = @mod(acc + x * {i + 2}, 1000003);
        }} else {{
            acc = @mod(acc + @divTrunc(x, 2) + {i}, 1000003);
        }}
    }}
    switch (s.mode) {{
{arms}
    }}
    const top = common.maxOf(i64, acc, k);
    const f = common.maxOf(f64, s.scale, @as(f64, @floatFromInt(acc)) * 0.5);
    s.scale = f / 2.0;
    s.total = @mod(s.total + top, 1000003);
    s.count += 1;
    return {call};
}}
""")
        s.append(f"""
pub fn run(seed: i64) i64 {{
    const xs = [8]i64{{ seed, seed + 1, seed + 2, seed + 3, seed + 4, seed + 5, seed + 6, seed + 7 }};
    var st = State{{ .total = 0, .count = 0, .mode = .idle, .scale = 1.0 }};
    const r = f_{F - 1}(&st, &xs, seed);
    std.debug.print("m{m} {{d}} {{d}} {{d}}\\n", .{{ r, st.total, st.count }});
    return r;
}}
""")
        w(f"{d}/m{m}.zig", "".join(s))
    imps = "".join(f'const m{m} = @import("m{m}.zig");\n' for m in range(M))
    calls = "".join(f"    sum += m{m}.run({m});\n" for m in range(M))
    w(f"{d}/main.zig", f"""const std = @import("std");
{imps}
pub fn main() void {{
    var sum: i64 = 0;
{calls}    std.debug.print("sum {{d}}\\n", .{{sum}});
}}
""")


# ---------------------------------------------------------------- Go
def go():
    d = f"{out}/go"
    w(f"{d}/go.mod", "module bench\n\ngo 1.24\n")
    w(f"{d}/common/common.go", """package common

func MaxOf[T int64 | float64](a, b T) T {
	if a > b {
		return a
	}
	return b
}
""")
    G = ["ModeIdle", "ModeRun", "ModeStop", "ModeWait"]
    for m in range(M):
        s = [f'package m{m}\n\nimport (\n\t"bench/common"\n\t"fmt"\n)\n\n'
             "type Mode int\n\nconst (\n\tModeIdle Mode = iota\n\tModeRun\n\tModeStop\n\tModeWait\n)\n\n"
             "type State struct {\n\ttotal int64\n\tcount uint32\n\tmode  Mode\n\tscale float64\n}\n"]
        for i in range(F):
            call = f"f_{i - 1}(s, xs, acc%1000)" if i > 0 else "acc"
            arms = "\n".join(
                f"\tcase {a}:\n\t\ts.mode = {G[(j + 1) % 4]}\n\t\tacc += {j + i}"
                for j, a in enumerate(G))
            s.append(f"""
func f_{i}(s *State, xs []int64, k int64) int64 {{
	acc := k
	for _, x := range xs {{
		if x%3 == {i % 3} {{
			acc = (acc + x*{i + 2}) % 1000003
		}} else {{
			acc = (acc + x/2 + {i}) % 1000003
		}}
	}}
	switch s.mode {{
{arms}
	}}
	top := common.MaxOf(acc, k)
	f := common.MaxOf(s.scale, float64(acc)*0.5)
	s.scale = f / 2.0
	s.total = (s.total + top) % 1000003
	s.count += 1
	return {call}
}}
""")
        s.append(f"""
func Run(seed int64) int64 {{
	xs := [8]int64{{seed, seed + 1, seed + 2, seed + 3, seed + 4, seed + 5, seed + 6, seed + 7}}
	st := State{{total: 0, count: 0, mode: ModeIdle, scale: 1.0}}
	r := f_{F - 1}(&st, xs[:], seed)
	fmt.Println("m{m}", r, st.total, st.count)
	return r
}}
""")
        w(f"{d}/m{m}/m{m}.go", "".join(s))
    imps = "".join(f'\t"bench/m{m}"\n' for m in range(M))
    calls = "".join(f"\tsum += m{m}.Run({m})\n" for m in range(M))
    w(f"{d}/main.go", f"""package main

import (
	"fmt"
{imps})

func main() {{
	var sum int64
{calls}	fmt.Println("sum", sum)
}}
""")


nox(); c_like(False); c_like(True); rust(); zig(); go()
