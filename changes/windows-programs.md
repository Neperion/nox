- **Programs with a window are built on Windows without MinGW.** Three
  things still sent them to a C compiler: `extern "runtimeobject"` (the
  Windows Runtime, which media asks for gamepads) wasn't known as one of
  Windows' own libraries, a package's native library asked for one even
  where the program uses nothing of it (gpu's, for each program with ui),
  and `--cflag -mwindows`, a program without a console, built an optimized
  one through C. `docs/learn/windows.md` goes from setup to a release.
