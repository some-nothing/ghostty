import json, os, re, shutil, sys, collections, fnmatch

# usage: prune.py <p_src> <p_out> <ghostty_repo> <trace.json...>
src_root, out_root, repo = sys.argv[1:4]
trace_files = sys.argv[4:]

pk = json.load(open(os.path.join(repo, "deps/packages.json")))
name_of = {k: v["name"] for k, v in pk.items()}

# Traced (actually opened) files, union over all trace runs.
traced = collections.defaultdict(set)
for tf in trace_files:
    for rel in json.load(open(tf))["files"]:
        pkg, _, sub = rel.partition("/")
        if sub:
            traced[pkg].add(sub)

LICENSE_PAT = ["LICENSE*", "LICENCE*", "COPYING*", "NOTICE*", "OFL*", "UNLICENSE*", "AUTHORS*", "PATENTS*"]
HEADER_EXT = {".h", ".hh", ".hpp", ".hxx", ".inc", ".inl", ".def", ".tcc"}
ZIG_EXT = {".zig", ".zon"}

# Packages whose sources are all Zig and are only compiled lazily by Zig.
PURE_ZIG = {"aro", "translate_c", "libxev", "z2d", "vaxis", "zigimg", "zf", "uucode", "zig_objc"}
# Listed in build.zig.zon only so generated dep files stay fetchable; never built.
NEVER_BUILT = {
    "vaxis-0.6.0-BWNV_MafDAAEzkVUvrW9NFUqnnMUoeHqrs2mecnD6D7w",
    "zigimg-0.1.0-8_eo2ri_FwBqF5UYiggLz4IGjHJO_n9-B6gT9Ayqg8G4",
    "uucode-0.2.0-ZZjBPoGFVgCiflJNFc6Io8xzC67B6PA5bUkk4LT0kCxg",
}
# Need Apple SDK frameworks, so they cannot be fully compiled on Linux.
# Keep every file their build.zig names, plus all headers.
STATIC = {
    "sentry": ("sentry", [""], [""]),
    "breakpad": ("breakpad", [""], [""]),
    "gettext": ("libintl", ["gettext-runtime/intl"], ["gettext-runtime/intl"]),
    "imgui": ("dcimgui", ["", "backends", "misc/freetype"], [""]),
    "bindings": ("dcimgui", ["", "c"], [""]),
}


def is_license(fn):
    return any(fnmatch.fnmatch(fn.upper(), p) for p in LICENSE_PAT)


def all_files(root):
    for r, ds, fs in os.walk(root):
        for f in fs:
            p = os.path.join(r, f)
            yield os.path.relpath(p, root)


def strings_in(path):
    try:
        t = open(path).read()
    except OSError:
        return set()
    return set(re.findall(r'"([^"\\]+)"', t))


report = []
shutil.rmtree(out_root, ignore_errors=True)
os.makedirs(out_root)

for h in sorted(os.listdir(src_root)):
    sp = os.path.join(src_root, h)
    if not os.path.isdir(sp):
        continue
    name = name_of.get(h, "?")
    files = sorted(all_files(sp))
    tr = traced.get(h, set())
    keep = set()

    # Always keep what Zig needs to read a package, and licenses.
    for f in files:
        base = os.path.basename(f)
        if f in ("build.zig.zon", "build.zig"):
            keep.add(f)
        if is_license(base) and f.count("/") == 0:
            keep.add(f)

    mode = "trace"
    if h in NEVER_BUILT:
        mode = "trace"
    elif name in PURE_ZIG:
        mode = "purezig"
    elif name in STATIC:
        mode = "static"
    elif not tr:
        mode = "remove"

    if mode == "remove":
        report.append((name, h, "REMOVED whole (never opened)", len(files), 0))
        continue

    keep |= tr
    if mode == "purezig":
        for f in files:
            if os.path.splitext(f)[1] in ZIG_EXT:
                keep.add(f)
        # non-zig files named by @embedFile in kept .zig files
        for f in list(keep):
            if f.endswith(".zig"):
                d = os.path.dirname(f)
                t = open(os.path.join(sp, f), errors="replace").read()
                for m in re.findall(r'@embedFile\("([^"]+)"\)', t):
                    cand = os.path.normpath(os.path.join(d, m))
                    if os.path.exists(os.path.join(sp, cand)):
                        keep.add(cand)
    elif mode == "static":
        pkgdir, bases, header_dirs = STATIC[name]
        lits = strings_in(os.path.join(repo, "pkg", pkgdir, "build.zig"))
        # also accept strings from the package's own helper files
        for extra in ("srcs.zig", "sources.zig"):
            lits |= strings_in(os.path.join(repo, "pkg", pkgdir, extra))
        fileset = set(files)
        for s in lits:
            for b in bases:
                cand = os.path.normpath(os.path.join(b, s))
                if cand in fileset:
                    keep.add(cand)
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in HEADER_EXT:
                # *.in.h and *.h.in are gnulib/autoconf templates that are
                # never #included; they only declare functions like gets()
                # and chown() for generated wrapper headers.
                base = os.path.basename(f)
                if base.endswith(".in.h") or base.endswith(".h.in"):
                    continue
                if any(hd == "" or f.startswith(hd + "/") for hd in header_dirs):
                    keep.add(f)

    # Directories that the package's own build.zig opens by name must exist
    # with their contents, e.g. libxev lists docs/ at configure time.
    bz = os.path.join(sp, "build.zig")
    if os.path.exists(bz):
        for m in re.findall(r'openDir\([^,]+,\s*"([^"]+)"', open(bz, errors="replace").read()):
            m = os.path.normpath(m)
            for f in files:
                if f == m or f.startswith(m + "/"):
                    keep.add(f)

    # Keep only what exists.
    fileset = set(files)
    keep &= fileset
    for f in sorted(keep):
        dst = os.path.join(out_root, h, f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        s = os.path.join(sp, f)
        if os.path.islink(s):
            os.symlink(os.readlink(s), dst)
        else:
            shutil.copy2(s, dst)
    report.append((name, h, mode, len(files), len(keep)))

tot_a = sum(r[3] for r in report)
tot_b = sum(r[4] for r in report)
for name, h, mode, a, b in sorted(report, key=lambda r: -r[3]):
    print(f"{name:26s} {mode:34s} {a:6d} -> {b:6d}")
print("TOTAL files", tot_a, "->", tot_b)
json.dump(report, open(out_root.rstrip("/") + ".report.json", "w"))
