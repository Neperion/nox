- **An edit rebuild keeps more of the machine code it made.** The
  cache now keeps closures (lowering takes the variables a closure
  uses without writing their C), a literal written as a field's default
  (`skip: *[]T = []&`, by its bytes), and instances that name a type of
  `lib/builtin.nox` or of a C header first used while lowering
  (`u32.read`, atomics, `std.mem.zeroes` of a C struct); the types
  `Thread.spawn` and `Pool.spawn` hand their threads are declared at
  their module's top level, so the cache can name them. Before, each
  such procedure was lowered again after every edit, and the module it
  belongs to (`std/mem.nox`'s instances among them) couldn't be taken
  whole. The compiler's own edit rebuild takes 0.64 s instead of 0.82 s
  (lowering 32 ms instead of 180 ms; 164 units taken whole instead of
  143).
