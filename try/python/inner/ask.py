# What a `python` says of itself, for `start` (host.nox): its version, its
# library, its folders, itself, then where it looks for modules.
import os, sys, sysconfig
get = sysconfig.get_config_var
major, minor = sys.version_info[:2]
threads = "t" if get("Py_GIL_DISABLED") else ""
if os.name == "nt":
    folders = [sys.base_exec_prefix, os.path.dirname(getattr(sys, "_base_executable", "") or sys.executable)]
    names = [f"python{major}{minor}{threads}.dll"]
else:
    folders = [get("LIBDIR"), get("PYTHONFRAMEWORKPREFIX"), os.path.join(sys.base_prefix, "lib"), get("LIBPL")]
    names = [get("INSTSONAME"), get("LDLIBRARY")]
    names += [f"libpython{major}.{minor}{threads}{end}" for end in (".so.1.0", ".so", ".dylib")]
names = [n for n in names if n and not n.endswith(".a")]
files = [os.path.join(f, n) for f in folders if f for n in names]
library = next((f for f in files if os.path.exists(f)), names[0])
said = [str(major * 100 + minor), library, sys.base_prefix, sys.base_exec_prefix, sys.prefix, sys.exec_prefix, sys.executable]
sys.stdout.buffer.write("\0".join(said + sys.path + [""]).encode("utf-8", "surrogateescape"))
