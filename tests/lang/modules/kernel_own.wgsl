// The WGSL that tests/lang/kernel_wgsl.nox calls.
enable f16;
diagnostic(off, derivative_uniformity);

alias Row = vec4u;
const TAU = 6.28;
var<private> calls: u32;
var<workgroup> done: atomic<u32>;

struct Hit { t: f32, normal: vec3f, id: u32 }
struct Pair { a: u32, b: vec2u }

/* numbers /* and what they call */ */
fn hash(p: vec3f) -> f32 { return fract(sin(dot(p, vec3f(12.9, 78.2, 37.7))) * 43758.5); }
fn noise(p: vec3<f32>) -> f32 {
    let i = floor(p);
    calls++;
    return hash(i) * TAU;       // (TAU comes too)
}
fn half(x: f32) -> f32 { return f32(f16(x) * 0.5h); }

// structs: one that is the program's, one in another order
fn swapped(p: Pair) -> Pair { return Pair(p.b.x, vec2u(p.a, p.b.y)); }
fn nearer(h: Hit) -> Hit { var out = h; out.t *= 0.5; return out; }

// pointers
fn bump(n: ptr<function, u32>) { *n += 1u; }
fn row_sum(rows: ptr<function, array<Row, 3>>) -> u32 { return dot((*rows)[0] + (*rows)[1], vec4u(1)); }
fn total(xs: ptr<storage, array<f32>, read_write>, n: u32) -> f32 {
    var data = 0.0;
    for (var i = 0u; i < min(n, arrayLength(xs)); i++) { data += (*xs)[i] + xs[i]; }
    return data + first(xs) + one(&(*xs)[n + 1]) + one(&xs[2]);
}
fn first(ys: ptr<storage, array<f32>, read_write>) -> f32 { return (*ys)[0]; }
fn one(y: ptr<storage, f32, read_write>) -> f32 { let data_at = 1.0; return *y * data_at; }
fn count(hits: ptr<storage, array<atomic<u32>>, read_write>, i: u32) -> u32 { return add(&(*hits)[i], 2u); }
fn add(sum: ptr<storage, atomic<u32>, read_write>, x: u32) -> u32 { return atomicAdd(sum, x); }
fn gathered(table: ptr<workgroup, array<u32, 16>>, me: u32) -> u32 {
    (*table)[me % 16] = me;
    atomicAdd(&done, 1u);
    workgroupBarrier();
    return (*table)[0] + atomicLoad(&done);
}
fn bright(photo: texture_2d<f32>, how: sampler, at: vec2f) -> f32 { return inner(photo, how, at) * 2.0; }
fn inner(p: texture_2d<f32>, s: sampler, at: vec2f) -> f32 { return textureSampleLevel(p, s, at, 0.0).x; }
fn put(out: texture_storage_2d<rgba8unorm, write>, at: vec2u, c: vec4f) { textureStore(out, at, c); }
fn edge(x: f32) -> f32 { return fwidth(x); }

@group(0) @binding(9) var<storage> elsewhere: array<u32>;
@compute @workgroup_size(1) fn start() { calls = elsewhere[0]; }
