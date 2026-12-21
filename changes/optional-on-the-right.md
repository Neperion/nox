- **`p == q` compiles when `q` is an optional.** With `p: T` and `q: ?T`,
  only `q == p` did; the other way round was an error ("they are different
  types", "cannot convert value of type '?T'" or "not supported yet").
- **Comparing an optional slice with a slice is an error, as comparing two
  slices is.** `name == other` with `name: ?*str` and `other: *str`
  compiled and compared the addresses, so two equal texts at different
  addresses were unequal. The same goes for an optional of a struct that
  holds a slice. Compare the contents: `name? => n: and n.eq(other)`.
