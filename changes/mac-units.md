- **macOS programs rebuild faster after an edit.** A debug build for macOS
  on Apple silicon keeps its machine code file by file between builds, as
  the other systems' do: what nox does for the compiler after a one-line
  edit takes about 0.24 s instead of 0.6 s. Apple's linker then makes the
  program, as before.
