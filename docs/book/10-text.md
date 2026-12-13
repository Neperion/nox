# 10. Text

Text in Nox is bytes, encoded in UTF-8. There's no separate "string"
object with hidden memory: a fixed string is a slice of bytes (`*str`),
growable text is a list of bytes that keeps them valid (`String`), and
formatting writes straight into wherever the text is going, without
building intermediate strings. This chapter covers all three.

## `str` and `*str`

As chapter 6 showed, a string literal is a `str` (`[]u8`), known at
compile time, and `"text"&` is a `*str`, a slice, which is what code
passes around. Slices of bytes have the methods text needs, from
`std.mem`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_slices_of_text := proc() -> Result(Error) {
    line := "  key = value  "&;
    trimmed := line.trim(" "&);                  // a part of `line`, not a copy
    try expect(trimmed.eq("key = value"&));
    try expect(trimmed.starts_with("key"&) and trimmed.ends_with("value"&));
    eq := trimmed.index_of_scalar('=')?;
    key := trimmed[..eq].trim(" "&);
    value := trimmed[eq + 1..].trim(" "&);
    try expect(key.eq("key"&) and value.eq("value"&));
    try expect("a,b,,c"&.count(","&) == 3 and "banana"&.index_of("na"&)? == 2);
    return .ok;
};

test_split := proc() -> Result(Error) {
    words := 0;
    with it := "the quick  brown fox"&.tokenize(" "&) while it mut&.next()? => w: {
        try expect(w.len > 0);
        words += 1;
    }
    try expect(words == 4);                      // tokenize skips empty parts
    parts := 0;
    with it := "a,,b"&.split(","&) while it mut&.next()? => _ { parts += 1 }
    try expect(parts == 3);                      // split keeps them
    return .ok;
};
```

None of these allocate: `trim` and indexing give parts of the original
slice, and `split`/`tokenize` are iterators that hand out parts one at a
time. The result is only valid while the original text is.

## Characters and UTF-8

A character literal (`'a'`, `'é'`, `'💯'`) is the character's Unicode
**code point**, an integer. A `*str` holds the UTF-8 *encoding*: one
byte per ASCII character, two to four for the rest. So `.len` counts
bytes, and indexing gives bytes:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
unicode := std.unicode;

test_utf8 := proc() -> Result(Error) {
    word := "naïve"&;
    try expect(word.len == 6);                   // ï takes two bytes
    try expect(try unicode.utf8_count(word) == 5);   // five code points
    letters: [5]u32;
    n: usize = 0;
    with it := unicode.code_points(word) while it mut&.next()? => cp: {
        letters[n] = cp;
        n += 1;
    }
    try expect(letters[2] == 'ï' and u32.from('ï') == 0xef);
    buf: [4]u8;
    len := try unicode.utf8_encode('💯', buf mut&);  // a code point back to bytes
    try expect(len == 4);
    return .ok;
};
```

`std.unicode` validates and decodes UTF-8 (`utf8_validate`,
`utf8_decode`, `utf8_count`), encodes code points (`utf8_encode`), and
iterates over them (`code_points`), turning invalid bytes into U+FFFD.

What a reader sees as one character can take several code points: an
`e` and a combining accent, a flag (two regional indicators), a family
emoji joined by U+200D. These are **grapheme clusters**, and
`unicode.graphemes` walks them (by the rules of Unicode's UAX #29). A
terminal gives each one zero, one or two columns, which
`unicode.text_width` adds up:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
unicode := std.unicode;

test_graphemes := proc() -> Result(Error) {
    text := "e\u{301}🇫🇷!"&;                       // é written as e + accent, a flag, !
    try expect(try unicode.utf8_count(text) == 5);
    n: usize = 0;
    with it := unicode.graphemes(text) while it mut&.next()? => g: {
        n += 1;
    }
    try expect(n == 3);
    try expect(unicode.text_width(text) == 4);     // the flag takes two columns
    try expect(unicode.text_width("日本"&) == 4);
    return .ok;
};
```

Cursor movement and deletion in an editor go by clusters, and laying text
out in a terminal goes by `text_width` (or `grapheme_width` cluster by
cluster). Tables come from the Unicode Character Database, version
`unicode.VERSION`.

## `String`: text that grows

`String` is growable text, always valid UTF-8. It is a `List(u8)` inside
(`s.bytes`), with methods that keep the encoding intact:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_string := proc() -> Result(Error) {
    a := std.testing.allocator;
    s := try String.from(a, "Hello"&);
    defer s mut&.drop(a);
    try s mut&.append(a, ", wörld"&);
    try s mut&.append_char(a, '!');
    try expect(s&.eql("Hello, wörld!"&));
    try expect(s&.len() == 14 and s&.count_chars() == 13);
    try s mut&.replace(a, "wörld"&, "Nox"&);
    s mut&.to_upper_ascii();
    try expect(s&.eql("HELLO, NOX!"&));
    try expect(s&.find("NOX"&)? == 7 and s mut&.pop()? == '!');
    view: *str = s&.as_str();                    // a *str of its current bytes
    try expect(view.len == 10);
    return .ok;
};
```

Its methods: `from`, `from_utf8` (bytes from outside, checked), `as_str`,
`len` (bytes), `count_chars`, `append`, `append_char`, `print` (an
f-string, below), `insert`, `remove_range`, `pop`, `truncate`, `clear`,
`reserve`, `replace`, `find`, `contains`, `starts_with`, `ends_with`,
`eql`, `chars` (an iterator over code points), `to_upper_ascii`,
`to_lower_ascii`, `clone`, `to_owned_str`, `drop`. Like every container,
it takes the allocator at each call that may allocate.

`s&.as_str()` is a view of the bytes the string has *now*: appending may
move them, so don't keep the view across an `append` (chapter 9's third
lifetime rule catches the obvious cases).

