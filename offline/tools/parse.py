import re, sys, os, json, collections

# usage: parse.py <p_root> <out.json> <strace files...>
root = sys.argv[1].rstrip("/") + "/"
out = sys.argv[2]
used = set()
dirs_opened = set()
pat = re.compile(r"= \d+<(" + re.escape(root) + r"[^>]*)>")
for fn in sys.argv[3:]:
    with open(fn, "rb") as f:
        for line in f:
            line = line.decode("utf-8", "replace")
            if "openat" not in line and "open(" not in line and "resumed" not in line:
                continue
            m = pat.search(line)
            if not m:
                continue
            p = m.group(1)
            used.add(p[len(root):])

# Split into files vs dirs using the real tree.
files = set()
for rel in used:
    full = root + rel
    if os.path.isfile(full) or os.path.islink(full):
        files.add(rel)
    elif os.path.isdir(full):
        dirs_opened.add(rel)

per_pkg = collections.Counter(r.split("/", 1)[0] for r in files)
json.dump({"files": sorted(files), "dirs": sorted(dirs_opened)}, open(out, "w"))
print("files used:", len(files), "packages touched:", len(per_pkg))
for k, v in sorted(per_pkg.items()):
    print(v, k)
