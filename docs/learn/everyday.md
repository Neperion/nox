# More than a hundred everyday tasks

What programs do all day, each in the few lines it takes in Nox: cut a text
apart, count words, copy a folder, read JSON, answer a web request. Look for
yours (Ctrl+F finds words of the comments), and copy it. Before you write a
helper of your own, look here: chances are that the library has it.

Every block on this page is a whole program, compiled and run by the test
suite. In the ones made of `test_...` procedures, each procedure is one task
or more, and `nox test` runs them; `expect_equal(3, x)` fails the test, and
says what `x` is, unless it is 3. [Nox by example](tour.md) explains the
language itself, [what to use for what](what-to-use.md) says when threads, an
event loop or the graphics card are worth it, and
[the standard library](../reference/stdlib.md) lists all there is.

## Text

Text is a `*str`: UTF-8 that you read, wherever it is kept. What gives you
*new* text takes an allocator (`a`), and `defer a.free(...)` beside it gives
the memory back at the end of the block.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// Split at a separator
test_split := proc() -> Result(Error) {
    with it := "red,green,blue"&.split(","&) while it mut&.next()? => color: {
        try expect(color.len >= 3);
    }
    // or all the parts at once, in new memory
    a := std.testing.allocator;
    colors := try "red,green,blue"&.split(","&).collect(a);
    defer a.free(colors);
    return expect_equal_strings("blue"&, colors[2]*);
};

// The words of a text, whatever space is between them
test_words := proc() -> Result(Error) {
    n := 0;
    with it := "  the cat\tsat \n"&.tokenize() while it mut&.next()? => word: {
        n += 1;
        try expect(word.len == 3);
    }
    return expect_equal(3, n);
};

// The lines of a text
test_lines := proc() -> Result(Error) {
    longest: usize = 0;
    with it := "first\r\nsecond\n"&.lines() while it mut&.next()? => line: {
        longest = std.math.max(longest, line.len);
    }
    return expect_equal(6, longest);
};

// Put texts together
test_join := proc() -> Result(Error) {
    a := std.testing.allocator;
    line := try ["a"&, "b"&, "c"&]&.join(a, ", "&);
    defer a.free(line);
    try expect_equal_strings("a, b, c"&, line);
    // a few of any type: an f-string
    name := "Ada";
    greeting := try f"Hello {name}, you have {3} messages".allocate(a);
    defer a.free(greeting);
    return expect_equal_strings("Hello Ada, you have 3 messages"&, greeting);
};

// Build a text piece by piece
test_build := proc() -> Result(Error) {
    a := std.testing.allocator;
    s: String = .{ };
    defer s mut&.drop(a);
    for i: in 1..4 {
        try s mut&.print(a, f"{i} ");
    }
    try s mut&.append(a, "go!"&);
    return expect_equal_strings("1 2 3 go!"&, s.text);
};

// Replace
test_replace := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := try "one fish, two fish"&.replace(a, "fish"&, "birds"&);
    defer a.free(text);
    return expect_equal_strings("one birds, two birds"&, text);
};

// Cut space, or other characters, off the ends
test_trim := proc() -> Result(Error) {
    try expect_equal_strings("hello"&, "  hello \n"&.trim());
    return expect_equal_strings("hello"&, "--hello--"&.trim("-"&));
};

// Does it start with, end with, contain...?
test_contains := proc() -> Result(Error) {
    url := "https://example.com/logo.png"&;
    try expect(url.starts_with("https://"&) and url.ends_with(".png"&));
    try expect_equal_strings("example.com/logo.png"&, url.strip_prefix("https://"&)?);
    return expect(url.contains("example"&));
};

// Where is it, and how often?
test_position := proc() -> Result(Error) {
    text := "banana"&;
    try expect(text.index_of("an"&)? == 1 and text.last_index_of("an"&)? == 3);
    try expect(text.index_of("x"&) == null);
    return expect_equal(2, text.count("an"&));
};

// Cut in two at the first `=`
test_split_once := proc() -> Result(Error) {
    (name:, value:) = "greeting = a=b"&.split_once("="&)? orelse return fail();
    try expect_equal_strings("greeting"&, name.trim());
    return expect_equal_strings("a=b"&, value.trim());
};

// Capitals and small letters
test_case := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := try a.dupe_str("Hello"&);
    defer a.free(text);
    text.to_upper_ascii();
    try expect_equal_strings("HELLO"&, text);
    return expect(std.ascii.eq_ignore_case("Hello"&, "hELLO"&));
};

// The characters of a text
test_characters := proc() -> Result(Error) {
    text := "naïve"&;
    try expect_equal(6, text.len);             // bytes
    n := 0;
    last: char = ' ';
    with it := text.chars() while it mut&.next()? => c: {
        n += 1;
        last = c;
    }
    return expect(n == 5 and last == 'e');
};

// Find and replace by a pattern
test_regex := proc() -> Result(Error) {
    a := std.testing.allocator;
    date := try std.regex.compile(a, `(\d+)-(\d+)-(\d+)`&);
    defer date.drop(a);
    text := "from 2026-12-30 on"&;
    found := (try date.find(a, text))? orelse return fail();
    try expect_equal_strings("2026-12-30"&, text[found.start..found.end]);
    turned := try date.replace_all(a, text, "$3.$2.$1"&);
    defer a.free(turned);
    return expect_equal_strings("from 30.12.2026 on"&, turned);
};

