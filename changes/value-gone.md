- **Using a pointer to a value that is no longer in its optional or union
  is an error.** `s := stage? mut&; stage = null; s*.score += 1;` compiled
  and wrote to what `stage` had held, and so did a pointer into a union
  (`if shape.circle mut& => c:`) after `shape` became another variant. The
  compiler follows both within a procedure, through branches, loops and
  `defer`s; a new value of the same variant is where the old one was, so
  the pointer is good after that.
- **A use after `drop` is found in more places**: what lies in an optional
  or a union (`x? mut&.drop(a);` twice, `switch u { .list mut& => l: ... }`
  that drops it, then `u.list`), and in a `static`.
- **Two correct programs were refused as uses after a `drop`.** With
  `p := here.at*.list mut&;`, `p` counted as the list `here.at` led to even
  after `here.at` was changed; and a list given a new value through a copy
  of its pointer (`keep := p;`) still counted as dropped.
