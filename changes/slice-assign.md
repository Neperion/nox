- **`to* = from*;` between slices copies the items.** (#265) It copied
  nothing and made `to` point to the items of `from`; the same went for
  `p** = from*;` and `x.items* = from*;`. It is now `to[..] = from;`: both
  sides must have the same length. To make `to` point somewhere else, write
  `to = from;`.
