- **Builds after a declaration is added keep the generic procedures.** A
  type, constant or procedure added to a file, or changed there, had all
  that generic procedures were made of the file's own types compiled again.
  Now it is only what can tell the difference. Rebuilding the compiler after
  adding a private procedure takes 0.15 to 0.26 s instead of 0.3 to 0.7 s,
  depending on the file.
