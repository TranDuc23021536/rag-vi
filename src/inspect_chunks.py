"""Tóm tắt chunk theo từng tài liệu, ghi thẳng ra data/inspect.txt bằng UTF-8 (tránh lỗi dấu khi dùng > trong PowerShell)."""
import json, collections
rows = [json.loads(l) for l in open("data/chunks.jsonl", encoding="utf-8")]
by = collections.defaultdict(list)
for r in rows:
    by[r["doc"]].append(r)
with open("data/inspect.txt", "w", encoding="utf-8") as out:
    for doc, rs in by.items():
        words = [len(r["text"].split()) for r in rs]
        pages = [r["page"] for r in rs]
        out.write(f"\n=== {doc}\n chunk={len(rs)} | từ/chunk TB={sum(words)//len(words)} | trang {min(pages)}-{max(pages)}\n")
        for r in (rs[0], rs[len(rs)//2], rs[-1]):
            out.write(f" [{r['id']} tr.{r['page']}] {r['text'][:260]}\n")
print("Đã ghi data/inspect.txt")