// Columns: text on the left, numbers on the right
test_columns := proc() -> Result(Error) {
    a := std.testing.allocator;
    row := try f"{"apples"&#<10}{3.5#>8.2}".allocate(a);
    defer a.free(row);
    return expect_equal_strings("apples        3.50"&, row);
};

// Bytes from outside as text, and back
test_bytes := proc() -> Result(Error) {
    bytes: *[]u8 = [0x4E, 0x6F, 0x78]&;
    text := try (*str).parse(bytes);          // an error if it isn't UTF-8
    try expect_equal_strings("Nox"&, text);
    back: *[]u8 = text;                        // a text is its bytes
    return expect_equal(3, back.len);
};
```

## Numbers

The size of a number is part of its type, and nothing is rounded or cut off
unless you ask.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
math := std.math;

// A number out of a text
test_parse_number := proc() -> Result(Error) {
    try expect_equal(-42, try i32.parse("-42"&));
    try expect_equal(255, try u8.parse("ff"&, 16));
    try expect_equal(2500, try f64.parse("2.5e3"&));
    return expect(i32.parse("12 apples"&) == .err);     // an error, not 12
};

// A number as text: decimals, hexadecimal, binary, leading zeros
test_number_text := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := try f"{math.pi#.2} {255#x} {5#b} {7#03}".allocate(a);
    defer a.free(text);
    return expect_equal_strings("3.14 ff 101 007"&, text);
};

// Round
test_round := proc() -> Result(Error) {
    try expect(math.round(2.5) == 3.0 and math.floor(2.9) == 2.0 and math.ceil(2.1) == 3.0);
    whole := i32.from(math.round(2.7));
    return expect_equal(3, whole);
};

// The smaller, the larger, and within limits
test_limits := proc() -> Result(Error) {
    try expect(math.min(3, 7) == 3 and math.max(3, 7) == 7);
    return expect(math.clamp(120, 0, 100) == 100 and math.abs(-5) == 5);
};

// Powers and roots
test_powers := proc() -> Result(Error) {
    try expect_near(1.41421, math.sqrt(2.0), 0.00001);
    return expect_near(1.41421, math.pow(2.0, 0.5), 0.00001);
};

// Add up a list, and its average
test_sum := proc() -> Result(Error) {
    marks: [4]f64 = [12, 15.5, 9, 18];
    sum: f64 = 0;
    for m: in marks {
        sum += m;
    }
    return expect_near(13.625, sum / f64.from(marks.len), 0.0001);
};

// From one type of number to another
test_convert := proc() -> Result(Error) {
    n: i64 = 200;
    try expect_equal(200, u8.from(n));                  // stops the program if it doesn't fit
    try expect_equal(44, u8.truncate(n + 100));         // its low 8 bits
    try expect_equal(2, i32.from(2.9));                 // towards zero
    return expect(f64.from(n) / 3.0 > 66.6);
};

// A sum that may not fit
test_overflow := proc() -> Result(Error) {
    x: u8 = 250;
    try expect(u8.checked.add(x, 10) == null);
    try expect_equal(4, u8.wrapping.add(x, 10));
    return expect_equal(255, u8.saturating.add(x, 10));
};

// Numbers of any size
test_big := proc() -> Result(Error) {
    a := std.testing.allocator;
    two := try math.big.BigInt.from(a, 2);
    defer two mut&.drop(a);
    big := try two.pow(a, 100);
    defer big mut&.drop(a);
    text := try big.to_string(a, 10);
    defer a.free(text);
    return expect_equal_strings("1267650600228229401496703205376"&, text);
};

// Chance: a die, a coin, a shuffled list, one of several
test_random := proc() -> Result(Error) {
    random := std.random.os;
    die := random.range(u32, 1, 7);
    try expect(die >= 1 and die <= 6);
    _ = random.boolean();
    cards: [5]u32 = [1, 2, 3, 4, 5];
    random.shuffle(cards mut&[..]);
    card := random.pick(cards&[..])*;
    try expect(card >= 1 and card <= 5);
    // the same numbers every time, for a test or a game's world
    made := std.random.Xoshiro256.new(1234);
    again := std.random.Xoshiro256.new(1234);
    return expect_equal(made mut&.random().next(), again mut&.random().next());
};
```

## Lists and tables

`List` grows, `HashMap` finds a value by its key, `HashSet` knows what it
has seen, `SortedMap` keeps its keys in order. A plain loop does the rest:
there is no hidden work in `for`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
sort := std.sort;

Person := struct { name: *str, age: u32 };

people := [
    Person{ .name = "Ada"&, .age = 36 },
    Person{ .name = "Grace"&, .age = 85 },
    Person{ .name = "Alan"&, .age = 41 },
    Person{ .name = "Edsger"&, .age = 72 },
];

// A list that grows
test_list := proc() -> Result(Error) {
    a := std.testing.allocator;
    list: List(i32) = .{ };
    defer list mut&.drop(a);
    try list mut&.append(a, 3);
    try list mut&.extend(a, [5, 7]&);
    try list mut&.insert(a, 0, 1);
    try expect_equal_slices([1, 3, 5, 7]&, list.elems);
    try expect_equal(3, list mut&.remove(1));         // the others move up
    try expect_equal(7, list mut&.pop()?);
    return expect_equal(5, list&.last()?);
};

// Go through a list, with each item's place
test_loop := proc() -> Result(Error) {
    sum: usize = 0;
    for p: in people&, i: in 0.. {
        sum += i * p*.name.len;
    }
    return expect_equal(5 + 2 * 4 + 3 * 6, sum);
};

