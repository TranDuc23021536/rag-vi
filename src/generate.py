"""Sinh câu trả lời từ các đoạn truy xuất.
Prompt ép: chỉ trả lời theo tài liệu, trích nguồn dạng [số đoạn], và từ chối bằng một câu cố định khi thiếu bằng chứng.
provider: anthropic | gemini | openai_compatible (Ollama, vLLM...) | mock (chỉ để thử đường ống, KHÔNG dùng cho kết quả báo cáo)."""
import os, re, time

REFUSAL = "Tài liệu không đủ thông tin để trả lời câu hỏi này."

SYSTEM = (
    "Bạn là trợ lý hỏi đáp tài liệu tiếng Việt. Chỉ trả lời dựa trên các đoạn tài liệu được cung cấp, không dùng kiến thức bên ngoài. "
    "Trả lời ngắn gọn, chính xác; sau mỗi ý ghi nguồn dạng [số đoạn], ví dụ [2]. "
    f"Nếu các đoạn không chứa đủ thông tin để trả lời, hãy trả lời đúng một câu: \"{REFUSAL}\" và không nói gì thêm."
)

def build_prompt(question, chunks):
    ctx = "\n\n".join(f"[{i}] ({c['doc']}, tr.{c['page']})\n{c['text']}" for i, c in enumerate(chunks, 1))
    return f"Các đoạn tài liệu:\n{ctx}\n\nCâu hỏi: {question}\n\nTrả lời:"

def _anthropic(prompt, g):
    import anthropic
    client = anthropic.Anthropic()  # đọc ANTHROPIC_API_KEY từ biến môi trường
    kw = dict(model=g["model"], max_tokens=g.get("max_tokens", 500), system=SYSTEM,
              messages=[{"role": "user", "content": prompt}])
    try:
        r = client.messages.create(temperature=g.get("temperature", 0), **kw)
    except Exception as e:  # một số mô hình không nhận tham số temperature
        if "temperature" in str(e).lower():
            r = client.messages.create(**kw)
        else:
            raise
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text")

def _err_text(e):
    """Ghép nội dung phản hồi lỗi của máy chủ (nếu có) vào thông báo để thấy lý do thật."""
    msg = str(e)
    resp = getattr(e, "response", None)
    try:
        body = resp.text[:400] if resp is not None else ""
    except Exception:
        body = ""
    return f"{msg} | {body}" if body and body not in msg else msg

def _openai_compatible(prompt, g):
    from openai import OpenAI
    client = OpenAI(base_url=g.get("base_url") or None, api_key=os.environ.get("OPENAI_API_KEY", "none"))
    kw = dict(model=g["model"], max_tokens=g.get("max_tokens", 500), temperature=g.get("temperature", 0),
              messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
    for _ in range(3):  # tự bỏ/đổi tham số mà máy chủ không chấp nhận
        try:
            r = client.chat.completions.create(**kw)
            break
        except Exception as e:
            t = _err_text(e).lower()
            if "temperature" in t and "temperature" in kw:
                kw.pop("temperature"); continue
            if "max_tokens" in t and "max_tokens" in kw:
                kw["max_completion_tokens"] = kw.pop("max_tokens"); continue
            raise RuntimeError(_err_text(e))
    else:
        raise RuntimeError("Không gọi được mô hình sau khi đã bỏ tham số không hợp lệ")
    text = r.choices[0].message.content or ""
    if not text.strip():
        raise RuntimeError(f"Mô hình trả về nội dung rỗng (finish_reason={r.choices[0].finish_reason}); thử tăng max_tokens trong config.yaml")
    return text

def gemini_key():
    for n in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
        if os.environ.get(n):
            return os.environ[n]
    return ""

def _gemini(prompt, g):
    """Gọi Gemini API gốc bằng header x-goog-api-key (cách dùng được với khóa dạng AQ. của AI Studio)."""
    import requests
    key = gemini_key()
    if not key:
        raise ValueError("Chưa đặt khóa: trong PowerShell gõ  $env:GEMINI_API_KEY = \"khóa-của-bạn\"")
    base = (g.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    url = f"{base}/models/{g['model']}:generateContent"
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": g.get("temperature", 0), "maxOutputTokens": g.get("max_tokens", 1500)}}
    r = requests.post(url, headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:400]}")
    data = r.json()
    cands = data.get("candidates") or []
    parts = ((cands[0].get("content") or {}).get("parts") or []) if cands else []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if not text.strip():
        why = cands[0].get("finishReason") if cands else data.get("promptFeedback")
        raise RuntimeError(f"Mô hình trả về nội dung rỗng ({why}); thử tăng max_tokens trong config.yaml")
    return text

_STOP = set("là bao nhiêu của và các có được gì nào thì trong cho khi một những này đó với để từ theo không sinh viên bị về".split())
def _toks(s):
    return set(w for w in re.findall(r"\w+", s.lower()) if w not in _STOP and len(w) > 1)

def _mock(question, chunks):
    q = _toks(question); best = (0, None, None)
    for i, c in enumerate(chunks, 1):
        for s in re.split(r"(?<=[.;:])\s+", c["text"]):
            sc = len(q & _toks(s))
            if sc > best[0]:
                best = (sc, i, s)
    return REFUSAL if best[0] < 3 else f"{best[2].strip()} [{best[1]}]"

def generate(question, chunks, g, retries=5):
    prov = g.get("provider", "anthropic")
    if prov != "mock" and not g.get("model"):
        raise ValueError("Chưa điền generation.model trong config.yaml")
    prompt = build_prompt(question, chunks)
    last = None
    for attempt in range(retries):
        try:
            if prov == "anthropic": return _anthropic(prompt, g)
            if prov == "openai_compatible": return _openai_compatible(prompt, g)
            if prov == "gemini": return _gemini(prompt, g)
            if prov == "mock": return _mock(question, chunks)
            raise ValueError(f"provider không hợp lệ: {prov}")
        except ValueError:
            raise
        except Exception as e:
            msg = str(e)
            # lỗi khóa/tên mô hình/yêu cầu sai: thử lại cũng vô ích, báo ngay để khỏi tưởng bị treo
            if re.search(r"\b(400|401|403|404)\b", msg) or "api key" in msg.lower():
                raise RuntimeError(f"Lỗi không thể thử lại (kiểm tra khóa API, tên mô hình, base_url): {msg[:300]}")
            wait = [5, 15, 30, 60, 60][min(attempt, 4)]  # chờ lâu dần khi bị giới hạn tốc độ (429)
            print(f"  ! lần {attempt + 1}/{retries} lỗi: {msg[:160]} | thử lại sau {wait}s", flush=True)
            last = e; time.sleep(wait)
    raise RuntimeError(f"Gọi mô hình thất bại sau {retries} lần: {last}")