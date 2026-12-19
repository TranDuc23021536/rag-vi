import json, csv, random, collections, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

R = Path("results"); OUT = Path("docs/figures"); OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
COL = {"bm25": "#1f77b4", "vector": "#e08a00", "hybrid": "#2a9d4b"}
NAME = {"bm25": "BM25", "vector": "Vector", "hybrid": "Hybrid (RRF)"}
res = json.load(open(R / "retrieval.json", encoding="utf-8"))
M = list(res)

def rr(r): return 1.0 / r if r else 0.0
ranks = {m: [q["rank_of_evidence"] for q in res[m]["per_question"]] for m in M}
n = len(ranks[M[0]])

fig, ax = plt.subplots(figsize=(6.4, 3.6))
w = 0.26
for i, m in enumerate(M):
    vals = [sum(1 for r in ranks[m] if r and r <= k) / n for k in (1, 3, 5)]
    xs = [j + (i - 1) * w for j in range(3)]
    b = ax.bar(xs, vals, w, label=NAME[m], color=COL[m])
    for x, v in zip(xs, vals): ax.text(x, v + 0.01, f"{v:.3f}", ha="center", fontsize=7.5)
ax.set_xticks(range(3)); ax.set_xticklabels(["Recall@1", "Recall@3", "Recall@5"])
ax.set_ylim(0.5, 1.08); ax.set_ylabel("Tỷ lệ câu hỏi"); ax.legend(frameon=False, ncol=3, loc="upper left")
fig.tight_layout(); fig.savefig(OUT / "recall.png", dpi=200); plt.close(fig)

random.seed(0)
boot = [[random.randrange(n) for _ in range(n)] for _ in range(2000)]
fig, ax = plt.subplots(figsize=(5.2, 3.3))
for i, m in enumerate(M):
    v = [rr(r) for r in ranks[m]]; mean = sum(v) / n
    s = sorted(sum(v[j] for j in b) / n for b in boot); lo, hi = s[int(0.025 * 2000)], s[int(0.975 * 2000) - 1]
    ax.bar(i, mean, 0.55, color=COL[m]); ax.errorbar(i, mean, yerr=[[mean - lo], [hi - mean]], color="black", capsize=4, lw=1.2)
    ax.text(i + 0.32, mean, f"{mean:.3f}", va="center", fontsize=8)
ax.set_xticks(range(3)); ax.set_xticklabels([NAME[m] for m in M]); ax.set_ylim(0.5, 1.0); ax.set_ylabel("MRR (KTC 95%, bootstrap)")
fig.tight_layout(); fig.savefig(OUT / "mrr.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.2, 3.4))
labels = ["Hạng 1", "Hạng 2", "Hạng 3", "Hạng 4", "Hạng 5", "Ngoài top-5"]; shades = ["#2a9d4b", "#8fd19e", "#ffd166", "#f4a261", "#e76f51", "#6d6875"]
bottom = [0] * 3
for lab, sh, key in zip(labels, shades, [1, 2, 3, 4, 5, None]):
    vals = [sum(1 for r in ranks[m] if r == key) for m in M]
    ax.barh(range(3), vals, left=bottom, color=sh, label=lab, height=0.55)
    for y, (v, b0) in enumerate(zip(vals, bottom)):
        if v >= 3: ax.text(b0 + v / 2, y, str(v), ha="center", va="center", fontsize=8)
    bottom = [b0 + v for b0, v in zip(bottom, vals)]
ax.set_yticks(range(3)); ax.set_yticklabels([NAME[m] for m in M]); ax.invert_yaxis(); ax.set_xlabel("Số câu hỏi (n = 66)")
ax.legend(frameon=False, ncol=6, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 1.18))
fig.tight_layout(); fig.savefig(OUT / "rank_dist.png", dpi=200); plt.close(fig)

def load(m, k):
    with open(R / f"gen_{m}_k{k}_cham_tay.csv", encoding="utf-8-sig") as f: return list(csv.DictReader(f))
fig, ax = plt.subplots(figsize=(5.6, 3.4))
for i, m in enumerate(M):
    for j, k in enumerate((1, 5)):
        A = [x for x in load(m, k) if x["co_dap_an"] == "1"]
        v = sum(x["tu_choi"] == "True" for x in A)
        x0 = i + (j - 0.5) * 0.36
        ax.bar(x0, v, 0.34, color=COL[m], alpha=1.0 if k == 1 else 0.45, edgecolor=COL[m])
        ax.text(x0, v + 0.3, str(v), ha="center", fontsize=8)
ax.set_xticks(range(3)); ax.set_xticklabels([NAME[m] for m in M]); ax.set_ylabel("Số câu bị từ chối sai (/66)")
ax.bar([], [], color="grey", label="k = 1"); ax.bar([], [], color="grey", alpha=0.45, label="k = 5"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(OUT / "refusal_k.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.2, 2.7)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 36)
def box(x, y, w, h, t, fc="#e8f0fb"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec="#34495e", lw=1)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.5)
def arr(x1, y1, x2, y2): ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, color="#34495e", lw=1))
box(1, 24, 15, 8, "PDF / DOCX\n(data/raw)"); box(21, 24, 15, 8, "ingest.py\nlàm sạch + chia\nchunk 150/30")
box(41, 24, 15, 8, "chunks.jsonl\n94 đoạn"); box(61, 27, 17, 7, "BM25\n(underthesea)", "#dff3e4"); box(61, 16.5, 17, 7, "Vector\n(multilingual-e5)", "#fdecc8"); box(61, 6, 17, 7, "Hybrid = RRF\n(BM25 + Vector, k=60)", "#dff3e4")
box(83, 16.5, 15, 8, "generate.py\nGemini, T=0\ntrích [n] / từ chối", "#f9dede")
arr(16, 28, 21, 28); arr(36, 28, 41, 28); arr(56, 28, 61, 30); arr(56, 26, 61, 20); arr(56, 24, 61, 9.5); arr(78, 30, 83, 22); arr(78, 20, 83, 20); arr(78, 9.5, 83, 18)
ax.text(1, 3, "Câu hỏi (questions.csv) → cả ba bộ truy xuất → top-k đoạn → prompt → câu trả lời + trích nguồn → eval_retrieval.py / eval_generation.py", fontsize=6.5, color="#34495e")
fig.savefig(OUT / "pipeline.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("OK", sorted(p.name for p in OUT.glob("*.png")))