// The items that pass a test, and something of each
test_filter := proc() -> Result(Error) {
    a := std.testing.allocator;
    names: List(*str) = .{ };
    defer names mut&.drop(a);
    for p: in people& {
        if p*.age > 50 {
            try names mut&.append(a, p*.name);
        }
    }
    return expect(names.elems.len == 2 and names.elems.has("Grace"&));
};

// Is it in the list, and where?
test_find := proc() -> Result(Error) {
    primes: [5]u32 = [2, 3, 5, 7, 11];
    try expect(primes&.has(7) and !primes&.has(9));
    try expect_equal(3, primes&.index_of_scalar(7)?);
    // by a test of your own
    found: ?*Person = null;
    for p: in people& {
        if p*.name.starts_with("A"&) and p*.age > 40 {
            found = p;
            break;
        }
    }
    return expect_equal_strings("Alan"&, found?*.name);
};

// The smallest and the largest
test_extremes := proc() -> Result(Error) {
    oldest := people[0];
    for p: in people {
        if p.age > oldest.age {
            oldest = p;
        }
    }
    return expect_equal_strings("Grace"&, oldest.name);
};

// Sort
test_sort := proc() -> Result(Error) {
    numbers := [5, 2, 9, 1];
    sort.sort(numbers mut&);
    try expect_equal([1, 2, 5, 9], numbers);
    names := ["pear"&, "apple"&, "fig"&];
    sort.sort(names mut&);
    return expect_equal_strings("apple"&, names[0]);
};

// Sort by a field, the largest first
test_sort_by := proc() -> Result(Error) {
    sorted := people;
    sort.sort_by(sorted mut&, proc(x:, y:) -> { return x.age > y.age });
    return expect(sorted[0].age == 85 and sorted[3].age == 36);
};

// The other way around, and the last ones
test_reverse := proc() -> Result(Error) {
    items := [1, 2, 3, 4];
    items mut&.reverse();
    try expect_equal([4, 3, 2, 1], items);
    last_two := items&[items.len - 2..];
    return expect_equal_slices([2, 1]&, last_two);
};

// Two lists side by side
test_pairs := proc() -> Result(Error) {
    prices: [3]f64 = [0.5, 3, 1.25];
    amounts: [3]f64 = [4, 1, 2];
    total: f64 = 0;
    for price: in prices, amount: in amounts {
        total += price * amount;
    }
    return expect_near(7.5, total, 0.0001);
};

// Put lists together
test_concat := proc() -> Result(Error) {
    a := std.testing.allocator;
    parts: [3]*[]u8 = ["ab"&, "c"&, "de"&];
    whole := try parts&.concat(a);
    defer a.free(whole);
    return expect_equal_strings("abcde"&, whole);
};

// A table from names to values
test_map := proc() -> Result(Error) {
    a := std.testing.allocator;
    ages: HashMap(*str, u32) = .{ };
    defer ages mut&.drop(a);
    for p: in people {
        try ages mut&.put(a, p.name, p.age);
    }
    try expect_equal(41, ages&.get("Alan"&)?);
    try expect_equal(0, ages&.get("Bob"&)? orelse 0);
    try expect(ages mut&.remove("Alan"&)? == 41 and !ages&.contains("Alan"&));
    return expect_equal(3, ages.count);
};

// Count how often each word comes
test_count := proc() -> Result(Error) {
    a := std.testing.allocator;
    counts: HashMap(*str, u32) = .{ };
    defer counts mut&.drop(a);
    with it := "the cat and the dog and the bird"&.tokenize() while it mut&.next()? => word: {
        n := counts&.get(word)? orelse 0;
        try counts mut&.put(a, word, n + 1);
    }
    return expect_equal(3, counts&.get("the"&)?);
};

// A table in the order of its keys
test_sorted_keys := proc() -> Result(Error) {
    a := std.testing.allocator;
    stock: HashMap(*str, u32) = .{ };
    defer stock mut&.drop(a);
    try stock mut&.put(a, "pears"&, 4);
    try stock mut&.put(a, "apples"&, 9);
    keys: List(*str) = .{ };
    defer keys mut&.drop(a);
    with it := stock&.iterator() while it mut&.next()? => e: {
        try keys mut&.append(a, e.key*);
    }
    sort.sort(keys.elems);
    return expect_equal_strings("apples"&, keys.elems[0]*);
};

// Each item once
test_unique := proc() -> Result(Error) {
    a := std.testing.allocator;
    seen: HashSet(i32) = .{ };
    defer seen mut&.drop(a);
    once: List(i32) = .{ };
    defer once mut&.drop(a);
    for x: in [3, 1, 3, 2, 1] {
        if try seen mut&.insert(a, x) {
            try once mut&.append(a, x);
        }
    }
    return expect_equal_slices([3, 1, 2]&, once.elems);
};

// What two sets share
test_both := proc() -> Result(Error) {
    a := std.testing.allocator;
    mine: HashSet(*str) = .{ };
    defer mine mut&.drop(a);
    yours: HashSet(*str) = .{ };
    defer yours mut&.drop(a);
    for word: in ["tea"&, "bread"&, "jam"&] { _ = try mine mut&.insert(a, word) }
    for word: in ["jam"&, "milk"&, "tea"&] { _ = try yours mut&.insert(a, word) }
    mine mut&.keep_only(yours&);
    return expect(mine&.count() == 2 and mine&.contains("jam"&) and !mine&.contains("bread"&));
};

