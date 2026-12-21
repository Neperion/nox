- **Fixed: building a program while it runs.** On x86-64 Linux, where
  nox links the program itself, `nox build` over a program that was
  running failed with `error: .os(.unexpected(26))`. The old file is now
  replaced, as a linker does: the running program goes on with its own.
  A program that can't be written says so, with its name.
