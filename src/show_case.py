"""Xem top chunk mà từng phương pháp truy xuất cho một câu hỏi (phục vụ phân tích lỗi).
Dùng: python src/show_case.py q053            (mặc định bm25,vector,hybrid, top 3)
      python src/show_case.py q053 bm25 5     (chỉ bm25, top 5)"""
import sys, json, re, unicodedata
from pathlib import Path
import pandas as pd, yaml
sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
from retrieve import Retriever, load_chunks

def squash(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s)).lower()).strip()

qid = sys.argv[1]
methods = sys.argv[2].split(",") if len(sys.argv) > 2 else ["bm25", "vector", "hybrid"]
k = int(sys.argv[3]) if len(sys.argv) > 3 else 3
cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
qs = pd.read_csv(cfg["questions_path"], encoding="utf-8-sig").set_index("id")
row = qs.loc[qid]
evs = [squash(e) for e in str(row["evidence"]).split("||") if e.strip()]
R = Retriever(load_chunks(cfg["chunks_path"]), cfg)
out = [f"CÂU HỎI {qid}: {row['question']}", f"ĐÁP ÁN: {row['answer']}", f"BẰNG CHỨNG: {row['evidence']}", ""]
for m in methods:
    out.append(f"--- {m} ---")
    try:
        for rank, (c, s) in enumerate(R.search(m, row["question"], k), 1):
            ok = "ĐÚNG " if any(e in squash(c["text"]) for e in evs) else "     "
            out.append(f" {rank}. {ok}[{c['id'][-22:]} tr.{c['page']}] điểm={s:.3f} | {c['text'][:150]}")
    except Exception as e:
        out.append(f" (không chạy được {m}: {e})")
text = "\n".join(out)
print(text)
Path(cfg["results_dir"]).mkdir(exist_ok=True)
open(Path(cfg["results_dir"]) / f"case_{qid}.txt", "w", encoding="utf-8").write(text)