// A table in order: what comes next, and all from here to there
test_in_order := proc() -> Result(Error) {
    a := std.testing.allocator;
    trains: std.SortedMap(u32, *str) = .{ };           // by the time they leave
    defer trains mut&.drop(a);
    try trains mut&.put(a, 1815, "Lyon"&);
    try trains mut&.put(a, 905, "Lille"&);
    try trains mut&.put(a, 1130, "Nantes"&);
    try expect_equal_strings("Nantes"&, trains&.at_or_after(1000)?.value*);
    afternoon: u32 = 0;
    with it := trains&.iterator_from(1200) while it mut&.next()? => e: {
        if e.key* >= 2400 { break }
        afternoon += 1;
    }
    return expect(afternoon == 1 and trains&.first()?.key* == 905);
};

// Groups: the people of each decade
test_group := proc() -> Result(Error) {
    a := std.testing.allocator;
    groups: HashMap(u32, List(*str)) = .{ };
    defer {
        with it := groups&.iterator() while it mut&.next()? => e: {
            e.value.drop(a);
        }
        groups mut&.drop(a);
    }
    for p: in people {
        group := try groups mut&.get_or_put(a, p.age / 10 * 10);
        if !group.found_existing {
            group.value* = .{ };
        }
        try group.value.append(a, p.name);
    }
    return expect_equal(1, groups&.get_ptr(80)?*.elems.len);
};

// First in, first out
test_queue := proc() -> Result(Error) {
    a := std.testing.allocator;
    waiting: std.Queue(u32) = .{ };
    defer waiting mut&.drop(a);
    try waiting mut&.append(a, 10);
    done: u32 = 0;
    while waiting mut&.pop_first()? => n: {
        done += 1;
        if n > 7 {
            try waiting mut&.append(a, n - 1);
        }
    }
    return expect_equal(4, done);
};

// The most urgent first
test_urgent_first := proc() -> Result(Error) {
    a := std.testing.allocator;
    calls: std.PriorityQueue(u32, *str) = .{ };
    defer calls mut&.drop(a);
    try calls mut&.add(a, 30, "water the plants"&);
    try calls mut&.add(a, 1, "put out the fire"&);
    return expect_equal_strings("put out the fire"&, calls mut&.pop_first()?.item);
};
```

## Choices, missing values and errors

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// A few named choices, as text and from text
Color := union { red:, green:, blue: };

test_choices := proc() -> Result(Error) {
    color: Color = .green;
    try expect_equal_strings("green"&, color.tag_name());
    return expect(Color.from_tag_name("blue"&)? == .blue and Color.from_tag_name("pink"&) == null);
};

// A value that may be missing
port_of := proc(text: *str) -> ?u16 {
    return u16.parse(text).ok orelse return null;
};

test_missing := proc() -> Result(Error) {
    try expect_equal(80, port_of("x"&)? orelse 80);
    if port_of("8080"&)? => port: {
        try expect_equal(8080, port);
    }
    return .ok;
};

// Errors of your own, beside the library's
ConfigError := union { std: Error, no_port: };

read_port := proc(line: *str) -> Result(ConfigError, u16) {
    (name:, value:) = line.split_once("="&)? orelse return .no_port;
    if !name.eq("port"&) {
        return .no_port;
    }
    return try u16.parse(value);
};

test_errors := proc() -> Result(Error) {
    try expect(read_port("port=80"&).ok == 80);
    try expect(read_port("host=home"&).err == .no_port);
    return expect(read_port("port=many"&).err => _);
};

// Look at a value while the program runs
test_print := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := try f"{Color{ .red }} {[1, 2]} {(3, "box"&)}".allocate(a);
    defer a.free(text);
    return expect_equal_strings(`.red [1, 2] (3, "box")`&, text);
};

// Memory that all goes at once
test_arena := proc() -> Result(Error) {
    arena := std.heap.ArenaAllocator.new(std.testing.allocator);
    defer arena mut&.drop();
    a := arena mut&.allocator();
    for i: in 0..10 {
        _ = try f"text {i}".allocate(a);            // none of them freed by itself
    }
    return .ok;
};
```

## Files and folders

Whatever waits takes a `Stream`. `std.Stream.blocking()` waits for one thing
at a time, which is right for most programs.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
fs := std.fs;
path := std.path;

