- **A tuple at a file's top level works in the other files.** `PAIR := (3,
  true);` was an error (`expected a type, found the number 3`) when another
  file named it, or when `nox build` followed a `nox check` that found
  nothing wrong. So was a constant that asks what a module has
  (`import("x.nox").has.decl("name")`).
- **`import("x.nox");` by itself always adds its methods.** They were
  missing when `nox build` followed a `nox check`.
