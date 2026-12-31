- **Checks after an edit stay quick with a mistake that isn't told.** One in
  a procedure or a namespace that only code for another system uses had
  everything checked again each time, to know that it isn't used here. Now
  only what names it is looked at: a check of the compiler takes 11 to 50 ms
  instead of 1.1 to 1.4 s.
- **A wrong type is told also where nothing uses the variable**, if that starts
  `undefined`: `static rows: [ROWS]u8 = undefined;` with no `ROWS`, or a
  constant without a value. So far only those that something uses were told.
- **"unused import" isn't lost** in a check after an edit that took out
  what used it beside a procedure that doesn't parse.