main := proc() -> Result(Error) {
    s := std.Stream.blocking();              // files are waited for, one after the other
    a := std.heap.allocator;

    // Make a folder, and the folders above it
    try fs.make_dirs(s, "everyday/old/notes"&);

    // Write a whole file, and read it
    try fs.write_file(s, "everyday/todo.txt"&, "buy milk\ncall Ada\n"&);
    bytes := try fs.read_file(s, a, "everyday/todo.txt"&);
    defer a.free(bytes);
    todo := try (*str).parse(bytes);         // a file holds bytes: is it text?
    print(todo);

    // Add to the end of a file
    try fs.append_file(s, "everyday/todo.txt"&, "sleep\n"&);

    // A large file line by line, without holding all of it
    file := try fs.File.open(s, "everyday/todo.txt"&);
    room: [4096]u8 = undefined;
    input := file.reader(s, room mut&);
    n := 0;
    while (try input.reader mut&.take_line())? => line: {
        n += 1;
        println(f"{n}: {line#s}");
    }
    file.close(s);

    // A large file written bit by bit
    big := try fs.File.create(s, "everyday/squares.txt"&);
    output := big.writer(s, room mut&);
    for i: in 0..1000 {
        try output.writer mut&.print(f"{i * i}\n");
    }
    try output.writer mut&.flush();
    big.close(s);

    // Is it there? How large, and a file or a folder?
    try expect(fs.exists(s, "everyday/todo.txt"&) and !fs.exists(s, "everyday/done.txt"&));
    info := try fs.stat(s, "everyday/squares.txt"&);
    println(f"{info.kind} of {info.size} bytes");

    // Copy, rename, delete
    try fs.copy_file(s, "everyday/todo.txt"&, "everyday/copy.txt"&);
    try fs.rename(s, "everyday/copy.txt"&, "everyday/old/monday.txt"&);
    try fs.delete_file(s, "everyday/squares.txt"&);

    // What a folder holds
    folder := try fs.Dir.open(s, "everyday"&);
    entries := 0;
    while (try folder mut&.next(s))? => entry: {
        entries += 1;
        try expect(entry.name.eq("old"&) == (entry.kind == .directory));
    }
    folder mut&.close(s);
    try expect_equal(2, entries);

    // Every `.txt` file under a folder
    all := try fs.walk(s, a, "everyday"&);
    defer all mut&.drop(s);
    texts := 0;
    while (try all mut&.next(s))? => entry: {
        if path.extension(entry.name).eq(".txt"&) {
            texts += 1;
        }
    }
    try expect_equal(2, texts);

    // The parts of a path, and a path from parts
    where := "photos/2026/lake.jpg"&;
    println(f"{path.basename(where)}, {path.stem(where)}, {path.extension(where)}, {path.parent(where)?}");
    joined := try path.join(a, ["photos"&, "2026"&, "sea.jpg"&]&);
    defer a.free(joined);

    // A file or a folder for a while, deleted at the end
    scratch := try fs.TempDir.create(s, a, "everyday"&);
    defer scratch mut&.drop(s, a);

    // Delete a folder and all that it holds
    try fs.delete_tree(s, a, "everyday"&);
    return .ok;
};
```

## A program and what is around it

Try it with `nox run program.nox -- a.txt b.txt --jobs 3`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// Options: a field for each, `--output FILE`, `--jobs 4` or `-j4`, `--verbose`
Options := struct {
    output: *str = "out.txt"&,
    jobs: u32 = 1,
    verbose: bool = false,
};

// What `--help` says of them, and their letters
Options.about: [.]std.cli.About = [
    .{ .option = "output"&, .letter = 'o', .text = "the file to write"& },
    .{ .option = "jobs"&, .letter = 'j', .text = "how many files at a time"& },
];

// Say what went wrong, and end with a number of your choice
main := proc(args: *[]*[]u8) -> i32 {
    p := std.cli.parse_or_exit(Options, std.heap.allocator, args[1..], "program [options] <files>"&);
    if work(p.options&, p.positional).err => problem: {
        eprintln(f"error: {problem.describe()}");
        return 1;
    }
    return 0;
};

work := proc(options: *Options, files: *[]*[]u8) -> Result(Error) {
    s := std.Stream.blocking();
    a := std.heap.allocator;
    println(f"{files.len} files into {options*.output}, {options*.jobs} at a time");

    // A variable of the environment
    home := std.os.getenv("HOME"&)? orelse "(none)"&;
    try expect(home.len > 0);

    // Read what comes in, line by line (`std.io.prompt` asks a question first)
    while (try std.io.read_line(a))? => line: {
        defer a.free(line);
        println(f"read {line#s}");
    }

    // Run another program, give it some input and take what it prints
    if (try std.process.find_program(s, a, "sort"&))? => sort: {
        defer a.free(sort);
        sorted := try std.process.run(s, a, [sort]&, .{ .stdin = "b\na\n"& });
        defer sorted mut&.drop(a);
        try expect(sorted.term == .{ .exited = 0 });
        print(f"{sorted.stdout#s}");
    }

    // A message for whoever watches, apart from the output
    if options*.verbose {
        std.log.info("done"&);
    }
    return .ok;
};
```

## Dates and time

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
time := std.time;