## Format strings

An f-string, `f"..."`, contains expressions in braces, each followed by
an optional `#spec`:

```nox
std := import("std.nox");
using std.prelude;

Point := struct { x: i32, y: i32 };

main := proc() {
    n := 255;
    pi := 3.14159265;
    name := "Nox"&;
    p := Point{ 3, -4 };
    println(f"{n} {n#x} {n#X} {n#b} {n#o} {n#x#}");
    println(f"[{n#5}] [{n#<5}] [{n#^7}] [{n#05}] [{n#+}]");
    println(f"{pi#.2} {pi#10.3} {1234567#_} {1e10#e}");
    println(f"{name} {name#?} [{name#>6}]");
    println(f"{p} {n = } {'A'#c}");
    maybe: ?u8 = null;
    println(f"{maybe} {[1, 2, 3]} {(true, 2.5)}");
};
```

```output
255 ff FF 11111111 377 0xff
[  255] [255  ] [  255  ] [00255] [+255]
3.14      3.142 1_234_567 1.000000e+10
Nox "Nox" [   Nox]
Point{ .x = 3, .y = -4 } n = 255 A
null [1, 2, 3] (true, 2.5)
```

The specifier follows Python's order, `[<|^|>][+][0][width][_][.precision][type][#]`:
alignment, sign, zero padding, width, digit grouping, precision, then a
type (`d x X b o c e f g s ? p`) and `#` for a `0x`-style prefix. `{x = }`
prints the expression's text first, handy for debugging. Structs,
unions, tuples, arrays, slices and optionals print themselves, by
reflection over their types (chapter 13).

### A `Format` is not a string

An f-string whose values are all known at compile time is simply a
string, a `str` value like a literal (`f"..."&` is a `*str`). One that prints run-time values is a **`Format`**: a small value
holding pointers to the values it prints and the procedure, generated by
the compiler, that formats them. Nothing is formatted until something
receives the `Format` and writes it out, straight into its own
destination:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

log := proc(level: *str, message: Format) {
    println(f"[{level}] {message}");          // a Format inside another one
};

test_format := proc() -> Result(Error) {
    a := std.testing.allocator;
    user := "ada"&;
    tries := 3;
    log("warn"&, f"{user} failed {tries} times");   // formatted once, into stdout's buffer

    buf: [64]u8;
    text := try f"{user}:{tries}".write_to(buf mut&);     // into a buffer of yours
    try expect(text.eq("ada:3"&));

    owned := try f"{user}/{tries}".allocate(a);          // into new memory
    defer a.free(owned);
    try expect(owned.eq("ada/3"&) and f"{tries * 100}".len() == 3);

    s: String = .{ };
    defer s mut&.drop(a);
    try s mut&.print(a, f"{tries} + {tries} = {tries + tries}");   // appended in place
    try expect(s&.eql("3 + 3 = 6"&));
    return .ok;
};
```

So `log` above never builds the message as a string: `println` formats
`level` and then `message`, both straight into stdout's buffer. An
f-string allocates nothing.

The price is that a `Format` can't be *kept*: it points to the variables
of the procedure that wrote it, which are gone once that procedure
returns. A variable, a field, a global or a return value can't hold one;
the compiler refuses. Pass it down (a parameter can take one), or turn it
into text with `write_to` or `allocate`. A string value converts to a
`Format`, so a procedure taking a `Format` takes ordinary strings too:
`panic("no input")`, or `panic(text*)` with `text: *str`.

## Parsing numbers

Every integer and float type can parse text: `i32.parse("-42"&)`,
`u8.parse("ff"&, 16)` (any base from 2 to 36, `_` allowed between
digits) and `f64.parse("2.5e3"&)` return a `Result` with a precise error
(`ParseIntError`: `empty`, `invalid_character` with the byte's index,
`overflow`). `std.parse` has the lower-level pieces.

## Exercises

1. Write `count_words(text: *str) -> usize` with `tokenize`, splitting on
   spaces, tabs and newlines.
2. Write `title_case(a, text) -> Result(AllocError, String)` that
   capitalizes the first letter of every word (ASCII only). What would it
   take to handle `é`?
3. Write a table printer: given names and scores, print them in two
   aligned columns with `{name#<12}{score#>6}`.
