- **A literal's address given to a generic procedure takes its type from
  the other arguments.** `items.eq([1, null]&)` and
  `items.eq([.{ .name = null }]&)` were errors (`cannot infer a type for
  'null'`, `not supported yet`), since `null` has no type of its own, and
  `total(items, [.{ .n = 1 }]&)` had `no matching instance`. The type now
  comes from the receiver or from the argument that has one.