main := proc() -> Result(Error) {
    s := std.Stream.blocking();
    a := std.heap.allocator;

    // What time is it, here?
    now := time.nano_timestamp(s);
    here := try time.Zone.local(s, a);
    defer here mut&.drop(a);
    println(f"it is {here&.date_time(now).hour} o'clock");

    // A date and time as text, and back
    moment := try time.DateTime.parse("2026-12-30T20:15:00+01:00"&);
    println(f"{moment&.fmt()} is {moment&.unix_seconds()}");

    // The day of the week, and a week later
    day := try time.Date.parse("2026-12-30"&);
    later := time.Date.from_days(day&.days() + 7);
    println(f"{day&.weekday()}, then {later&.fmt()}");

    // The days between two dates
    summer := time.Date{ .year = 2027, .month = 6, .day = 21 };
    println(f"{summer&.days() - day&.days()} days to go");

    // Wait
    try s.sleep(5 * time.ns_per_ms);

    // How long something takes
    timer := time.Timer.start(s);
    try expect(timer&.read(s) < time.ns_per_s);
    return .ok;
};
```

## Formats

To unpack a `.zip`, `.tar` or `.tar.gz` into a folder,
`std.archive.unpack(s, a, bytes, "folder"&)` is all it takes.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Track := struct { title: *str, seconds: u32, liked: bool = false };

// JSON into your own types
test_json_read := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := `[{"title": "So What", "seconds": 545}, {"title": "Blue in Green", "seconds": 337, "liked": true}]`&;
    tracks := try std.json.parse(*[]Track, a, text);
    defer tracks mut&.drop();
    return expect(tracks.value.len == 2 and tracks.value[1]*.liked);
};

// Your own types as JSON
test_json_write := proc() -> Result(Error) {
    a := std.testing.allocator;
    out := std.io.Allocating.new(a);
    defer out mut&.drop();
    try std.json.write(out.writer mut&, Track{ .title = "Naima"&, .seconds = 261 });
    return expect_equal_strings(`{"title":"Naima","seconds":261,"liked":false}`&, out&.written());
};

// JSON whose form isn't known
test_json_tree := proc() -> Result(Error) {
    a := std.testing.allocator;
    tree := try std.json.parse_value(a, `{"user": {"name": "Ada", "age": 36}}`&);
    defer tree mut&.drop();
    user := tree.value.get("user"&)? orelse return fail();
    return expect_equal(36, user.get("age"&)?.integer);
};

// A table saved by a spreadsheet (CSV) into your own types
test_csv_read := proc() -> Result(Error) {
    a := std.testing.allocator;
    Item := struct { name: *str, price: f64, note: ?*str };
    items := try std.csv.parse(Item, a, "name,price,note\npear,0.5,\nmelon,3.25,\"ripe, sweet\"\n"&);
    defer items mut&.drop();
    total: f64 = 0;
    for item: in items.value {
        total += item*.price;
    }
    try expect_equal_strings("ripe, sweet"&, items.value[1]*.note?);
    return expect_near(3.75, total, 0.0001);
};

// A table for a spreadsheet
test_csv_write := proc() -> Result(Error) {
    a := std.testing.allocator;
    out := std.io.Allocating.new(a);
    defer out mut&.drop();
    tracks := [Track{ .title = "So What"&, .seconds = 545 }, Track{ .title = "Hello, Dolly"&, .seconds = 147 }];
    try std.csv.write(out.writer mut&, tracks&[..]);
    return expect_equal_strings("title,seconds,liked\nSo What,545,false\n\"Hello, Dolly\",147,false\n"&, out&.written());
};

// A file of settings: `name = value`, `#` before a comment
test_settings := proc() -> Result(Error) {
    a := std.testing.allocator;
    settings: HashMap(*str, *str) = .{ };
    defer settings mut&.drop(a);
    with it := "# the server\nport = 8080\nname = home\n"&.lines() while it mut&.next()? => line: {
        if line.len == 0 or line.starts_with("#"&) {
            continue;
        }
        (name:, value:) = line.split_once("="&)? orelse continue;
        try settings mut&.put(a, name.trim(), value.trim());
    }
    return expect_equal(8080, try u16.parse(settings&.get("port"&)?));
};

// Bytes as base64
test_base64 := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := try std.base64.standard.encode_alloc(a, "hello"&);
    defer a.free(text);
    try expect_equal_strings("aGVsbG8="&, text);
    back := try std.base64.standard.decode_alloc(a, text);
    defer a.free(back);
    return expect_equal_strings("hello"&, back);
};

// Bytes as hexadecimal digits
test_hex := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := try std.hex.encode_alloc(a, "Nox"&);
    defer a.free(text);
    try expect_equal_strings("4e6f78"&, text);
    back := try std.hex.decode_alloc(a, text);
    defer a.free(back);
    return expect_equal_strings("Nox"&, back);
};

// Numbers in a binary file: in which order are their bytes?
test_binary := proc() -> Result(Error) {
    bytes: [6]u8 = [0x12, 0x34, 0x78, 0x56, 0x34, 0x12];
    try expect_equal(0x1234, u16.read(bytes&[0..2], .big));
    try expect_equal(0x12345678, u32.read(bytes&[2..6], .little));
    u16.from(7).write(bytes mut&[0..2], .big);
    return expect_equal(7, bytes[1]);
};

// Unpack what gzip packed
test_gzip := proc() -> Result(Error) {
    a := std.testing.allocator;
    packed_hello: [25]u8 = [
        0x1f, 0x8b, 0x08, 0, 0, 0, 0, 0, 0, 0xff, 0xcb, 0x48, 0xcd, 0xc9, 0xc9, 0x07, 0, 0x86, 0xa6, 0x10, 0x36, 0x05, 0, 0, 0,
    ];
    text := try std.compress.gzip.decompress(a, packed_hello&);
    defer a.free(text);
    return expect_equal_strings("hello"&, text);
};

