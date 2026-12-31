# 10. Text

Text in Nox is UTF-8, and the type says which bytes are text: a `str` is
bytes that are valid UTF-8, a `[]u8` is any bytes. There's no separate
"string" object with hidden memory: fixed text is a slice (`*str`),
growable text is `String`, and formatting writes straight into wherever
the text is going, without building intermediate strings. This chapter
covers all three, and how bytes become text.

## `str` and `*str`

As chapter 6 showed, a string literal is a `str`, known at compile time,
and `"text"&` is a `*str`, which is what code passes around. A `*str` is
a `*[]u8` too, so the byte methods of `std.mem` work on it (`eq`,
`index_of`, `starts_with`, `count`); the methods of `std.text` give text
back (`trim`, `part`, `split`, `tokenize`):

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_slices_of_text := proc() -> Result(Error) {
    line := "  key = value  "&;
    trimmed := line.trim();                      // a part of `line`, not a copy
    try expect(trimmed.eq("key = value"&));
    try expect(trimmed.starts_with("key"&) and trimmed.ends_with("value"&));
    eq := trimmed.index_of_scalar('=')?;
    key := trimmed.part(0, eq).trim();           // text; `trimmed[..eq]` is bytes
    value := trimmed.part(eq + 1, trimmed.len).trim();
    try expect(key.eq("key"&) and value.eq("value"&));
    try expect("a,b,,c"&.count(","&) == 3 and "banana"&.index_of("na"&)? == 2);
    return .ok;
};

