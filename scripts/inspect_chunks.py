import json, collections
d = json.load(open("data/processed/chunks.json", encoding="utf-8"))
print(len(d), "chunks")
print(len({c["id"] for c in d}), "unique ids")
for k, v in sorted(collections.Counter(c["source_file"] for c in d).items()):
    print(" ", k, v)
print(sum("'''" in c["text"] for c in d), "chunks with wiki bold markup")
print(sum("{{" in c["text"] for c in d), "chunks with template markup")
print(sum("[[" in c["text"] for c in d), "chunks with link markup")
lens = [len(c["text"]) for c in d]
print("chunk length min/max:", min(lens), max(lens))
