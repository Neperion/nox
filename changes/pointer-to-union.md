- **`p.name => v:` and `p.name orelse d`, where `p` points to a union, say
  what is wrong.** `nox check` found nothing, and a build stopped at "not
  supported yet". Now both say that `name` is reached through a pointer:
  `p*.name => v:`, as for any other member.
