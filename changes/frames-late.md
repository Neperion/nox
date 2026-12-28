- **Procedures that mostly return at once cost less to call.** With
  `-O safe` and `-O fast` on x86-64 Linux, a procedure such as one that
  appends to a list and only sometimes has to grow it makes its stack frame
  and saves registers only on the way that needs them, not each time. The
  compiler itself takes 1% fewer instructions.
