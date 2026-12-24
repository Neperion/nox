- **Smaller debug builds that debuggers load faster.** A program's debug
  information describes each struct and union once, where it had them again
  for every file that uses them: a Wayland compositor of 49,000 lines
  goes from 8.2 to 6.2 MB, and gdb starts on it in 0.10 s instead of
  0.22 s.
