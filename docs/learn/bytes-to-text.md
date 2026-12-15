# Moving code to `str`: where the bytes come from

Since `str` became its own type (bytes that are valid UTF-8; see
[chapter 10](../book/10-text.md) and the CHANGELOG), code that mixed the
two no longer compiles until each value says which one it is. The quick
fix that turns every error into `(*str).from_unchecked(...)` makes the
errors go away and throws the check away with them. A better question to
ask of each value is **where it came from**, because that decides the
fix. This page goes through the common origins.

## Paths, arguments and the environment: keep them bytes

What the OS names is bytes: file paths, `main`'s arguments (`*[]*[]u8`),
environment variables, directory entries. On Linux a file name can hold
any byte but `/` and 0, so treating it as text would be wrong. Keep these
`*[]u8` all the way through: `std.path` and `std.fs` take bytes, and an
f-string prints them with `#s` (`f"{path#s}"`, with U+FFFD for what isn't
UTF-8). Turn a path into text only to show it, never to open it.

## Text read from outside: check once, at the edge

A file's contents, a network message, a C library's string: bytes, until
checked. Check them once, where they enter the program, and pass the
`*str` from there on:

- `(*str).parse(bytes)` gives a `Result` (a `Utf8Error` naming the first
  bad byte): for input that may be wrong.
- `(*str).from(bytes)` for bytes that must be text (a panic in `debug`
  and `safe` builds when they aren't).
- `String.from_utf8(a, bytes)` copies checked bytes into a `String`.

## Protocol bytes: stay bytes, check the parts that are text

A protocol line (an HTTP header, a CSV row, a command) is bytes, and its
punctuation is ASCII. Search and split it as bytes (`index_of_scalar`,
`line[a..b]`), then check only the part that is text:

<!-- fragment -->
```nox
header_name := proc(line: *[]u8) -> ?*str {
    colon := line.index_of_scalar(':')? orelse return null;
    name := (*str).parse(line[0..colon]).ok orelse return null;
    return name.trim(" "&);
};
```

## Cutting text: `part`, not `[a..b]`

`text[a..b]` gives bytes (`*[]u8`), even on a `*str`. Where the result
must stay text, cut it with `text.part(a, b)`: positions found by the
text's own methods (`index_of`, `split`, `trim`) fall between characters,
and `part` checks that they do (in `debug` and `safe` builds).

## Owned text: `String.text`

A `String` is `{ text: *mut str, capacity }`. `s.as_str()` is now
`s.text`; there is no implicit `*String` to `*str`. Searching and
comparing are the text's (`s.text.index_of(...)`, `s.text.eq(...)`).
`s.text` is valid until the next call that may grow the string.

## Literals and constants

A string literal is a `str` unless it isn't UTF-8: `"\xff"` is bytes and
an error where text is wanted. Bytes known at compile time become text
with `str.from(bytes)`, checked while compiling.

## When the code really knows

`(*str).from_unchecked(bytes)` and `text.bytes_unchecked()` are for code
that keeps text valid by construction (an encoder writing UTF-8 itself).
`nox audit` lists every one, so keep them few and say why next to each.

## A whole example

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

header_name := proc(line: *[]u8) -> ?*str {
    colon := line.index_of_scalar(':')? orelse return null;
    name := (*str).parse(line[0..colon]).ok orelse return null;
    return name.trim(" "&);
};

test_origins := proc() -> Result(Error) {
    a := std.testing.allocator;
    s := try String.from(a, "config"&);                    // owned text
    defer s mut&.drop(a);
    try s mut&.append(a, ".json"&);
    try expect(s.text.ends_with(".json"&));
    path: *[]u8 = "/etc/app/config.json"&;                 // an OS path: bytes
    try expect(std.path.basename(path).eq("config.json"&));
    raw: [14]u8 = "Host : example";                       // protocol bytes
    try expect(header_name(raw&[..])?.eq("Host"&));
    word := "naïve café"&.part(0, 6);                      // a cut that stays text
    try expect(word.eq("naïve"&));
    return .ok;
};
```
