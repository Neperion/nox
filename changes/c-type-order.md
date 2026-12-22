- **Release builds no longer fail on a procedure type that takes another.**
  With `-O safe`, `fast` or `small` (and `--backend c`), the C compiler
  could stop at "unknown type name 'Proc_…'" when a pointer to a
  procedure had a parameter that is itself a pointer to a procedure: the
  C declared the two in the order of their names.
