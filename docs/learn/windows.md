# A Windows program, from setup to release

How to get a compiler on Windows, make a program with a window, and turn
it into an `.exe` that runs on another PC. Everything here also works from
Linux or macOS with `--target x86_64-windows` on the build commands.

## Get the compiler

Until there is a release to download, Nox is built from its repository.
That takes a C compiler, once: install [MSYS2](https://www.msys2.org/) and,
in its shell,

```sh
pacman -S git mingw-w64-ucrt-x86_64-gcc
```

Then, in a Command Prompt, with `C:\msys64\ucrt64\bin` and
`C:\msys64\usr\bin` on the `PATH`:

```sh
git clone https://github.com/Neperion/nox
cd nox
bootstrap\build.cmd
bin\nox install
```

`nox install` copies the compiler to `%LOCALAPPDATA%\Programs\Nox` and puts
it on your `PATH`. Open a new Command Prompt for it.

Nox makes and links the programs below by itself: MSYS2 isn't used again.
A program needs a C compiler only when it has C in it, which is a C
header, a `.c` file, or a library that isn't one of Windows' own. The
error then says what needs it. `NOX_LINK_REPORT=1` in the environment
prints why a build used the C compiler although one was there.

## A window

[media](https://neperion.github.io/media/) opens windows and
[ui](https://neperion.github.io/ui/) draws buttons and text in them. In a
folder of its own:

```sh
nox fetch --save ui https://github.com/Neperion/ui/archive/e215e653361ed20bfb8b3967fa5542943730fd71.tar.gz
nox fetch --save media https://github.com/Neperion/media/archive/7d3cd3eac7367cfe4ffa1e2070a82cfc88ada9f3.tar.gz
```

This writes `build.nox`. ui names a commit of media too: use the same one,
so that both talk about the same window. Then `main.nox`:

<!-- fragment -->
```nox
std := import("std.nox");
using std.prelude;
media := import("media");
ui := import("ui");

main := proc() -> Result(media.MediaError) {
    a := std.heap.allocator;
    win := try media.Window.open(.{ .title = "Hello"&, .size = [360, 160], .scaled = true });
    defer win mut&.close();
    u := ui.Ui.new(a, ui.Theme.light());
    defer u mut&.drop();
    u mut&.use_window(win mut&);
    pixels: List(u32) = .{ };
    defer pixels mut&.drop(a);
    events: [64]media.Event = undefined;
    clicks := 0;
    drawn := false;
    while true {
        got := win mut&.poll(events mut&[..]);
        for e: in got {
            if e* == .quit { return .ok }
        }
        if got.len == 0 and drawn and !u&.busy() {
            _ = std.time.sleep(std.Stream.blocking(), 8_000_000);
            continue;
        }
        drawn = true;
        size := win&.size();
        u.scale = win&.scale();
        p := u mut&;
        p.begin(size, got);
        p.panel(.{ .width = .grow, .height = .grow, .gap = 10.0 }, proc() {
            p.label(f"{clicks} clicks");
            if p.button_primary("Click") { clicks += 1 }
        });
        list := p.end();
        if pixels mut&.resize(a, usize.from(size[0]) * usize.from(size[1])) == .err { panic("out of memory") }
        ui.render(list, p*.fonts mut&, pixels.elems, size[0], size[1]);
        win mut&.present(pixels.elems, size[0], size[1]);
    }
};
```

```sh
nox run main.nox
```

For work that takes longer than a frame, such as converting a folder of
pictures, ui has an example that keeps the window answering while worker
threads do it: `examples/batch.nox`.

## The release

```sh
nox build main.nox -O safe --cflag -mwindows -o hello.exe
```

- `-O safe` is optimized and keeps the checks: a mistake stops the program
  instead of corrupting something. `-O fast` and `-O small` leave them out.
- `--cflag -mwindows` makes a program with windows of its own, so Windows
  opens no console beside it. What the program prints goes nowhere then,
  and so does the message of a panic: build without the flag to look for a
  problem. (It is spelled as MinGW's compilers have it; no C compiler is
  involved.)

## What it needs on another PC

Windows 10 or later, and the DLLs it names:

```sh
objdump -p hello.exe | findstr "DLL Name"
```

(`objdump` came with MSYS2's gcc. With Visual Studio, `dumpbin /dependents
hello.exe` shows the same.) For the program above these are all part of
Windows. `api-ms-win-crt-...` is its C runtime: there is no redistributable
to install.

A package may bring a DLL of its own, which the build puts beside the
program, whether or not this program uses it. ui can draw with the graphics
card through `wgpu_native.dll`, so that file appears next to `hello.exe`.
It isn't in the list above, because the program draws on the processor:
ship `hello.exe` alone. A program that imports `ui/ui_gpu.nox` lists it,
and needs it beside the `.exe`.

The program isn't signed, so Windows' SmartScreen may warn the first time
someone runs a copy they downloaded.
