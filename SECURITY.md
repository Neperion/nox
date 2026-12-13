# Security

Nox is a compiler, so a security problem is usually a **miscompilation that
removes a safety check**: a bounds, null, overflow or use-after-free check
that `debug` or `safe` mode promises but the generated code skips, or code
the compiler accepts outside what `nox audit` lists.

Please report those privately through GitHub's
[private vulnerability reporting](https://github.com/Neperion/nox/security/advisories/new)
rather than in a public issue. You'll get an answer within a week. Other
bugs, including crashes of the compiler itself, go in public issues.

Only the latest 0.x release is supported.
