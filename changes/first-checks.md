- **The first check and the first build of a program are faster.** All files
  it is made of are found from their texts and read and parsed on every
  core at once, and the C compiler starts with the C headers they name
  meanwhile. From an empty cache, `nox check` of a program of 49,000 lines
  that imports Vulkan's header takes 330 ms instead of 390, and `nox build`
  of `hello` 39 ms instead of 45.
