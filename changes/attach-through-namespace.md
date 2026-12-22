- **Methods of a type reached through a namespace.** `Angle :=
  shapes.turns.Angle; Angle.whole := proc(self: Self) -> u32 { ... }`,
  where `turns` is a `namespace` of the module, was "not supported yet",
  in some programs only from the second build on.
