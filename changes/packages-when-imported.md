- **A package is downloaded when the program imports it.** A build used to
  download and link everything its `build.nox` names, and all that those
  packages name. Now it takes a package when one of the program's files
  imports it, and a native library when a file below its `build.nox` is in
  the program. So a library can name a package that only one of its files
  needs: programs that don't import that file don't download it, and don't
  link it. `nox fetch` still downloads everything.
