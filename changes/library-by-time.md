- **Rebuilds of small programs are quicker.** A build looks at the size and
  the time of the standard library's files instead of reading them, and
  reads only those the program uses. Hello world after an edit builds in
  14 ms instead of 18, the first build of another small program in 13 ms
  instead of 17, and a build with nothing to do takes 2.1 ms instead of 3.6.
- **A mistake in a library file the program doesn't use no longer stops
  its next build.** With a cache, a syntax error in the body of a procedure
  of the standard library was said although nothing needed that procedure;
  a build from nothing said nothing.
