- **A large struct written over a place isn't built on the stack first.**
  `app = .{ .window = window }`, where `App` also has a field that is left
  `undefined` or an array of one item (`[0].repeat(n)`), was made in a
  temporary of the struct's full size and then copied, by Nox's own code
  generator. A page whose `App` holds its pixels ended at its start: such
  a struct is larger than its stack of 1 MB. Now the values are worked
  out first and stored where they go, and nothing is copied for what is
  left `undefined`.
