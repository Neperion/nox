
// Set by a failed check (compiler/wgsl.nox). Nothing says which: a vertex
// shader can't write to a buffer here.
override nox_kernel: u32 = 0u;
var<private> nox_failed: u32;

fn nox_fail(n: u32) {
    if nox_failed == 0u { nox_failed = n; }
}

fn nox_report(id: vec3<u32>) {
}
