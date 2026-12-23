- **The same files give the same program.** On Linux, a debug build of a
  program that uses the C library held the name of the temporary folder
  its C was compiled in, so that two builds differed in a few bytes of
  their debug information.
