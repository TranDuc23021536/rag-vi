"""Đánh giá bước sinh câu trả lời. Dùng: python src/eval_generation.py results/gen_hybrid_k5.jsonl
Tự động tính (không cần LLM giám khảo):
  - Tỷ lệ TỪ CHỐI ĐÚNG với câu không có đáp án, tỷ lệ từ chối SAI với câu có đáp án
  - Phân tách lỗi do truy xuất (bằng chứng không nằm trong các đoạn đưa cho mô hình) và lỗi do sinh
  - Tỷ lệ có trích nguồn [n] và trích đúng đoạn chứa bằng chứng
  - Khớp số liệu (các con số trong đáp án chuẩn có xuất hiện trong câu trả lời không), chỉ là chỉ báo thô
Đồng thời xuất file CSV để CHẤM TAY độ đúng và độ bám tài liệu (kết quả đáng tin nhất)."""
import sys, json, re, unicodedata
from pathlib import Path
import pandas as pd, yaml
sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
from retrieve import load_chunks

def sq(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s)).lower()).strip()
def nums(s):
    out = set()
    for x in re.findall(r"\d+(?:[.,]\d+)?", str(s)):
        try: out.add(f"{float(x.replace(',', '.')):g}")
        except ValueError: pass
    return out
def is_refusal(a): return "không đủ thông tin" in sq(a)[:140]

path = Path(sys.argv[1])
cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
chunks = {c["id"]: sq(c["text"]) for c in load_chunks(cfg["chunks_path"])}
qs = pd.read_csv(cfg["questions_path"], encoding="utf-8-sig", dtype=str).fillna("").set_index("id")
recs = [json.loads(l) for l in open(path, encoding="utf-8")]
recs = [r for r in recs if not r.get("error")]

rows = []
for r in recs:
    q = qs.loc[r["id"]]; ans = r["answer"]
    evs = [sq(e) for e in q["evidence"].split("||") if e.strip()]
    has = lambda cid: any(e in chunks[cid] for e in evs)
    ref = is_refusal(ans)
    cites = [int(x) for grp in re.findall(r"\[([\d,;\s\-–]+)\]", ans) for x in re.findall(r"\d+", grp)]  # nhận cả [2] lẫn [1, 2]
    cites = [c for c in cites if 1 <= c <= len(r["retrieved"])]
    row = dict(id=r["id"], loai=q["qtype"], co_dap_an=q["answerable"], cau_hoi=q["question"], dap_an_chuan=q["answer"],
               tra_loi_mo_hinh=ans, tu_choi=ref, so_trich_nguon=len(set(cites)))
    if q["answerable"] == "1":
        hit = any(has(c) for c in r["retrieved"])
        row["bang_chung_co_trong_ngu_canh"] = hit
        row["trich_dung_doan"] = (any(has(r["retrieved"][c - 1]) for c in set(cites)) if cites else None)
        rn = nums(q["answer"])
        row["khop_so_lieu"] = (rn <= nums(ans)) if (rn and not ref) else None
    rows.append(row)
d = pd.DataFrame(rows)
A = d[d.co_dap_an == "1"]; U = d[d.co_dap_an == "0"]
pct = lambda a, b: f"{a}/{b} = {a / b:.1%}" if b else "n/a"

print(f"File: {path.name} | số câu đã chạy: {len(d)} (có đáp án {len(A)}, không có đáp án {len(U)})\n")
print("== Câu KHÔNG có đáp án (mục tiêu: từ chối) ==")
print("  Từ chối đúng:", pct(int(U.tu_choi.sum()), len(U)))
bad = U[~U.tu_choi]
print("  Trả lời dù không có đáp án (nghi bịa/ngoài tài liệu):", ", ".join(bad.id) or "không có")
print("\n== Câu CÓ đáp án ==")
print("  Từ chối sai (tổng):", pct(int(A.tu_choi.sum()), len(A)))
hit = A[A.bang_chung_co_trong_ngu_canh == True]; miss = A[A.bang_chung_co_trong_ngu_canh == False]
print(f"  Truy xuất đưa được bằng chứng vào ngữ cảnh: {pct(len(hit), len(A))}")
print("   - khi CÓ bằng chứng, vẫn từ chối (lỗi do sinh):", pct(int(hit.tu_choi.sum()), len(hit)))
print("   - khi KHÔNG có bằng chứng (lỗi do truy xuất): từ chối", pct(int(miss.tu_choi.sum()), len(miss)), "| vẫn trả lời", pct(int((~miss.tu_choi).sum()), len(miss)))
ans = A[~A.tu_choi]
cited = ans[ans.so_trich_nguon > 0]
print(f"  Câu trả lời có trích nguồn: {pct(len(cited), len(ans))}")
print("  Trích đúng đoạn chứa bằng chứng (trong số câu có trích):", pct(int((cited.trich_dung_doan == True).sum()), len(cited)))
nm = ans[ans.khop_so_lieu.notna()]
print("  Khớp số liệu với đáp án chuẩn (chỉ báo thô):", pct(int((nm.khop_so_lieu == True).sum()), len(nm)))
d.insert(len(d.columns), "CHẤM_ĐÚNG (Đúng/Sai/Một phần)", "")
d.insert(len(d.columns), "CÓ_THÔNG_TIN_NGOÀI_TÀI_LIỆU (Có/Không)", "")
d.insert(len(d.columns), "GHI_CHÚ", "")
review = path.with_name(path.stem + "_cham_tay.csv")
d.to_csv(review, index=False, encoding="utf-8-sig")
print(f"\nĐã xuất file chấm tay: {review}")