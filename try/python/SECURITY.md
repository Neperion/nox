# Security

Please report a security problem in private, through [a private
advisory](https://github.com/Neperion/python/security/advisories/new), not in
an issue. You get an answer within a week.

What counts: memory that is read or written outside of what Python lent, an
object that is freed too early, or a crash, from any arguments a Python
program can pass to a module's function.

`python.start` runs the `python3` that is on the `PATH` (or the one it is
given) and loads its library into the program. A program that runs with more
rights than its caller should name the Python it trusts: `python.start(.{
.program = "/usr/bin/python3"& })`.
