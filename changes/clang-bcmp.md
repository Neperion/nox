- **Optimized Linux programs link with clang.** A program that doesn't use
  the C library, built with `-O` and clang as the C compiler, failed with
  "no definition of bcmp to link with" when it compared strings: clang
  calls the C library's `bcmp` for that unless told not to.
