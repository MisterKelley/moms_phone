"""Run after changing anything in content/, before pushing. Phones only download when the version goes up."""
import hashlib, json, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1] / "content"
out = root / "manifest.json"
files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
         for p in sorted(root.rglob("*")) if p.is_file() and p != out}
layout = json.loads((root / "layout.json").read_text("utf-8"))
for t in layout["tiles"]:
    for k in ("page", "icon"):
        if k in t and t[k].split("#")[0] not in files:
            sys.exit(f"layout.json: {t['label']} points at a missing file, {t[k]}")
old = json.loads(out.read_text("utf-8")) if out.exists() else {"version": 0, "files": {}}
if old["files"] == files:
    print("Nothing changed, still version", old["version"])
else:
    out.write_text(json.dumps({"version": old["version"] + 1, "files": files}, indent=1) + "\n", "utf-8", newline="\n")
    print("Now version", old["version"] + 1, "with", len(files), "files")
