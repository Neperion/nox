- **Building real programs again is much faster.** What they use and
  small tests don't was slow. A program that asks how much stack a call
  needs (`builtin.stack_need`, so every one with `std.stream.Evented`)
  was compiled twice each time; it is made once now, and only what an
  edit touched again. A file imported by a computed name
  (`import("a.nox" if web else "b.nox")`) had the whole program checked
  after every edit. And big C headers (Vulkan's, `windows.h`) are
  translated in a tenth of the time. A header that is not quite C no
  longer uses all the memory. A Wayland compositor of 49,000 lines is
  built again 0.3 seconds after an edit instead of 3. Files imported by
  a computed name get the same warnings as others.
