- **`nox stack` needs no C compiler where Nox writes the machine code.** It
  also works for macOS programs from any system now (it failed), and
  describes the program `nox build` makes: which procedures became part of
  others and which pointers they still call through come from its machine
  code. In a program without an OS only the start-up is still measured by
  the C compiler, once.
- **`nox stack` and `nox size` take what an edit didn't change from the
  cache, as `nox build` does.** After an edit, `nox stack` on a terminal
  editor takes 40 ms (225 before), on a Wayland compositor 250 ms (1.2 s), on
  the compiler 1.2 s (4.2 s); `nox size` on the compositor 265 ms (640).
  Asked again when nothing changed, `nox stack`, `nox size` and `nox audit`
  say it again in 3 to 10 ms.
- **`nox size` could show a procedure's size under the name of another.** Two
  procedures of one name in different files could have their places
  exchanged.
