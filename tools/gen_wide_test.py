"""Writes tests/lang/wide_integers.nox: u128 and i128 (and u100, i100,
kept in 128 bits) operated on at run time, each case checked against
the value computed here with Python's integers, so the C backend's
128-bit operations (C's own where the C compiler has them, two 64-bit
halves where it hasn't) are tested against something other than
themselves.

    python tools/gen_wide_test.py          write tests/lang/wide_integers.nox
    python tools/gen_wide_test.py --check  exit 1 if it isn't up to date
"""
from __future__ import annotations

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tests', 'lang', 'wide_integers.nox')


def wrap(x: int, bits: int, signed: bool) -> int:
    x &= (1 << bits) - 1
    if signed and x >> (bits - 1):
        x -= 1 << bits
    return x


def limits(bits: int, signed: bool) -> tuple[int, int]:
    return (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if signed else (0, (1 << bits) - 1)


def tdiv(a: int, b: int) -> int:
    """Division rounded toward zero, as Nox (and C) divide."""
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def saturate(x: int, bits: int, signed: bool) -> int:
    lo, hi = limits(bits, signed)
    return max(lo, min(hi, x))


def f32_round(n: int) -> float:
    """The f32 nearest to the integer n (ties to even), as a Python float."""
    if n == 0:
        return 0.0
    m = abs(n)
    e = m.bit_length()
    if e > 24:
        shift = e - 24
        q, r = divmod(m, 1 << shift)
        half = 1 << (shift - 1)
        if r > half or (r == half and q & 1):
            q += 1
        m = q << shift
    v = float('inf') if m >= 1 << 128 else float(m)
    return -v if n < 0 else v


def optional(v: int | None) -> str:
    return 'null' if v is None else str(v)


U_VALUES = [0, 1, 2, 3, 7, 10, 0xFFFF_FFFF, 1 << 32, (1 << 63) - 1, 1 << 63, (1 << 64) - 1, 1 << 64, (1 << 64) + 1,
            0x1234_5678_9ABC_DEF0_0FED_CBA9_8765_4321, (1 << 127) - 1, 1 << 127, (1 << 128) - 2, (1 << 128) - 1,
            10**20, 10**38, ((1 << 128) - 1) // 3, 0xDEAD_BEEF_0000_0001_0000_0000_0000_0003]
I_VALUES = [0, 1, -1, 2, -2, 7, -7, (1 << 63) - 1, -(1 << 63), 1 << 64, -(1 << 64), -(1 << 64) - 1,
            (1 << 127) - 1, -(1 << 127), -(1 << 127) + 1, 10**37, -10**37, 0x1234_5678_9ABC_DEF0_0FED_CBA9_8765_4321,
            -0x0FED_CBA9_8765_4321_1234_5678_9ABC_DEF0, 3**80, -(3**79)]

HEADER = '''\
// also: --cflag -DNOX_SOFT_128
// u128 and i128, and the widths kept in 128 bits (`u100`, `i100`), at run
// time. The C backend writes their operations as the prelude's: C's
// operators where the C compiler has 128-bit integers, two 64-bit halves
// where it hasn't (GCC on 32-bit targets; NOX_SOFT_128, as `// also:` asks
// tests/run.py, picks them on any target). The expected values are
// computed separately, with Python's integers (tools/gen_wide_test.py).
std := import("std.nox");
using std.prelude;
using std.testing;

// `x`, known only when the program runs (a call isn't evaluated while
// compiling, so the operations on it are the program's).
run_time := proc(T: type, x: T) -> T {
    return x;
};
'''

CHECK = '''\
check_{T} := proc(c: *{N}Case) -> Result(Error) {{
    a := c*.a;
    b := c*.b;
    try expect({T}.wrapping.add(a, b) == c*.add and {T}.wrapping.sub(a, b) == c*.sub and {T}.wrapping.mul(a, b) == c*.mul);
    if c*.div? => q: {{
        try expect(a / b == q and a % b == c*.rem?);
    }}
    try expect(a & b == c*.bit_and and a | b == c*.bit_or and a ^ b == c*.bit_xor and ~a == c*.bit_not);
    try expect(a << c*.s == c*.shl and a >> c*.s == c*.shr);
    try expect((a < b) == c*.less and (a <= b) == c*.at_most and (a > b) == !c*.at_most and (a >= b) == !c*.less);
    try expect((a == b) == (c*.at_most and !c*.less) and (a != b) == (c*.less or !c*.at_most));
    try expect({T}.checked.add(a, b) == c*.checked_add and {T}.checked.sub(a, b) == c*.checked_sub and {T}.checked.mul(a, b) == c*.checked_mul);
    try expect({T}.saturating.add(a, b) == c*.sat_add and {T}.saturating.sub(a, b) == c*.sat_sub and {T}.saturating.mul(a, b) == c*.sat_mul);
    try expect({T}.saturating.shl(a, c*.s) == c*.sat_shl);
    if c*.checked_add? => sum: {{
        try expect(a + b == sum);
        x := a;
        x += b;
        try expect(x == sum);
    }}
    if c*.checked_sub? => difference: {{
        try expect(a - b == difference);
    }}
    if c*.checked_mul? => product: {{
        try expect(a * b == product);
    }}
    y := a;
    y <<= c*.s;
    y ^= b;
    try expect(y == c*.shl ^ b);
    return .ok;
}};

test_{T} := proc() -> Result(Error) {{
    for c: in {N}_CASES {{
        try check_{T}(c&);
    }}
    return .ok;
}};
'''


def family(T: str, bits: int, signed: bool, values: list[int], count: int, rng: random.Random) -> str:
    """One integer type's cases (every pair of its first six values, then
    random pairs) and the procedure that checks them."""
    lo, hi = limits(bits, signed)
    vals = list(dict.fromkeys(wrap(v, bits, signed) for v in values))
    pairs = [(a, b) for a in vals[:6] for b in vals[:6]]
    while len(pairs) < count:
        pairs.append((rng.choice(vals), rng.choice(vals)))
    N = T.upper()
    out = [f'{N}Case := struct {{ a: {T}, b: {T}, s: u32, add: {T}, sub: {T}, mul: {T}, div: ?{T}, rem: ?{T}, '
           f'bit_and: {T}, bit_or: {T}, bit_xor: {T}, bit_not: {T}, shl: {T}, shr: {T}, less: bool, at_most: bool, '
           f'checked_add: ?{T}, checked_sub: ?{T}, checked_mul: ?{T}, sat_add: {T}, sat_sub: {T}, sat_mul: {T}, sat_shl: {T} }};',
           '', f'{N}_CASES := [']

    def checked(x: int) -> int | None:
        return x if lo <= x <= hi else None

    mask = (1 << bits) - 1
    for a, b in pairs:
        s = abs(b) % bits
        if b == 0 or (signed and a == lo and b == -1):
            div = rem = None
        elif signed:
            div = tdiv(a, b)
            rem = a - b * div
        else:
            div, rem = divmod(a, b)
        ua, ub = a & mask, b & mask
        shr = (a >> s) if signed else (ua >> s)
        sat_shl = saturate(a << s, bits, signed) if a != 0 else 0
        out.append(
            f'    {N}Case{{ .a = {a}, .b = {b}, .s = {s}, .add = {wrap(a + b, bits, signed)}, .sub = {wrap(a - b, bits, signed)}, '
            f'.mul = {wrap(a * b, bits, signed)}, .div = {optional(div)}, .rem = {optional(rem)}, '
            f'.bit_and = {wrap(ua & ub, bits, signed)}, .bit_or = {wrap(ua | ub, bits, signed)}, .bit_xor = {wrap(ua ^ ub, bits, signed)}, '
            f'.bit_not = {wrap(~ua, bits, signed)}, .shl = {wrap(ua << s, bits, signed)}, .shr = {shr}, '
            f'.less = {str(a < b).lower()}, .at_most = {str(a <= b).lower()}, '
            f'.checked_add = {optional(checked(a + b))}, .checked_sub = {optional(checked(a - b))}, .checked_mul = {optional(checked(a * b))}, '
            f'.sat_add = {saturate(a + b, bits, signed)}, .sat_sub = {saturate(a - b, bits, signed)}, .sat_mul = {saturate(a * b, bits, signed)}, '
            f'.sat_shl = {sat_shl} }},')
    out += ['];', '', CHECK.format(T=T, N=N)]
    return '\n'.join(out)


def f32_text(x: float) -> str:
    if x == float('inf'):
        return 'f32.inf'
    if x == float('-inf'):
        return '-f32.inf'
    return repr(x)


def floats() -> str:
    """Conversions to f64 and f32, each rounded once (to nearest, ties to
    even), and back."""
    values = U_VALUES + [(1 << 64) + (1 << 11), (1 << 64) + (1 << 11) + 1, (1 << 53) + 1, (1 << 100) + (1 << 47) + 1,
                         (1 << 128) - (1 << 103), (1 << 127) + (1 << 103), 0xFFFF_FF80_0000_0000_0000_0000_0000_0000]
    out = ['// Conversions between widths and with floats (rounded once, to nearest).',
           'FloatCase := struct { u: u128, i: i128, f64_of_u: f64, f32_of_u: f32, f64_of_i: f64, f32_of_i: f32 };',
           '', 'FLOAT_CASES := [']
    for u in values:
        i = wrap(u, 128, True)
        out.append(f'    FloatCase{{ .u = {u}, .i = {i}, .f64_of_u = {float(u)!r}, .f32_of_u = {f32_text(f32_round(u))}, '
                   f'.f64_of_i = {float(i)!r}, .f32_of_i = {f32_text(f32_round(i))} }},')
    small = int(f32_round(int(1.0e20)))
    out += ['];', '', f'''\
test_floats := proc() -> Result(Error) {{
    for c: in FLOAT_CASES {{
        try expect(f64.from(c.u) == c.f64_of_u and f32.from(c.u) == c.f32_of_u);
        try expect(f64.from(c.i) == c.f64_of_i and f32.from(c.i) == c.f32_of_i);
    }}
    x := run_time(f64, 1.5e30);
    try expect(u128.from(x) == {int(1.5e30)});
    y := run_time(f64, -1.25e20);
    try expect(i128.from(y) == -125000000000000000000);
    z := run_time(f64, 7.9);
    try expect(u128.from(z) == 7 and i128.from(-z) == -7);
    big := run_time(f64, 3.0e38);
    try expect(u128.from(big) == {int(3.0e38)});
    small := run_time(f32, 1.0e20);
    try expect(u128.from(small) == {small} and i128.from(-small) == -{small});
    // `f16` goes through `f32` (exact both ways for every `f16`); 2049 is
    // halfway between two `f16` numbers, and rounds to the even one
    half := run_time(f16, 2048.0);
    try expect(u128.from(half) == 2048 and i128.from(-half) == -2048);
    try expect(f16.from(run_time(u128, 2049)) == half and f16.from(run_time(i128, -2049)) == -half);
    try expect(f16.from(run_time(u128, 65504)) == 65504.0 and f16.from(run_time(u100, 1 << 99)) == f16.inf);
    return .ok;
}};
''']
    return '\n'.join(out)


REST = '''\
narrow := proc(x: u128) -> u64 {
    return u64.truncate(x);
};

test_widths := proc() -> Result(Error) {
    a := run_time(u64, 0xFFFF_FFFF_FFFF_FFFF);
    b := run_time(i64, -5);
    c := run_time(i32, -3);
    try expect(u128.from(a) == 18446744073709551615 and i128.from(b) == -5 and i128.from(c) == -3);
    try expect(u128.from(a) + 1 == 18446744073709551616);
    try expect(narrow(0x1_2345_6789_ABCD_EF01_2345_6789) == 0x2345_6789_ABCD_EF01_2345_6789 & 0xFFFF_FFFF_FFFF_FFFF);
    try expect(u64.from(u128.from(a)) == a and i64.from(i128.from(b)) == b and u8.truncate(u128.from(a)) == 255);
    try expect(i128.from(u128.from(a)) == 18446744073709551615 and u128.from(i128.from(7)) == 7);
    d := run_time(u100, 0xF_FFFF_FFFF_FFFF_FFFF_FFFF_FFFF);
    try expect(u128.from(d) == 1267650600228229401496703205375 and u100.truncate(u128.max) == d);
    e := run_time(i128, -1);
    try expect(i100.truncate(e) == -1 and i128.from(i100.truncate(e)) == -1);
    zero := run_time(u128, 0);
    low := run_time(i128, i128.min);
    try expect(u128.checked.neg(zero) == 0 and i128.checked.neg(low) == null and i128.wrapping.neg(low) == i128.min);
    try expect(-e == 1 and -run_time(i128, i128.max) == i128.min + 1);
    return .ok;
};

Pair := struct { x: u128, y: i128 };

test_aggregates := proc() -> Result(Error) {
    p := run_time(Pair, Pair{ .x = 1 << 100, .y = -(1 << 90) });
    q := Pair{ .x = 1 << 100, .y = -(1 << 90) };
    try expect(p == q);
    q.y += 1;
    try expect(p != q);
    xs := run_time([3]u128, [1, 1 << 64, u128.max]);
    ys: [3]u128 = [1, 1 << 64, u128.max];
    try expect(xs == ys);
    m: ?u128 = null;
    try expect(m == null);
    m = run_time(u128, 1 << 127);
    try expect(m? == 1 << 127);
    return .ok;
};

test_loops_and_switches := proc() -> Result(Error) {
    start := run_time(u128, (1 << 100) - 2);
    total: u128 = 0;
    count: usize = 0;
    for k: in start..start + 4 {
        total += k - start;
        count += 1;
    }
    try expect(total == 6 and count == 4);
    low := run_time(i128, -(1 << 70));
    seen: usize = 0;
    for k: in low..=low + 2 {
        try expect(k - low == i128.from(seen));
        seen += 1;
    }
    try expect(seen == 3);
    try expect(size_of(run_time(u128, 1 << 80)) == 2 and size_of(run_time(u128, 5)) == 1 and size_of(run_time(u128, u128.max)) == 3 and size_of(run_time(u128, 1 << 64)) == 2);
    return .ok;
};

size_of := proc(v: u128) -> u8 {
    switch v {
        0..0x1_0000_0000_0000_0000 do { return 1 }
        0x1_0000_0000_0000_0000..=0x400_0000_0000_0000_0000_0000 do { return 2 }
        else { return 3 }
    }
};

test_shift_amounts := proc() -> Result(Error) {
    n := run_time(u128, 3);
    one := run_time(u64, 1);
    try expect(one << n == 8 and u128.from(1) << n == 8);
    m := run_time(i128, 100);
    try expect(u128.from(1) << m == 1 << 100);
    return .ok;
};

test_text := proc() -> Result(Error) {
    a := run_time(u128, u128.max);
    b := run_time(i128, i128.min);
    text := try f"{a} {b} {b#x}".allocate(allocator);
    defer allocator.free(text);
    try expect_equal_strings("340282366920938463463374607431768211455 -170141183460469231731687303715884105728 -80000000000000000000000000000000"&, text);
    return .ok;
};
'''


def render() -> str:
    rng = random.Random(128)
    parts = [HEADER,
             family('u128', 128, False, U_VALUES, 70, rng),
             family('i128', 128, True, I_VALUES, 70, rng),
             family('u100', 100, False, U_VALUES, 30, rng),
             family('i100', 100, True, I_VALUES, 30, rng),
             floats(), REST]
    return '\n'.join(parts)


def main(argv) -> int:
    text = render()
    if '--check' in argv:
        with open(OUT, encoding='utf-8') as f:
            if f.read() != text:
                print(f'{os.path.relpath(OUT, ROOT)} is out of date: run tools/gen_wide_test.py')
                return 1
        return 0
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