// The parts of an address on the web
test_url := proc() -> Result(Error) {
    url := try std.http.Uri.parse("https://example.com:8443/find?q=nox%20lang"&);
    try expect_equal(8443, url.port?);
    return expect_equal_strings("/find"&, url.path);
};
```

## The web

The address `127.0.0.1` is this computer, so this program talks to itself.
`std.stream.Threaded` lets things happen at the same time (more of that
below).

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
net := std.net;
http := std.http;
Stream := std.Stream;

// Answer a web request (HTTP/1.1, one request a connection)
answer := proc(s: Stream, a: Allocator, c: net.Connection) -> Result(Error) {
    defer c.close(s);
    in_room: [8192]u8 = undefined;
    out_room: [4096]u8 = undefined;
    input := c.reader(s, in_room mut&);
    output := c.writer(s, out_room mut&);
    // its first lines, as many as there are
    request: http.Request = undefined;
    while true {
        so_far := input.reader&.buffered();
        if (try http.parse_request(request mut&, so_far))? => used: {
            try input.reader mut&.discard(used);
            break;
        }
        try input.reader mut&.fill(so_far.len + 1);
    }
    name := request&.query_param("name"&)? orelse "you"&;
    text := try f"Hello {name#s}\n".allocate(a);
    defer a.free(text);
    try output.writer mut&.print(f"HTTP/1.1 200 OK\r\nContent-Length: {text.len}\r\n\r\n{text}");
    try output.writer mut&.flush();
    return .ok;
};

// Listen, and answer several at the same time
serve := proc(s: Stream, a: Allocator, server: net.Server, count: usize) -> Result(Error) {
    group := std.stream.Group{ };
    defer group mut&.wait(s);
    for _ in 0..count {
        c := try server.accept(s);
        group mut&.async(s, answer, (s, a, c));
    }
    return .ok;
};

test_web := proc() -> Result(Error) {
    a := std.testing.allocator;
    pool := std.stream.Threaded.new(a);
    defer pool mut&.drop();
    s := pool mut&.stream();
    server := try net.listen(s, net.Address.localhost(0));
    defer server.close(s);
    serving := try s.concur(serve, (s, a, server, usize.from(3)));
    base := try f"http://127.0.0.1:{server.address.port}".allocate(a);
    defer a.free(base);

    // Fetch a page (`https` too)
    client := http.Client.new(s);
    defer client mut&.drop(a);
    page := try client mut&.fetch(a, base);
    defer page mut&.drop(a);
    try expect_equal(200, page.status);
    try expect_equal_strings("Hello you\n"&, page.body);

    // Send something, with a header; values in an address are encoded
    encoded: [64]u8 = undefined;
    name := http.percent_encode(encoded mut&, "Ada & Co"&);
    url := try f"{base}/hello?name={name#s}".allocate(a);
    defer a.free(url);
    sent := try client mut&.fetch(a, url, .{
        .method = .post,
        .headers = [.{ .name = "Content-Type"&, .value = "application/json"& }]&,
        .body = `{"id": 7}`&,
    });
    defer sent mut&.drop(a);

    // Download into a file, whatever its size
    out := try std.fs.TempFile.create(s, a, "page"&);
    defer out mut&.drop(s, a);
    room: [4096]u8 = undefined;
    file := out.file.writer(s, room mut&);
    download := try client mut&.open(a, .get, base);
    defer download.close(a);
    _ = try download.response();
    _ = try download.body().stream_to(file.writer mut&);
    try file.writer mut&.flush();
    try expect_equal(10, (try std.fs.stat(s, out.path)).size);
    return serving mut&.await(s);
};

// Small messages to another program (UDP)
test_udp := proc() -> Result(Error) {
    s := Stream.blocking();
    here := try net.udp_bind(s, net.Address.localhost(0));
    defer here.close(s);
    there := try net.udp_bind(s, net.Address.localhost(0));
    defer there.close(s);
    _ = try here.send_to(s, "ping"&, there.address);
    room: [1500]u8 = undefined;
    got := try there.receive_from(s, room mut&);
    return expect_equal_strings("ping"&, room&[..got.len]);
};
```

## Several things at once

Computing wants every core (`std.jobs`), waiting wants many things under way
(`s.async`). [Chapter 16 of the book](../book/16-concurrency.md) explains
both.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
Stream := std.Stream;

// One big loop on every core
square_all := proc(start: usize, end: usize, out: *mut []u64) {
    for x: in out[start..end], i: in start.. {
        x* = u64.from(i * i);
    }
};

test_loop := proc() -> Result(Error) {
    a := std.testing.allocator;
    pool := try std.jobs.Pool.start(a);
    defer pool.stop();
    out := try a.alloc(u64, 100_000);
    defer a.free(out);
    try pool.each(out.len, 10_000, square_all, out);
    return expect_equal(90_000, out[300]*);
};

// Two things that wait, at the same time
slow_double := proc(s: Stream, n: u32) -> Result(Error, u32) {
    try s.sleep(std.time.ns_per_ms);
    return n * 2;
};

test_both := proc() -> Result(Error) {
    pool := std.stream.Threaded.new(std.testing.allocator);
    defer pool mut&.drop();
    s := pool mut&.stream();
    first := s.async(slow_double, (s, u32.from(4)));
    second := s.async(slow_double, (s, u32.from(5)));
    return expect_equal(18, try first mut&.await(s) + try second mut&.await(s));
};

// Give up after a while
test_timeout := proc() -> Result(Error) {
    pool := std.stream.Threaded.new(std.testing.allocator);
    defer pool mut&.drop();
    s := pool mut&.stream();
    task := try s.concur(Stream.sleep, (s, 10 * std.time.ns_per_s));
    try expect(task mut&.wait_for(s, std.time.ns_per_ms) == null);
    _ = task mut&.cancel(s);
    return .ok;
};

// One value changed by several threads
Total := struct { lock: std.thread.Mutex, sum: u64 };

add := proc(total: *mut Total, n: u64) {
    total*.lock mut&.lock();
    defer total*.lock mut&.unlock();
    total*.sum += n;
};

