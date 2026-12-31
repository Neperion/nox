- **A struct that holds itself is an error.** `Node := struct { next: ?Node };`
  passed `nox check` and then crashed the compiler, or gave "not supported
  yet". Now it says which field it is, through which other types, and that a
  pointer (`?*Node`) can be held.
