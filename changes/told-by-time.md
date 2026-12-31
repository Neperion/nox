- **A check after an edit no longer reads the files that didn't change.** A
  file is known to be as it was by its size and the time that the system
  notes for every change of it, which programs can't set (`cp -p` and
  archives set another). The compiler checked again with nothing changed
  takes 1.6 ms instead of 5.7, on Linux.
- **More files stay unparsed after an edit**: those that declare C
  procedures, import C headers or packages, or have namespaces; and while a
  mistake stays in the program, all that have none.
- **A name declared twice no longer hides the other mistakes.** What parses
  but can't stand (a name declared again, a second `export` list, an exported
  name that nothing declares) is set aside, as what doesn't parse is, and the
  rest of the program is checked. Checks after an edit stay as quick while it
  is there: 26 ms for the compiler instead of 890.
- **A `using` that names nothing is one error**, and no longer one in each
  procedure behind it: what names a builtin type there is checked as usual.
- **A check after an edit says what a first one says**: it told errors in
  procedures that only code for another system names, where another file has
  such code and a procedure of the same name, and in namespaces like that; and
  it could leave one out where a table was the first to name a procedure.
