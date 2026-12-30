- **A mistake in the body of a generic procedure is told as fast as a right
  edit is checked.** Everything was checked for it, to say where the
  program uses the instance it is in; the last check's notes tell that now.
  In the compiler, a mistake in `List.append` is told in 0.14 s (was 3.5 and
  more), in `HashMap.get_or_put` in 0.12 s (was 2.9 and more), and in a
  generic procedure of its own in 0.08 s (was 0.7).
- **Editing a procedure of a `with` block, such as `std.sort.sort_by`, no
  longer checks its callers again**: the compiler's check after an edit of
  it takes 0.15 s (was 0.7).
- **The same message for several instances of a generic procedure is told
  once**, for the one that the program uses first. It came again when others
  stood between them: `odd(f32, i32)`, `odd(bool, i32)` and `odd(f32, bool)`
  with one mistake gave three errors, now two.
