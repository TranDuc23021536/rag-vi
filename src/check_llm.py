"""Kiểm tra kết nối LLM và tìm tên mô hình dùng được.  Chạy: python src/check_llm.py
Không in khóa API. Hỗ trợ provider: gemini, openai_compatible."""
import os, sys, yaml
sys.path.insert(0, os.path.dirname(__file__))
sys.stdout.reconfigure(encoding="utf-8")
g = yaml.safe_load(open("config.yaml", encoding="utf-8"))["generation"]
prov = g["provider"]
cands = [g.get("model", "")] + ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.8-flash"]
if prov == "gemini":
    import requests
    from generate import _gemini, gemini_key
    key = gemini_key()
    print("khóa đã đặt:", "có (bắt đầu bằng %s, dài %d ký tự)" % (key[:3], len(key)) if key else "KHÔNG")
    base = (g.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    try:
        r = requests.get(f"{base}/models", headers={"x-goog-api-key": key}, timeout=60)
        if r.status_code == 200:
            names = sorted(m["name"].replace("models/", "") for m in r.json().get("models", []))
            print("Khóa hợp lệ. Mô hình 'flash':", ", ".join(n for n in names if "flash" in n)[:600])
        else:
            print(f"Liệt kê mô hình lỗi HTTP {r.status_code}: {r.text[:300]}")
    except Exception as e:
        print("Lỗi mạng:", e)
    call = lambda m: _gemini("Trả lời đúng một từ: xin chào", {**g, "model": m, "max_tokens": 300})
elif prov == "openai_compatible":
    from openai import OpenAI
    c = OpenAI(base_url=g.get("base_url") or None, api_key=os.environ.get("OPENAI_API_KEY", "none"))
    call = lambda m: c.chat.completions.create(model=m, messages=[{"role": "user", "content": "Trả lời đúng một từ: xin chào"}], max_tokens=300).choices[0].message.content
else:
    sys.exit("provider hiện tại không cần kiểm tra bằng script này.")
seen = set()
for m in cands:
    if not m or m in seen: continue
    seen.add(m)
    try:
        print(f"[DÙNG ĐƯỢC] {m}: {str(call(m)).strip()[:60]}"); print(f"-> Điền model: {m} vào config.yaml"); break
    except Exception as e:
        print(f"[LỖI] {m}: {str(e)[:220]}")