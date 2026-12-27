- **`x?` is the value inside `x`, not a copy of it.** `s := x? mut&;`,
  `x? mut&.method()` and `x?.items mut&.append(a, v)` compiled and worked
  on a hidden copy, so what they changed was lost, while `if x? mut& => s:`
  and `x? mut& orelse return` pointed into `x`. Now all of them do, and
  `x?.n = 7`, `x?[i] = v`, `x? = v` and `x? += 1`, which were errors,
  change `x`. So `x? mut&` where `x` can't change (through a `*?T`, or a
  constant) is an error: take a copy first (`v := x?; v mut&.method();`)
  if that is what the code wants. `return this*.x?&;` is allowed, and
  returning `x?&` or a union's `u.name&` of a local variable is an error,
  like `x&`.
