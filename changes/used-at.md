- **An error in a generic procedure says which call caused it**: `note: in
  largest(T = *str), used at sort.nox:20:23`. When generic procedures call one
  another there is a note for each, down to the call in your own code. The same
  goes for the methods of `with` blocks and for type functions (`Pair(i32)`).
