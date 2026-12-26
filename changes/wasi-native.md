- **Programs for `wasm32-wasi` are built without Clang and wasi-libc.** Nox
  makes the module itself, as it does those for a page, and std calls the
  WASI host itself (`lib/std/os/wasi.nox`). A terminal editor is built in
  0.16 s instead of 1.4 s, and in 0.04 s after an edit instead of 1.3 s;
  the compiler with `-O small` in 3.1 s instead of 46 s. `examples/hello.nox`
  is 8.4 KB instead of 20 KB. A program that uses C, assembly, `-l`
  or `--backend c` is made by Clang as before, and `builtin.target.libc` is
  false for the others.
- **`extern "wasi_snapshot_preview1" f: proc(...)` imports a WASI host's call**
  in a program for `wasm32-wasi`, where the name was taken for a library's.
- **`std.fs.delete_tree` deletes large folders under WASI.** The host counts
  the entries it has listed, so deleting some while reading the folder
  skipped others, and the folder, not empty, stayed.
