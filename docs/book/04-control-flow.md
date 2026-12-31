# 4. Control flow

Nox has `if`, `while`, `for` and `switch`, plus two statements you may
not have met: `with`, which scopes variables to one statement, and
`defer`, which schedules code for when a block ends. There is no `goto`,
no exceptions, and no hidden jumps: control goes where the code says.

## `if`

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

classify := proc(t: i32) -> *str {
    if t < 0 {
        return "freezing"&;
    } else if t < 20 {
        return "mild"&;
    } else {
        return "warm"&;
    }
};

test_if := proc() -> Result(Error) {
    try expect(classify(-3).eq("freezing"&) and classify(25).eq("warm"&));
    x := 7;
    parity := "even"& if x % 2 == 0 else "odd"&;   // the expression form
    try expect(parity.eq("odd"&));
    if x > 5 { x = 5 }                               // the short form
    try expect(x == 5);
    return .ok;
};
```

The condition must be a `bool`: `if count { }` with an integer is an
error, write `if count != 0 { }`. Braces are always required, which ends
the "which `if` does this `else` belong to" puzzle.

`a if cond else b` is the expression form, Python's order: the usual
value first. It chains: `a if c1 else b if c2 else d`. It is the only
form: `if` with blocks is a statement and never gives a value, so
`x := if c { 1 } else { 2 };` is an error that points here.

A block's last statement may skip its `;`, which is what makes the short
form `if x > 5 { x = 5 }` possible. With the `;`, the formatter writes
the block over several lines; without it, on one.

## `while`

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// Collatz: how many steps from n down to 1.
steps := proc(start: u64) -> u32 {
    n := start;
    count: u32 = 0;
    while n != 1 {
        n = n / 2 if n % 2 == 0 else 3 * n + 1;
        count += 1;
    }
    return count;
};

test_while := proc() -> Result(Error) {
    try expect(steps(1) == 0 and steps(6) == 8 and steps(27) == 111);
    return .ok;
};
```

`break` leaves the loop, `continue` goes to its next turn. `while true {
}` loops until a `break` or `return`.

## `for`

`for` walks through a sequence: a range of integers, an array, a slice.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_for := proc() -> Result(Error) {
    total := 0;
    for i: in 0..5 { total += i }            // 0, 1, 2, 3, 4
    try expect(total == 10);

    for i: in 1..=5 { total += i }           // 1 to 5 included
    try expect(total == 25);

    evens := 0;
    for i: in 0..10 by 2 { evens += 1 }     // a stride
    try expect(evens == 5);

    last: usize = 99;
    for i: in 0..4 by -1 { last = i }        // 3, 2, 1, 0: backwards
    try expect(last == 0);

    primes := [2, 3, 5, 7];
    sum := 0;
    for p: in primes { sum += p }            // the elements
    try expect(sum == 17);

    first := 0;
    for p: in primes by -1 { first = p }     // 7, 5, 3, 2: from the last one
    try expect(first == 2);

    weighted := 0;
    for p: in primes, i: in 0.. {            // in lockstep, with an index
        weighted += p * i;
    }
    try expect(weighted == 3 + 10 + 21);
    return .ok;
};
```

A range's integers are `usize` unless you give a type: `for i: u8 in
0..10`. Several sequences separated by commas advance together and stop
at the shortest, which is how you get an index: `i: in 0..` is an
endless range, so the other sequence decides when to stop.

A range in a `for` always says where it starts. Counting up, that is its
low bound, so `for i: in ..10` is an error: write `0..10`. Counting down
(`by -1`), it starts at the high bound, so `0..4 by -1` gives 3, 2, 1, 0
and `..4 by -1` is the endless one, counting down from 3 beside a sequence
that ends the loop. Slices (`x[..n]`) and switch prongs (`..0`) still
leave a bound out, because there it means "from the edge".

`by` works on everything a `for` goes over: `primes by 2` gives 2 and 5,
`primes by -2` starts at the last element and gives 7 and 3.

Iterating an array gives copies of its elements. To change them, iterate
through a pointer (`for x: in values mut&`), which gives a pointer to each
element; chapter 6 explains why.

When the items are pairs (tuples, small structs, arrays), the loop
variable can take each one apart, exactly as a destructuring declaration
(chapter 2) would: `for (n:, name:) in pairs` does `(n:, name:) = item`
on each pass. `_` skips a part, and the form goes beside other sequences
like any loop variable:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_pairs := proc() -> Result(Error) {
    scores := [("ada"&, 3), ("bo"&, 5), ("cy"&, 4)];
    best: usize = 0;
    for (_, score:) in scores, i: in 0.. {
        if score > scores[best].1 { best = i }
    }
    try expect(best == 1);                  // "bo"
    return .ok;
};
```

The parts are copies, even when the items are pointers (from a slice), so
`for (a:, b:) in values mut&` is an error: to change an item in place,
take it whole (`for p: in values mut&`) and write `p.0 = ...`.

