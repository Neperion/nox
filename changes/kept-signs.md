- **Two wrong results in optimized loops.** In a loop that runs on vectors,
  a whole number cut short and then widened again (`i64.from(i16.truncate(x))`)
  lost its sign (`-O safe` and `-O fast`). And on 64-bit ARM, a struct that
  was copied and then read by columns was missing some of its bytes.
