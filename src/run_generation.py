"""Chạy bước sinh câu trả lời cho toàn bộ câu hỏi (kể cả câu không có đáp án).
Ví dụ: python src/run_generation.py --method hybrid --k 5
       python src/run_generation.py --method hybrid --limit 3        (chạy thử 3 câu)
Kết quả ghi dần vào results/gen_<method>_k<k>.jsonl; chạy lại sẽ bỏ qua các câu đã xong."""
import sys, json, argparse, time
from pathlib import Path
import pandas as pd, yaml
sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
from retrieve import Retriever, load_chunks
from generate import generate

ap = argparse.ArgumentParser()
ap.add_argument("--method", default="hybrid", choices=["bm25", "vector", "hybrid"])
ap.add_argument("--k", type=int, default=5)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--ids", default="", help="danh sách id cách nhau bằng dấu phẩy")
ap.add_argument("--out", default="")
ap.add_argument("--sleep", type=float, default=0, help="nghỉ giữa các lần gọi (giây), dùng khi bị giới hạn số yêu cầu mỗi phút")
args = ap.parse_args()

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
g = cfg["generation"]
if g.get("provider") != "mock" and not g.get("model"):
    sys.exit("Chưa điền generation.model trong config.yaml (xem hướng dẫn).")
import os
prov = g.get("provider")
if prov == "gemini":
    if not any(os.environ.get(n) for n in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY")):
        sys.exit('Chưa đặt khóa. Trong PowerShell: $env:GEMINI_API_KEY = "khóa-của-bạn" rồi chạy lại.')
elif prov == "openai_compatible":
    url = (g.get("base_url") or "").lower()
    if not os.environ.get("OPENAI_API_KEY") and "localhost" not in url and "127.0.0.1" not in url:
        sys.exit("Chưa đặt biến OPENAI_API_KEY trong cửa sổ PowerShell này.")
    if "googleapis" in url:
        print("LƯU Ý: với Gemini nên đặt provider: gemini (khóa dạng AQ. không chạy qua đường tương thích OpenAI).")
out = Path(args.out or f"{cfg['results_dir']}/gen_{args.method}_k{args.k}.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
done = set()
if out.exists():
    for l in open(out, encoding="utf-8"):
        r = json.loads(l)
        if not r.get("error"):
            done.add(r["id"])
qs = pd.read_csv(cfg["questions_path"], encoding="utf-8-sig", dtype=str).fillna("")
if args.ids:
    qs = qs[qs.id.isin(args.ids.split(","))]
todo = [r for _, r in qs.iterrows() if r["id"] not in done]
if args.limit:
    todo = todo[:args.limit]
R = Retriever(load_chunks(cfg["chunks_path"]), cfg)
print(f"Chạy {len(todo)} câu | phương pháp={args.method} k={args.k} | mô hình={g.get('model') or g.get('provider')}")
with open(out, "a", encoding="utf-8") as f:
    for i, r in enumerate(todo, 1):
        chunks = [c for c, _ in R.search(args.method, r["question"], args.k)]
        try:
            ans, err = generate(r["question"], chunks, g), ""
        except Exception as e:
            ans, err = "", str(e)[:300]
        rec = {"id": r["id"], "question": r["question"], "method": args.method, "k": args.k,
               "model": g.get("model", g.get("provider")), "retrieved": [c["id"] for c in chunks],
               "answer": ans, "error": err}
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
        print(f"[{i}/{len(todo)}] {r['id']} {'LỖI: ' + err if err else ans[:70].replace(chr(10), ' ')}")
        if args.sleep and i < len(todo): time.sleep(args.sleep)
print("Xong ->", out)