Without its `:`, a loop variable assigns an existing variable instead of
declaring one, so it keeps its last value after the loop:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_existing := proc() -> Result(Error) {
    words := ["zero"&, "one"&, ""&, "three"&];
    i: usize = 0;
    for i in 0..words.len {
        if words[i].len == 0 { break }
    }
    try expect(i == 2);                     // where the loop stopped
    return .ok;
};
```

## Labels

A loop (or block) can carry a label, `@name`, so that `break` or
`continue` can target it from inside a nested loop:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// The first pair of items whose sum is `target`.
find_pair := proc(xs: *[]i32, target: i32) -> ?(usize, usize) {
    found: ?(usize, usize) = null;
    @search for a: in 0..xs.len {
        for b: in a + 1..xs.len {
            if xs[a]* + xs[b]* == target {
                found = (a, b);
                break @search;
            }
        }
    }
    return found;
};

test_labels := proc() -> Result(Error) {
    pair := find_pair([3, 9, 4, 7]&, 11)?;
    try expect(pair.0 == 2 and pair.1 == 3);
    try expect(find_pair([1, 2]&, 10) == null);
    return .ok;
};
```

A label can also be a string, `@@"Look for the pair"`, which reads like a
comment the compiler checks.

## `switch`

`switch` picks a branch, a *prong*, by value. Each prong lists what it
matches, then `do` and its block; `else` catches the rest.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

grade := proc(score: u8) -> char {
    switch score {
        90..=100 do { return 'A' }
        80..90 do { return 'B' }              // 80 to 89
        70..80 do { return 'C' }
        0, 1, 2 do { return '?' }             // a list of values
        else { return 'F' }
    }
};

kind := proc(c: char) -> *str {
    switch c {
        'a'..='z', 'A'..='Z' do { return "letter"& }
        '0'..='9' do { return "digit"& }
        ' ', '\t', '\n' do { return "space"& }
        else { return "other"& }
    }
};

command := proc(name: *str) -> u8 {
    switch name {                             // strings compare by contents
        "start"& do { return 1 }
        "stop"& do { return 2 }
        else { return 0 }
    }
};

test_switch := proc() -> Result(Error) {
    try expect(grade(95) == 'A' and grade(85) == 'B' and grade(1) == '?' and grade(40) == 'F');
    try expect(kind('q').eq("letter"&) and kind('7').eq("digit"&) and kind('!').eq("other"&));
    try expect(command("stop"&) == 2);
    return .ok;
};
```

Prongs don't fall through, and a `switch` must cover every possible
value: either with `else` or, for unions (chapter 7), by naming every
variant. Ranges are `a..b` (excluding `b`), `a..=b` (including it), and
open at the start: `..0` matches everything below 0.

A labeled switch can jump to another prong with `continue @label value`:
it dispatches again on the new value. It's a state machine without a
loop around it, and it compiles to a jump:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// Counts the words in a text: a two-state machine.
count_words := proc(text: *str) -> u32 {
    words: u32 = 0;
    i: usize = 0;
    State := union { space:, word:, done: };
    @scan switch (State{ .space }) {
        .space do {
            if i == text.len { continue @scan .done }
            c := text[i]*;
            i += 1;
            if c != ' ' {
                words += 1;
                continue @scan .word;
            }
            continue @scan .space;
        }
        .word do {
            if i == text.len { continue @scan .done }
            c := text[i]*;
            i += 1;
            continue @scan .space if c == ' ' else .word;
        }
        .done do { }
    }
    return words;
};

test_machine := proc() -> Result(Error) {
    try expect(count_words("  the quick  brown fox "&) == 4);
    try expect(count_words(""&) == 0);
    return .ok;
};
```

## `with`: variables for one statement

`with` declares variables that exist only for the statement it prefixes:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_with := proc() -> Result(Error) {
    total := 0;
    with i := 0 while i < 5 {
        defer i += 1;                       // runs at the end of each turn
        if i == 2 { continue }
        total += i;
    }
    try expect(total == 8);                 // 0 + 1 + 3 + 4; `i` is gone here
    with k := total * 2 {
        try expect(k == 16);
    }
    return .ok;
};
```

`with i := 0 while ...` is Nox's version of C's three-part `for`: the
counter is scoped to the loop, and the `defer` inside does the
increment even when `continue` skips the rest of the body.

## `defer`: cleanup written next to the setup

`defer statement;` runs `statement` when the enclosing block ends,
however it ends: by reaching its `}`, `return`, `break`, `continue`, or
an error passed on with `try`. Several defers run in reverse order, so
cleanup undoes setup step by step:

```nox
std := import("std.nox");
print := std.print;

step := proc(n: u32, fail: bool) -> std.Result(std.Error) {
    print(f"open {n}, ");
    defer print(f"close {n}; ");
    if fail { return .{ .os = .input_output } }
    print("work, ");
    return .ok;
};

main := proc() {
    defer print("\n");
    _ = step(1, false);
    _ = step(2, true);
};
```

```output
open 1, work, close 1; open 2, close 2; 
```

This is what replaces destructors and `finally`: the code that releases a
resource sits right next to the code that acquires it (chapter 9). A
labeled defer, `@rollback defer undo();`, can be cancelled before the
block ends with `break @rollback;`, for cleanup that only applies when
something fails.

## Exercises

1. Write `fizzbuzz(n)` printing 1 to `n`, first with `if`, then with a
   single `switch` on `i % 15` (which values of `i % 15` print "Fizz"?).
2. Rewrite `count_words` with a `for` over the text and a `bool` saying
   whether the previous character was a space. Which version do you find
   easier to extend with a third state (inside quotes)?
3. In `step`, add a second `defer` printing `"log {n}"`. In what order do
   the two run?
