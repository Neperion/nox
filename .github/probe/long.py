def prog(n):
    o=['std := import("std.nox");\nusing std.prelude;\n\nError := union { same: };\nadd := proc.noinline(x: u64, y: u64) -> Result(Error, u64) {\n    if x == y {\n        return .same;\n    }\n    return x + y;\n};\n']
    o.append("\nifs := proc.noinline(x0: u64) -> u64 {\n    x := x0;\n    y: u64 = 1;\n")
    o+= [f"    if x & {k%64+1} != 0 {{ y = (y + x) & 65535; }} else {{ x ^= y; }}\n" for k in range(n)]
    o.append("    return y;\n};\n\nlocals := proc.noinline(x: u64) -> u64 {\n"); o+=[f"    v{k} := (x * {k+3}) & 255;\n" for k in range(n)]
    o.append("    t: u64 = 0;\n"); o+=[f"    t = (t * 3 + v{k}) & 65535;\n" for k in range(n)]
    o.append("    return t;\n};\n\ncalls := proc.noinline(x0: u64) -> Result(Error, u64) {\n    x := x0;\n"); o+=[f"    x = (try add(x, {k+70000})) & 65535;\n" for k in range(n)]
    o.append("    return x;\n};\n\nloops := proc.noinline(items: *mut []u64) {\n"); o+=[f"    for v: in items, k: u64 in 0.. {{ v* = (v* + k * {k}) & 65535; }}\n" for k in range(n//4)]
    o.append("};\n\n"); o+=[f"_g{k}: u64 = {k};\n_p{k} := proc(x: u64) -> u64 {{ return x + _g{k}; }};\n" for k in range(n)]
    o.append('\nmain := proc() -> Result(Error) {\n    items: [8]u64 = undefined;\n    std.mem.set(items mut&, 7);\n    loops(items mut&);\n    println(f"{ifs(items[3])} {locals(items[5])} {try calls(items[6])}");\n    return .ok;\n};\n')
    return "".join(o)
for n in (1000,8000): open(f"long{n}.nox","w").write(prog(n))