test_split := proc() -> Result(Error) {
    words := 0;
    with it := "the quick  brown fox"&.tokenize() while it mut&.next()? => w: {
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

None of these allocate: `trim` and `part` give parts of the original
text, and `split`/`tokenize` are iterators that hand out parts one at a
time (`lines()` too). The result is only valid while the original text is.

What makes a new text, or a list, takes an allocator: `text.replace(a, from,
to)`, `parts.join(a, ", "&)`, and `collect(a)` for all the parts at once:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_new_text := proc() -> Result(Error) {
    a := std.testing.allocator;
    names := try "ada, grace, alan"&.split(", "&).collect(a);
    defer a.free(names);
    try expect(names.len == 3 and names.has("grace"&));
    again := try names.join(a, " & "&);
    defer a.free(again);
    try expect_equal_strings("ada & grace & alan"&, again);
    slashes := try "src\\main.nox"&.replace(a, "\\"&, "/"&);
    defer a.free(slashes);
    try expect_equal_strings("src/main.nox"&, slashes);
    return .ok;
};
```

`text.part(a, b)` is the text between two byte positions; both must fall
between characters (in `debug` and `safe` builds, one that cuts a
character in two is a panic). `text[a..b]` gives the same bytes as a
`*[]u8`, and `text[i]` a byte: indexing is about bytes, whatever they
point into.

## Bytes and text

Bytes from outside (a file, the network, a C library, a file name) are a
`*[]u8`: nothing says they are UTF-8. They become text through a check:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_bytes := proc() -> Result(Error) {
    good: [6]u8 = "naïve";
    text := try (*str).parse(good&[..]);         // text, or the error saying why not
    try expect(text.eq("naïve"&));
    bad: [2]u8 = [0xc3, 0x28];
    try expect((*str).parse(bad&[..]) == .err);
    sure := (*str).from(good&[..]);              // a panic if they aren't (debug and safe builds)
    try expect(sure.len == 6);
    return .ok;
};
```

`(*str).parse(bytes)` returns the error (a `Utf8Error`) when the bytes
aren't UTF-8; `(*str).from(bytes)` is for bytes that must be text, such
as a copy of some, and in `debug` and `safe` builds it panics, naming the
first bad byte. `str.from(bytes)` does the check while compiling, for
bytes known then. `(*str).from_unchecked(bytes)` takes them as text
without looking, for code that knows; `nox audit` lists each one.

The compiler checks what it can see. A literal that isn't UTF-8
(`"\xff"`) can be a `[]u8` or a `[N]u8` but not a `str`, and the error
names the byte; giving bytes where text is wanted is an error that names
the three ways above. The other way is free: text is bytes.

Changing text goes through its methods. A `*mut str` can't be written
byte by byte (`s[0] = x` could cut a character in two) and doesn't turn
into a `*mut []u8`; `to_upper_ascii`, `to_lower_ascii` and `String`'s
methods keep it UTF-8. `text.bytes_unchecked()` hands out the bytes for
code that keeps them UTF-8 itself (also listed by `nox audit`).

## Characters and UTF-8

A `char` is one character: a Unicode **code point**, in 4 bytes. A `*str`
holds the UTF-8 *encoding*: one byte per ASCII character, two to four for
the rest. So `.len` counts bytes, indexing gives bytes (`u8`), and
`chars()` gives the characters:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
unicode := std.unicode;

test_utf8 := proc() -> Result(Error) {
    word := "naïve"&;
    try expect(word.len == 6);                   // ï takes two bytes
    try expect(try unicode.utf8_count(word) == 5);   // five code points
    letters: [5]char;
    n: usize = 0;
    with it := word.chars() while it mut&.next()? => c: {
        letters[n] = c;
        n += 1;
    }
    try expect(letters[2] == 'ï' and word[0]* == 'n');
    buf: [4]u8;
    try expect(unicode.utf8_encode('💯', buf mut&) == 4);  // a character's bytes
    return .ok;
};
```

A literal is what its place asks for: `'n'` is a `u8` beside `word[0]*` and
a `char` beside `letters[2]`; `x := 'n'` is a `char`. A `char` isn't a
number, though. It compares and goes through a `switch`, but `c + 1` is an
error; its number is `u32.from(c)`, and back, `char.from(n)` (which panics
when no character has that number) or `char.new(n)` (null then):

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// the sum of the digits in a text, whatever else is there
digit_sum := proc(text: *str) -> u32 {
    sum: u32 = 0;
    with it := text.chars() while it mut&.next()? => c: {
        sum += u32.from(c.digit_value(10)? orelse 0);
    }
    return sum;
};

next_letter := proc(c: char) -> char {
    switch c {
        'z' do { return 'a' }
        'a'..'z' do { return char.from(u32.from(c) + 1) }
        else { return c }
    }
};

test_char := proc() -> Result(Error) {
    try expect(digit_sum("n° 42, 3 €"&) == 9);
    try expect(next_letter('c') == 'd' and next_letter('é') == 'é');
    try expect(char.new(0xe9)? == 'é' and char.new(0xd800) == null);
    c := 'é';
    try expect(f"{c} {c#x}"&.eq("é e9"&));         // the character, its number
    return .ok;
};
```

For bytes that may not be UTF-8, `std.unicode` validates and decodes
(`utf8_validate`, `utf8_decode`, `utf8_count`) and walks what is there
(`code_points`), turning invalid bytes into U+FFFD.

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
cluster).

Where a line may end isn't only at spaces: Chinese and Japanese have
none, a line may end after a hyphen, and never before a comma or between
`$` and `5`. `unicode.line_breaks` walks the places the rules of UAX #14
allow, so wrapping text is keeping the last one that fits:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
unicode := std.unicode;

// `text` in lines of at most `columns` columns.
wrap := proc(out: *mut List(u8), a: Allocator, text: *str, columns: usize) -> Result(Error) {
    line: usize = 0;        // where the line starts,
    fits: usize = 0;        // and the last place it may end
    with it := unicode.line_breaks(text) while it mut&.next()? => b: {
        if fits > line and unicode.text_width(text[line..b.at].trim_end(" "&)) > columns {
            try out.extend(a, text[line..fits].trim_end(" "&));
            try out.append(a, '\n');
            line = fits;
        }
        fits = b.at;
    }
    try out.extend(a, text[line..]);
    return .ok;
};

test_wrap := proc() -> Result(Error) {
    a := std.testing.allocator;
    out: List(u8) = .{ };
    defer out mut&.drop(a);
    try wrap(out mut&, a, "A well-known price: $5, or 百円です。"&, 10);
    try expect(out.elems.eq("A well-\nknown\nprice: $5,\nor 百円で\nす。"&));
    return .ok;
};
```

Tables come from the Unicode Character Database, version
`unicode.VERSION`.

## `String`: text that grows

`String` is growable text, always valid UTF-8. It is shaped like a
`List(u8)`: where a list has `elems` and `capacity`, a `String` has
`text`, a `*mut str`, and `capacity`. Reading goes through `s.text`, like
any other text; the methods that change it keep the encoding intact:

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
    try expect(s.text.eq("Hello, wörld!"&));
    try expect(s&.len() == 14 and s&.count_chars() == 13);
    try s mut&.replace(a, "wörld"&, "Nox"&);
    s mut&.to_upper_ascii();
    try expect(s.text.eq("HELLO, NOX!"&));
    try expect(s.text.index_of("NOX"&)? == 7 and s mut&.pop()? == '!');
    try expect(s.text.len == 10);
    return .ok;
};
```

Its methods: `from`, `from_utf8` (bytes from outside, checked), `len`
(bytes), `count_chars`, `append`, `append_char`, `print` (an f-string,
below), `insert`, `remove_range`, `pop`, `truncate`, `clear`, `reserve`,
`replace`, `chars` (an iterator of `char`s), `to_upper_ascii`,
`to_lower_ascii`, `clone`, `to_owned_str`, `drop`. Searching and
comparing are the text's own (`s.text.index_of(...)`,
`s.text.starts_with(...)`). Like every container, it takes the allocator
at each call that may allocate.

`s.text` is the text the string has *now*: appending may move it, so
don't keep it across an `append` (chapter 9's third lifetime rule catches
the obvious cases).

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

Text prints as itself: a `*str`, a `String`'s `text`, a C string. Bytes
(`*[]u8`, `[N]u8`) print as what they are, numbers like any other slice
(`[104, 105]`); `{bytes#s}` prints them as text, with U+FFFD for each
byte that isn't UTF-8. So what an f-string makes is always UTF-8, and
`write_to` and `allocate` give a `*mut str`.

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
    try expect(s.text.eq("3 + 3 = 6"&));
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
