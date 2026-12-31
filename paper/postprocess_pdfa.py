#!/usr/bin/env python3
"""Strip link annotations + bookmarks from the pdfx-produced PDF/A-1b, so the
final PDF satisfies EDAS 'no hyperlinks / no bookmarks' while remaining PDF/A-1b.
Usage: python3 postprocess_pdfa.py greb_sustech2027.pdf"""
import sys, pikepdf
from pikepdf import Name, Array

fn = sys.argv[1] if len(sys.argv) > 1 else "greb_sustech2027.pdf"
p = pikepdf.open(fn, allow_overwriting_input=True)
root = p.Root
for k in ("/Outlines", "/OpenAction"):
    if k in root:
        del root[k]
root[Name("/PageMode")] = Name("/UseNone")
removed = 0
for pg in p.pages:
    annots = pg.get("/Annots")
    if not annots:
        continue
    keep = [a for a in annots if a.get("/Subtype") != Name("/Link")]
    removed += len(annots) - len(keep)
    if keep:
        pg["/Annots"] = p.make_indirect(Array(keep))
    elif "/Annots" in pg:
        del pg["/Annots"]
p.save(fn)
p.close()

q = pikepdf.open(fn)
m = q.open_metadata()
assert m.get("pdfaid:part") == "1" and m.get("pdfaid:conformance") == "B", "PDF/A marker lost"
assert "/OutputIntents" in q.Root, "OutputIntent lost"
assert "/Outlines" not in q.Root, "bookmarks remain"
links = sum(1 for pg in q.pages for a in (pg.get("/Annots") or [])
            if a.get("/Subtype") == Name("/Link"))
q.close()
print(f"OK: removed {removed} link annots; PDF/A-1b intact; "
      f"outlines=removed; remaining links={links}")
