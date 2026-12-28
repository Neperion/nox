- **A file full of mistakes no longer takes all memory.** The compiler finds
  each syntax error of a file by setting parts of it aside, which takes up to
  some hundred parses, and it did that again for each file that imports it:
  a broken module of 15,000 lines imported by 8 files took 34 s and 8 GB. It
  is done once now, in the same memory: 0.3 s and 60 MB.
- **First release builds take 5% less time.** The optimizer looks at less of
  a program twice: the compiler builds itself with `-O fast` in 3.9 s instead
  of 4.1 s.
