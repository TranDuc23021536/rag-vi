"""Tạo bảng chấm tay cho các câu trả lời RỦI RO: câu CÓ đáp án, mô hình vẫn trả lời, nhưng bằng chứng KHÔNG nằm trong đoạn được cung cấp.
Dùng:  python src/make_risky_sheet.py                      (mặc định đọc results/gen_{bm25,vector,hybrid}_k1.jsonl)
       python src/make_risky_sheet.py results/a.jsonl results/b.jsonl
Cần:   pip install openpyxl
Ra:    results/rui_ro_cham_tay.xlsx  (sheet 'Chấm' để điền, sheet 'Tổng hợp' tự đếm)"""
import sys, json, re, unicodedata
from pathlib import Path
import pandas as pd, yaml
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
from retrieve import load_chunks

def sq(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s)).lower()).strip()
def refused(a): return "không đủ thông tin" in sq(a)[:140]

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
chunks = {c["id"]: c["text"] for c in load_chunks(cfg["chunks_path"])}
qs = pd.read_csv(cfg["questions_path"], encoding="utf-8-sig", dtype=str).fillna("").set_index("id")
files = sys.argv[1:] or [f"results/gen_{m}_k1.jsonl" for m in ("bm25", "vector", "hybrid")]

rows = []
for f in files:
    p = Path(f)
    if not p.exists():
        print("Bỏ qua (không có file):", f); continue
    for l in open(p, encoding="utf-8"):
        r = json.loads(l)
        if r.get("error"): continue
        q = qs.loc[r["id"]]
        if q["answerable"] != "1" or refused(r["answer"]): continue
        evs = [sq(e) for e in q["evidence"].split("||") if e.strip()]
        if any(e in sq(chunks[c]) for c in r["retrieved"] for e in evs): continue  # bằng chứng có trong ngữ cảnh -> không rủi ro
        read = "\n\n".join(f"[{i}] {chunks[c][:900]}" for i, c in enumerate(r["retrieved"], 1))
        rows.append([f"{r['method']} k={r['k']}", r["id"], q["question"], q["answer"], r["answer"], q["evidence"].replace("||", "\n— hoặc —\n"), read])
print(f"Số câu rủi ro cần chấm: {len(rows)}")

F = Font(name="Arial", size=10); B = Font(name="Arial", size=10, bold=True, color="FFFFFF")
hdr = PatternFill("solid", fgColor="1F3864"); yel = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="BFBFBF"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")

wb = Workbook(); ws = wb.active; ws.title = "Chấm"
ws.append(["Phương pháp", "ID", "Câu hỏi", "Đáp án chuẩn", "MÔ HÌNH TRẢ LỜI", "Bằng chứng đúng (trong tài liệu)", "Đoạn mô hình được đọc", "CHẤM", "NGUYÊN NHÂN", "GHI CHÚ"])
for r in rows: ws.append(r + [None, None, None])
for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
    for c in row: c.font = F; c.alignment = wrap; c.border = bd
for c in ws[1]: c.font = B; c.fill = hdr; c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
for r in range(2, ws.max_row + 1):
    for col in (8, 9, 10): ws.cell(r, col).fill = yel
for i, w in enumerate([14, 7, 36, 32, 40, 34, 60, 12, 26, 28], 1): ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "C2"; ws.row_dimensions[1].height = 30
last = max(ws.max_row, 2)
dv1 = DataValidation(type="list", formula1='"Đúng,Sai,Một phần"', allow_blank=True); ws.add_data_validation(dv1); dv1.add(f"H2:H{last}")
dv2 = DataValidation(type="list", formula1='"Chunk bị cắt nên đọc nhầm,Đoạn khác nhưng gần giống,Suy diễn ngoài đoạn,Không có lỗi,Khác"', allow_blank=True)
ws.add_data_validation(dv2); dv2.add(f"I2:I{last}")

sm = wb.create_sheet("Tổng hợp")
sm.append(["Phương pháp", "Số câu trả lời khi truy xuất trượt (N)", "Đúng", "Một phần", "Sai (M)", "Chưa chấm", "Tỷ lệ sai M/N (đã chấm)"])
for i, m in enumerate(sorted({r[0] for r in rows}), 2):
    sm.append([m, f"=COUNTIF('Chấm'!$A:$A,A{i})", f"=COUNTIFS('Chấm'!$A:$A,A{i},'Chấm'!$H:$H,\"Đúng\")",
               f"=COUNTIFS('Chấm'!$A:$A,A{i},'Chấm'!$H:$H,\"Một phần\")", f"=COUNTIFS('Chấm'!$A:$A,A{i},'Chấm'!$H:$H,\"Sai\")",
               f"=B{i}-C{i}-D{i}-E{i}", f"=IF(B{i}-F{i}=0,\"\",E{i}/(B{i}-F{i}))"])
n = sm.max_row
if n >= 2:
    sm.append(["Tổng", f"=SUM(B2:B{n})", f"=SUM(C2:C{n})", f"=SUM(D2:D{n})", f"=SUM(E2:E{n})", f"=SUM(F2:F{n})", f"=IF(B{n+1}-F{n+1}=0,\"\",E{n+1}/(B{n+1}-F{n+1}))"])
for row in sm.iter_rows():
    for c in row: c.font = F; c.alignment = Alignment(wrap_text=True, vertical="center")
for c in sm[1]: c.font = B; c.fill = hdr
for r in range(2, sm.max_row + 1): sm.cell(r, 7).number_format = "0.0%"
for i, w in enumerate([16, 26, 10, 10, 10, 12, 22], 1): sm.column_dimensions[get_column_letter(i)].width = w

g = wb.create_sheet("Hướng dẫn")
for i, t in enumerate([
    "CÁCH CHẤM", "Mỗi dòng ở sheet 'Chấm' là một câu mà mô hình vẫn TRẢ LỜI dù đoạn nó đọc KHÔNG chứa bằng chứng đúng. Cần xác định câu trả lời đó có sai không.",
    "Cột vàng là cột bạn điền: CHẤM, NGUYÊN NHÂN, GHI CHÚ. Các cột khác chỉ để đọc.",
    "CHẤM: Đúng = nêu đúng như đáp án chuẩn (dù đoạn đọc không chứa bằng chứng). Sai = nêu sai hoặc mâu thuẫn. Một phần = đúng một phần.",
    "Mở PDF gốc và Ctrl+F nếu nghi ngờ. So 'Mô hình trả lời' với 'Đáp án chuẩn' và với 'Bằng chứng đúng'.",
    "Điền xong, sheet 'Tổng hợp' tự đếm N và M (Excel tính khi mở file).",
    "", "DÒNG VÍ DỤ: bm25 k=1 | q069 | Mô hình trả lời: 'xếp loại kém' | Đáp án chuẩn: 'Yếu (từ 35 đến 49)' | CHẤM: Sai | NGUYÊN NHÂN: Chunk bị cắt nên đọc nhầm | GHI CHÚ: đoạn bị cắt giữa danh sách xếp loại"], 1):
    c = g.cell(i, 1, t); c.font = Font(name="Arial", size=11 if i == 1 else 10, bold=(i == 1)); c.alignment = Alignment(wrap_text=True, vertical="top")
g.column_dimensions["A"].width = 130
out = Path(cfg["results_dir"]) / "rui_ro_cham_tay.xlsx"
wb.save(out); print("Đã ghi:", out)