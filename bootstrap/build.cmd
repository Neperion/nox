@echo off
rem Builds the Nox compiler, compiler\nox.nox, into bin\nox.exe, where it
rem finds the standard library (..\lib). Needs a C compiler on the PATH
rem (gcc from MSYS2's UCRT64 or another MinGW-w64) and nothing else.
rem
rem   bootstrap\build.cmd               bin\nox.exe from whatever is there
rem   bootstrap\build.cmd --from seed   start again from the C seed
rem
rem An existing bin\nox.exe rebuilds itself from compiler\. Without one, the
rem C compiler builds bootstrap\seed\x86_64-windows.c into a first compiler,
rem and that one builds bin\nox.exe from the sources of the checkout, with
rem run-time checks (-O safe). CC names the C compiler (default: gcc, else
rem clang). From an MSYS2 shell, sh bootstrap/build.sh does the same.
if "%~1"==":part" goto compile_part
setlocal EnableDelayedExpansion
cd /d "%~dp0.."

set "from="
if "%~1"=="" goto args_done
if /i "%~1"=="--from" if /i "%~2"=="seed" if "%~3"=="" (set "from=seed" & goto args_done)
if /i "%~1"=="--from=seed" if "%~2"=="" (set "from=seed" & goto args_done)
echo build: usage: bootstrap\build.cmd [--from seed] 1>&2
exit /b 2
:args_done

if not exist bin mkdir bin

rem nox.exe's icon (bootstrap\windows\nox.rc), compiled by windres when
rem there is one; without it nox.exe keeps the default icon.
set "icon="
set "windres="
for %%w in (windres.exe llvm-windres.exe) do if not defined windres if not "%%~$PATH:w"=="" set "windres=%%~$PATH:w"
if defined windres (
    "!windres!" -I bootstrap\windows bootstrap\windows\nox.rc -O coff -o bin\nox-icon.o
    if errorlevel 1 (echo build: windres failed: nox.exe keeps the default icon 1>&2) else (set "icon=bin\nox-icon.o")
) else (
    echo build: no windres: nox.exe keeps the default icon 1>&2
)

if not defined from if exist bin\nox.exe (
    echo build: bin\nox.exe builds compiler\nox.nox 1>&2
    call :self_build bin\nox.exe
    if errorlevel 1 (echo build: bin\nox.exe failed to build the compiler 1>&2 & goto fail)
    goto done
)

set "seed=bootstrap\seed\x86_64-windows.c"
if not exist "%seed%" (echo build: no seed, %seed% is missing 1>&2 & goto fail)
set "cc=%CC%"
if not defined cc for %%c in (gcc.exe clang.exe) do if not defined cc if not "%%~$PATH:c"=="" set "cc=%%c"
if not defined cc (echo build: no C compiler found: put gcc on the PATH, or set CC 1>&2 & goto fail)

rem The C compiler's options are on the third line of the seed, with SEED
rem for the file and OUT for the executable, and how many parts the seed
rem has on the fourth. The first compiler goes in bin\, so that it finds
rem ..\lib.
set "flags="
for /f "usebackq tokens=3,*" %%a in (`findstr /b /l /c:" * Build: cc " "%seed%"`) do if not defined flags set "flags=%%b"
if not defined flags (echo build: %seed% has no Build: line 1>&2 & goto fail)
set "parts="
for /f "usebackq tokens=3" %%a in (`findstr /b /l /c:" * Parts: " "%seed%"`) do if not defined parts set "parts=%%a"
echo build: %cc% builds the C seed (x86_64-windows) 1>&2
if defined parts goto in_parts
set "flags= !flags! "
set "flags=!flags: SEED = %seed% !"
set "flags=!flags: OUT = bin\nox-stage0.exe !"
"%cc%" !flags!
if errorlevel 1 (echo build: the C compiler failed on the seed: nothing built 1>&2 & goto fail)
goto first_built

:in_parts
rem Each part by a C compiler of its own (:compile_part), all at once; each
rem writes a file when it is done, one of another name when it failed.
set "libs=!flags:* -o OUT=!"
set "options=!flags: SEED -o OUT%libs%=!"
set "objects="
del /q bin\nox-part*.o bin\nox-part*.done bin\nox-part*.failed 2>nul
for /l %%k in (1,1,%parts%) do (
    set "objects=!objects! bin\nox-part%%k.o"
    start "" /b cmd /c bootstrap\build.cmd :part %%k
)
:wait_for_parts
ping -n 2 127.0.0.1 >nul
for /l %%k in (1,1,%parts%) do if not exist bin\nox-part%%k.done goto wait_for_parts
if exist bin\nox-part*.failed (echo build: the C compiler failed on the seed: nothing built 1>&2 & goto fail)
"%cc%" !objects! -o bin\nox-stage0.exe !libs!
if errorlevel 1 (echo build: the linker failed on the seed: nothing built 1>&2 & goto fail)

:first_built
echo build: the first compiler builds compiler\nox.nox into bin\nox.exe 1>&2
call :self_build bin\nox-stage0.exe
set "failed=!errorlevel!"
del /q bin\nox-stage0.exe 2>nul
if not "!failed!"=="0" (echo build: the first compiler failed to build the compiler 1>&2 & goto fail)

:done
del /q bin\nox-icon.o bin\nox-part* 2>nul
echo build: bin\nox.exe is up to date 1>&2
exit /b 0

:fail
del /q bin\nox-icon.o bin\nox-part* 2>nul
exit /b 1

rem Part %2 of the seed, in a process of its own that has the variables of
rem the one that started it (cc, options, seed).
:compile_part
set "unit="
if "%~2"=="1" set "unit=-DNOX_UNIT_MAIN"
"%cc%" %options% -DNOX_UNITS -DNOX_PART=%~2 %unit% -c %seed% -o bin\nox-part%~2.o
if errorlevel 1 echo failed>bin\nox-part%~2.failed
echo done>bin\nox-part%~2.done
exit

rem %1 builds compiler\nox.nox into bin\nox.exe, through bin\nox.new.exe so
rem that a failed build leaves bin\nox.exe as it was. A running nox.exe (the
rem editor's nox lsp) can't be replaced, but it can be renamed; the next
rem build deletes it. The stack is the 8 MB of the programs it builds: an
rem older compiler gives the linker's own 2 MB.
:self_build
del /q bin\nox.old*.exe 2>nul
"%~1" build compiler/nox.nox !icon! -O safe --cflag -Wl,--stack,8388608 -o bin\nox.new.exe
if errorlevel 1 exit /b 1
move /y bin\nox.new.exe bin\nox.exe >nul 2>nul
if not errorlevel 1 exit /b 0
set /a n=0
:find_old
if exist bin\nox.old!n!.exe (set /a n+=1 & goto find_old)
ren bin\nox.exe nox.old!n!.exe
move /y bin\nox.new.exe bin\nox.exe >nul
exit /b !errorlevel!
