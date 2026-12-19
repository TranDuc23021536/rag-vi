import csv, json, sys, collections
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R = Path("results")
METHODS = ("bm25", "vector", "hybrid")
KS = (1, 5)

def load(m, k):
    with open(R / f"gen_{m}_k{k}_cham_tay.csv", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

lines = []
lines.append("Bảng 1. Kết quả sinh theo cấu hình (66 câu có đáp án, 12 câu không có đáp án)")
lines.append(f"{'cấu hình':14}{'BC trong ngữ cảnh':>20}{'từ chối sai':>14}{'từ chối đúng':>14}{'trích đúng đoạn':>18}")
for m in METHODS:
    for k in KS:
        rows = load(m, k)
        A = [x for x in rows if x["co_dap_an"] == "1"]
        U = [x for x in rows if x["co_dap_an"] == "0"]
        ans = [x for x in A if x["tu_choi"] == "False"]
        cited = [x for x in ans if int(x["so_trich_nguon"]) > 0]
        lines.append(f"{m + ' k=' + str(k):14}"
                     f"{sum(x['bang_chung_co_trong_ngu_canh'] == 'True' for x in A):>17}/66"
                     f"{sum(x['tu_choi'] == 'True' for x in A):>11}/66"
                     f"{sum(x['tu_choi'] == 'True' for x in U):>11}/12"
                     f"{sum(x['trich_dung_doan'] == 'True' for x in cited):>14}/{len(cited)}")

lines.append("")
lines.append("Bảng 2. Từ chối sai theo loại câu hỏi (số câu từ chối sai / số câu của loại)")
types = sorted({x["loai"] for x in load("hybrid", 5) if x["co_dap_an"] == "1"})
lines.append(f"{'loại':24}" + "".join(f"{m + ' k=' + str(k):>13}" for m in METHODS for k in KS))
for t in types:
    cells = []
    for m in METHODS:
        for k in KS:
            A = [x for x in load(m, k) if x["co_dap_an"] == "1" and x["loai"] == t]
            cells.append(f"{sum(x['tu_choi'] == 'True' for x in A)}/{len(A)}")
    lines.append(f"{t:24}" + "".join(f"{c:>13}" for c in cells))

lines.append("")
lines.append("Bảng 3. Phân tách lỗi theo việc bằng chứng có nằm trong ngữ cảnh hay không")
lines.append(f"{'cấu hình':14}{'có BC':>8}{'có BC & từ chối':>18}{'không BC':>10}{'không BC & từ chối':>22}{'không BC & vẫn trả lời':>26}")
for m in METHODS:
    for k in KS:
        A = [x for x in load(m, k) if x["co_dap_an"] == "1"]
        hit = [x for x in A if x["bang_chung_co_trong_ngu_canh"] == "True"]
        miss = [x for x in A if x["bang_chung_co_trong_ngu_canh"] != "True"]
        lines.append(f"{m + ' k=' + str(k):14}{len(hit):>8}{sum(x['tu_choi'] == 'True' for x in hit):>18}"
                     f"{len(miss):>10}{sum(x['tu_choi'] == 'True' for x in miss):>22}"
                     f"{sum(x['tu_choi'] != 'True' for x in miss):>26}")

res = json.load(open(R / "retrieval.json", encoding="utf-8"))
lines.append("")
lines.append("Bảng 4. Phân bố hạng của đoạn bằng chứng (số câu; - = ngoài top-5)")
for m in res:
    c = collections.Counter(q["rank_of_evidence"] for q in res[m]["per_question"])
    lines.append(f"{m:8}" + "  ".join(f"hạng {r}: {c.get(r, 0)}" for r in (1, 2, 3, 4, 5)) + f"  -: {c.get(None, 0)}")

out = "\n".join(lines)
print(out)
(R / "summary_generation.txt").write_text(out, encoding="utf-8")