test_shared := proc() -> Result(Error) {
    a := std.testing.allocator;
    total := Total{ .lock = std.thread.Mutex.new(), .sum = 0 };
    defer total.lock mut&.drop();
    pool := try std.jobs.Pool.start(a);
    defer pool.stop();
    group := std.jobs.Group{ };
    for n: u64 in 1..101 {
        try pool.spawn(group mut&, add, (total mut&, n));
    }
    pool.wait(group mut&);
    return expect_equal(5050, total.sum);
};
```

## Keys and secrets

These use the instructions the processor has for them, and take the same
time whatever the secret is.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
crypto := std.crypto;

// The SHA-256 of some bytes, as text
test_hash := proc() -> Result(Error) {
    digits := std.hash.hex(std.hash.sha256("abc"&));
    return expect(digits&.starts_with("ba7816bf8f01cfea"&));
};

// The SHA-256 of a file of any size
test_hash_file := proc() -> Result(Error) {
    s := std.Stream.blocking();
    file := try std.fs.TempFile.create(s, std.testing.allocator, "hash"&);
    defer file mut&.drop(s, std.testing.allocator);
    try std.fs.write_file(s, file.path, "abc"&);
    input := try std.fs.File.open(s, file.path);
    defer input.close(s);
    sum: std.hash.Sha256 = .{ };
    room: [65536]u8 = undefined;
    while true {
        n := try input.read(s, room mut&);
        if n == 0 {
            break;
        }
        sum mut&.update(room&[..n]);
    }
    return expect_equal(sum mut&.final(), std.hash.sha256("abc"&));
};

// A name nobody can guess
test_token := proc() -> Result(Error) {
    a := std.testing.allocator;
    bytes: [16]u8 = undefined;
    std.random.os.bytes(bytes mut&);
    name := try std.base64.url.encode_alloc(a, bytes&);
    defer a.free(name);
    return expect(name.len >= 22);
};

// An id that nobody else has, later ones after earlier ones
test_unique_id := proc() -> Result(Error) {
    id := std.uuid.v7(std.Stream.blocking());
    text := try f"{id&.fmt()}".allocate(std.testing.allocator);
    defer std.testing.allocator.free(text);
    return expect(try std.uuid.parse(text) == id);
};

// What to keep of a user's password, and check it at the next visit
test_password := proc() -> Result(Error) {
    a := std.testing.allocator;
    kept := try crypto.password.hash(a, "correct horse"&);
    defer a.free(kept);
    try crypto.password.verify(a, kept, "correct horse"&);
    return expect(crypto.password.verify(a, kept, "battery staple"&).err == .wrong_password);
};

// Sign a message with a shared key, and check it
test_mac := proc() -> Result(Error) {
    Mac := crypto.Hmac(crypto.Sha256);
    mac := Mac.mac("a shared key"&, "pay 5 to Ada"&);
    again := Mac.mac("a shared key"&, "pay 5 to Ada"&);
    return expect(crypto.timing_safe.equal(mac&, again&));
};

// Encrypt, so that only who has the key can read or change it
test_encrypt := proc() -> Result(Error) {
    key: [32]u8 = undefined;
    std.random.os.bytes(key mut&);
    nonce: [12]u8 = undefined;                // a new one for each message
    std.random.os.bytes(nonce mut&);
    text: [6]u8 = "secret";
    tag := crypto.Aes256Gcm.encrypt(text mut&, text&, ""&, nonce, key);
    try expect(!text&.eq("secret"&));
    try crypto.Aes256Gcm.decrypt(text mut&, text&, tag, ""&, nonce, key);
    return expect(text&.eq("secret"&));
};

// Encrypt with a password: the salt and the nonce go beside what is encrypted
test_encrypt_with_password := proc() -> Result(Error) {
    salt: [16]u8 = undefined;
    std.random.os.bytes(salt mut&);
    nonce: [12]u8 = undefined;
    std.random.os.bytes(nonce mut&);
    key := try crypto.password.key(std.testing.allocator, "correct horse"&, salt);
    text: [6]u8 = "secret";
    tag := crypto.Aes256Gcm.encrypt(text mut&, text&, ""&, nonce, key);
    same := try crypto.password.key(std.testing.allocator, "correct horse"&, salt);
    try crypto.Aes256Gcm.decrypt(text mut&, text&, tag, ""&, nonce, same);
    return expect(text&.eq("secret"&));
};
```

## Tests

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// What is tested: the middle of a text, without its first and last byte.
inner := proc(bytes: *[]u8) -> ?*[]u8 {
    return bytes[1..bytes.len - 1] if bytes.len >= 2 else null;
};

// Check something: `nox test file.nox` runs every `test_...` procedure
test_inner := proc() -> Result(Error) {
    try expect_equal_strings("x"&, inner("[x]"&)?);
    return expect(inner("["&) == null);
};

// Check that memory is given back: std.testing.allocator fails the test
// that keeps some
test_memory := proc() -> Result(Error) {
    a := std.testing.allocator;
    copy := try a.dupe("text"&);
    defer a.free(copy);
    return expect_equal(4, copy.len);
};

// Try bytes nobody thought of: `nox test --fuzz=10s file.nox`
test_any_bytes := proc() -> Result(Error) {
    return std.testing.fuzz(proc(bytes: *[]u8) -> Result(Error) {
        if inner(bytes)? => part: {
            try expect(part.len == bytes.len - 2);
        }
        return .ok;
    }, .{ .seeds = ["()"&]& });
};

// Measure: `nox test --bench -O safe file.nox`
test_speed := proc() -> Result(Error) {
    return std.testing.bench(proc() -> Result(Error) {
        std.testing.keep(std.hash.sha256("the same bytes"&));
        return .ok;
    }, .{ });
};
```
