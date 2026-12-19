# Module 3: Automata & Formal Languages
## Lý do lựa chọn $k=4$
- Trong ràng buộc "không quá 2 ngày làm liên tiếp", số ngày tối đa có thể làm trong cửa sổ 7 ngày là 5 ngày (ví dụ: W-WW-WW). Khi đó nếu chọn $k>=5$ thì sẽ không bao giờ vi phạm.
- Nếu chọn $k<=2$ thì sẽ khiến cho ràng buộc "không quá 2 ngày làm liên tiếp" vô dụng.

$\rightarrow$ Còn lại $k=3$ hoặc $k=4$. Thử trên 73 lịch thật của Khoa: $k=3$ loại 46/73 lịch, $k=4$ chỉ loại 3/73. $k=3$ quá khắt khe so với thực tế nên nhóm chọn $k=4$.

## Cách mã hoá lịch thành chuỗi
- Mỗi ngày một ký tự: ca bắt đầu trước 12h là M, từ 12h đến trước 18h là A, từ 18h là N, không có ca là -.
- Ngày có nhiều ca lấy ca muộn nhất (N, rồi A, rồi M), vì ca tối quyết định luật nghỉ hôm sau. Trong lịch gốc có 226/472 người-ngày gác từ 2 ca trở lên.
- Dữ liệu phủ 27 ngày (18/05–13/06) nên không cần lặp.
- Khi đưa vào ILP, M và A gộp chung vì cả 3 DFA xử lý chúng giống nhau.