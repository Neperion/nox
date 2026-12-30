- **More builds after an edit are as quick as most are.** One more procedure
  without a name (`sort_by(items, proc(x, y) { .. })`), or a change to one,
  no longer has the machine code of other files with such procedures laid
  out again: for the compiler itself 0.11 seconds instead of up to 0.4 for a
  debug build. And after an edit of a small procedure that is inlined in
  other files, the next builds no longer make those files' code again.
- **Procedures without a name are named after the one they are in** in the
  program's symbols, as profilers and debuggers show them:
  `f_Checker_block_proc`, not `f_Checker_proc_7`.
