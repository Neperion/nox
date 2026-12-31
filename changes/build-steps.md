- **`build.nox` names a project's programs.** `programs := .{ .kernel =
  .{ .main = "src/kernel.nox", .target = "x86_64-freestanding",
  .linker_script = "src/kernel.ld", .out = "build/kernel.elf" } };`: then
  `nox build kernel` builds it with those options, `nox run`, `nox test` and
  `nox check` take a name too, and `nox build` alone builds them all.
- **Steps: files that a Nox program makes before a build.** `steps := .{
  .planets = .{ .run = "tools/planets.nox", .makes = "src/planets.nox" } };`:
  a build that reads `src/planets.nox` first runs the tool, if the tool, a
  file it read, its arguments or the made file changed since. What it reads
  isn't listed: the standard library notes it. `nox step` lists the steps,
  `nox step NAME` runs one, and `nox step --check` fails in CI when a made
  file is out of date. `build.nox` is still a list that is read and never run,
  and the steps of a package never run.
