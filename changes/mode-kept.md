- **What else is in the cache no longer changes a program.** A build with
  `-O fast` after one with `-O safe` took over some procedures that call
  themselves as `-O safe` had made them, not as loops; and a program with a
  procedure left to the C compiler could number procedures of the same name
  in another order after another program's build. Both ran right, but weren't
  the same bytes as a build without the cache.
