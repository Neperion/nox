
// The fault record: how many invocations failed a check, and of the
// first to fail its kernel, the check's number and its global id.
struct NoxFault {
    count: atomic<u32>,
    kernel: u32,
    check: u32,
    x: u32,
    y: u32,
    z: u32,
}
override nox_kernel: u32 = 0u;
var<private> nox_faulted: bool;
var<private> nox_id: vec3<u32>;

// This invocation failed check `n`: it writes nothing more.
fn nox_fail(n: u32) {
    if !nox_faulted {
        nox_faulted = true;
        if atomicAdd(&nox_fault.count, 1u) == 0u {
            nox_fault.kernel = nox_kernel;
            nox_fault.check = n;
            nox_fault.x = nox_id.x;
            nox_fault.y = nox_id.y;
            nox_fault.z = nox_id.z;
        }
    }
}
