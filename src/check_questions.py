"""Kiểm tra bộ câu hỏi: mỗi đoạn bằng chứng (evidence) có nguyên văn trong chunk của đúng tài liệu không.
Một câu có thể có nhiều bằng chứng hợp lệ, ngăn cách bằng ||  (mỗi đoạn đều phải tìm thấy)."""
import sys, re, unicodedata, json
from pathlib import Path
import pandas as pd, yaml
sys.stdout.reconfigure(encoding="utf-8")

def squash(s):
    s = unicodedata.normalize("NFC", str(s)).lower()
    return re.sub(r"\s+", " ", s).strip()

def key(name):  # bỏ phần mở rộng, chỉ giữ chữ và số: "1.hướng-dẫn" == "1_hướng-dẫn"
    stem = Path(str(name)).stem if str(name).lower().endswith((".pdf", ".docx", ".txt", ".md")) else str(name)
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", stem).lower())

cfg = yaml.safe_load(open(sys.argv[1] if len(sys.argv) > 1 else "config.yaml", encoding="utf-8"))
chunks = [json.loads(l) for l in open(cfg["chunks_path"], encoding="utf-8")]
text = [(c["id"], key(c["doc"]), squash(c["text"])) for c in chunks]
qs = pd.read_csv(cfg["questions_path"], encoding="utf-8-sig")
bad = 0
for _, r in qs.iterrows():
    if int(r["answerable"]) != 1:
        continue
    srcs = {key(x.strip()) for x in r["source_doc"].split("||")} if isinstance(r.get("source_doc"), str) else None
    for ev_raw in str(r["evidence"]).split("||"):
        ev = squash(ev_raw)
        if not ev:
            continue
        hits = [(cid, d) for cid, d, t in text if ev in t]
        if not hits:
            bad += 1; print(f"[KHÔNG THẤY] {r['id']}: {ev_raw.strip()[:90]}")
        elif srcs and not any(d in srcs for _, d in hits):
            bad += 1; print(f"[SAI FILE] {r['id']}: thấy ở {[h[0] for h in hits[:3]]}, source_doc ghi {r['source_doc']}")
        elif len(hits) > 2:
            print(f"[LẶP {len(hits)} chunk] {r['id']}: {ev_raw.strip()[:70]}")
print(f"\nTổng {len(qs)} câu, {int((qs['answerable']==1).sum())} có đáp án, lỗi bằng chứng: {bad}")