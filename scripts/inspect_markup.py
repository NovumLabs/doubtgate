import json, re
d = json.load(open("data/processed/chunks.json", encoding="utf-8"))
def show(label, pat, n=4):
    hits = [(c["id"], m.group(0)) for c in d for m in [re.search(pat, c["text"])] if m]
    print("\n==", label, len(hits))
    for cid, frag in hits[:n]:
        print(" ", cid, "->", repr(frag[:120]))
show("templates", r"\{\{[^}]{0,100}\}?\}?")
show("bold", r"'''[^']{0,60}'''")
show("math tags", r"<math[^>]*>")
show("ref tags", r"<ref|</ref>")
show("html entities", r"&[a-z]+;")
show("headings", r"==+[^=]+==+")
show("file/category", r"\[\[|File:|Category:|thumb\|")
