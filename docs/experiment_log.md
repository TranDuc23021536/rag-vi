# Nhật ký thí nghiệm

Mỗi lần chạy thí nghiệm ghi một mục: ngày, commit hash, cấu hình thay đổi, kết quả, nhận xét.
Ghi ngay sau khi chạy, đừng để đến cuối kỳ.

## Mẫu
### YYYY-MM-DD — <tên thí nghiệm>
- Commit: `<hash>`
- Cấu hình: chunk=150/30, embedding=..., method=...
- Kết quả: Recall@5=..., MRR=...
- Nhận xét / lỗi gặp / việc tiếp theo:
### 2026-11-19 — So sánh BM25, vector, hybrid (66 câu có đáp án)
- Cấu hình: 94 chunk (150 từ, overlap 30), multilingual-e5-base, top-5, 5 tài liệu
- BM25: R@1=0.727 R@3=0.909 R@5=0.985 MRR=0.832
- Vector: R@1=0.636 R@3=0.894 R@5=1.0 MRR=0.773
- Hybrid (RRF): R@1=0.727 R@3=0.985 R@5=0.985 MRR=0.851
- Kiểm định ghép đôi (MRR): hybrid hơn vector có ý nghĩa nhưng sát ngưỡng; BM25 so với vector và hybrid chưa đủ bằng chứng
- Hạn chế: 66 câu chưa độc lập hoàn toàn (nhiều câu cùng một chunk), khoảng tin cậy có thể hẹp hơn thực tế

Phân tích lỗi:
- q053: kho một chủ đề, từ khóa chung ("ngoại ngữ", "học phần") làm các chunk khó phân biệt; điểm vector gần như phẳng
- q066 (93 điểm thuộc loại 90-100): BM25 không nối số với khoảng; hybrid RRF trọng số bằng nhau xếp chunk đúng hạng 2
- q024 (dẫn chiếu Điều 37, QĐ 3079): BM25 đúng; vector xếp lệch sang chunk hồ sơ, kéo hybrid xuống hạng 3
- Hướng thử: thêm tiêu đề mục vào chunk, trọng số hybrid, reranker  

### 2026-12-13 — Sinh câu trả lời (hybrid, k=5, gemini-3.5-flash-lite, temperature 0)
- 78 câu: từ chối đúng 12/12; từ chối sai 2/66 (q053 lỗi truy xuất, q027 lỗi sinh)
- Có trích nguồn 54/64; trích đúng đoạn 54/54; khớp số liệu 37/49 (chỉ báo thô)
- Hạn chế: mẫu nhỏ, câu không có đáp án còn dễ, một mô hình một lần chạy; đang chấm tay các câu lệch

### 2026-12-13 — Chấm tay kết quả sinh (hybrid, k=5, gemini-3.5-flash-lite)
- 66 câu có đáp án: 62 Đúng, 2 Một phần (q012, q016), 2 Sai (q027, q053)
- 12 câu không có đáp án: mô hình từ chối đúng 12/12
- Chỉ báo khớp số liệu tự động bị báo sai nhiều (12/12 câu "không khớp" đều chấm tay Đúng), không dùng làm độ chính xác
- Lỗi: q027 do sinh (từ chối dù có bằng chứng), q053 do truy xuất