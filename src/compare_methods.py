"""So sánh các phương pháp truy xuất từ results/retrieval.json: Recall@k, MRR kèm khoảng tin cậy bootstrap 95%,
chênh lệch ghép đôi giữa các phương pháp, và danh sách câu mà các phương pháp bất đồng."""
import json, sys, random
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
res = json.load(open("results/retrieval.json", encoding="utf-8"))
qs = pd.read_csv("data/questions.csv", encoding="utf-8-sig").set_index("id")
methods = list(res)
ids = [q["id"] for q in res[methods[0]]["per_question"]]
ranks = {m: {q["id"]: q["rank_of_evidence"] for q in res[m]["per_question"]} for m in methods}

def rr(r):  return 1.0 / r if r else 0.0
def hit(r, k): return 1.0 if (r and r <= k) else 0.0
metrics = {"Recall@1": lambda r: hit(r, 1), "Recall@3": lambda r: hit(r, 3), "Recall@5": lambda r: hit(r, 5), "MRR": rr}

random.seed(0)
B = 2000
boot = [[random.randrange(len(ids)) for _ in ids] for _ in range(B)]

def ci(vals):
    vals = sorted(vals); return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]

lines = []
lines.append(f"n = {len(ids)} câu (mỗi câu = {100/len(ids):.1f} điểm phần trăm). Khoảng tin cậy 95% bằng bootstrap {B} lần.\n")
for name, f in metrics.items():
    for m in methods:
        v = [f(ranks[m][i]) for i in ids]
        mean = sum(v) / len(v)
        lo, hi = ci([sum(v[j] for j in b) / len(b) for b in boot])
        lines.append(f"{name:9} {m:7} {mean:.3f}  [{lo:.3f}; {hi:.3f}]")
    lines.append("")
lines.append("Chênh lệch ghép đôi (MRR), bootstrap 95%:")
for a in range(len(methods)):
    for b_ in range(a + 1, len(methods)):
        ma, mb = methods[a], methods[b_]
        d = [rr(ranks[ma][i]) - rr(ranks[mb][i]) for i in ids]
        lo, hi = ci([sum(d[j] for j in b) / len(b) for b in boot])
        verdict = "có ý nghĩa" if (lo > 0 or hi < 0) else "chưa đủ bằng chứng"
        lines.append(f"  {ma} - {mb}: {sum(d)/len(d):+.3f}  [{lo:+.3f}; {hi:+.3f}]  -> {verdict}")
lines.append("\nTheo loại câu hỏi (n, Recall@1 / MRR):")
for t in sorted(set(qs.loc[ids, "qtype"])):
    sub = [i for i in ids if qs.loc[i, "qtype"] == t]
    cells = []
    for m in methods:
        r1 = sum(hit(ranks[m][i], 1) for i in sub) / len(sub)
        mr = sum(rr(ranks[m][i]) for i in sub) / len(sub)
        cells.append(f"{m} {r1:.2f}/{mr:.2f}")
    lines.append(f"  {t:24} n={len(sub):2} | " + " | ".join(cells))
lines.append("\nCác câu mà phương pháp cho thứ hạng khác nhau (rank của đoạn bằng chứng, - = ngoài top5):")
for i in ids:
    rs = [ranks[m][i] for m in methods]
    if len(set(rs)) > 1:
        show = " ".join(f"{m}={ranks[m][i] or '-'}" for m in methods)
        lines.append(f"  {i}: {show} | {qs.loc[i, 'question'][:70]}")
out = "\n".join(lines)
print(out)
open("results/compare.txt", "w", encoding="utf-8").write(out)