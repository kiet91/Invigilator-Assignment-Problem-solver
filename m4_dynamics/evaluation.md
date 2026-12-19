# Module 4: Đánh giá mối quan hệ giữa hành vi dài hạn và công bằng

Dữ liệu: `simulation.json` và `trajectory.json` (44 tuần, 73 giám thị, k = 0.5). Các chỉ số lấy trung bình 20 tuần cuối (tuần 25–44), khi hệ đã ổn định.

Các chỉ số ở mục 1, 2, 4 được tính bằng `python m4_dynamics/fairness_eval.py` (kết quả trong `fairness.json` và `fairness_over_time.png`); γ̂ và m̂ ở mục 3 lấy từ output của `run_m4` (`gamma_hat`, `m_hat`).

## 1. Mệt mỏi trung bình hội tụ về sát điểm cân bằng (hình trái)
- F trung bình 20 tuần cuối là 4.76, so với F* = 4.64 tính bằng lý thuyết (lệch 2.5%).
- Khoảng chênh lệch nhỏ này là hoàn toàn hợp lý: công thức $F^*$ giả định có thể chia ca liên tục, trong khi mô hình thực tế giải bằng ILP bắt buộc số ca phải là số nguyên và giá trị mệt mỏi bị kẹp không âm ($F \ge 0$). 
- Trong 20 tuần cuối, mức mệt mỏi trung bình đạt $F = 4.76$, rất gần với giá trị lý thuyết $F^* = 4.64$ (độ lệch chỉ khoảng $2.5\%$).
 

## 2. Độ chênh lệch mệt mỏi bị chặn và không tích tụ (hình giữa)
- Độ lệch chuẩn của F giữ quanh 1.42 từ tuần 12 đến tuần 44; chênh lớn nhất giữa hai người khoảng 6.6; hệ số Gini 0.115.
- Về lý thuyết, mô hình liên tục dự đoán mọi giám thị sẽ hội tụ về cùng một điểm $F^*$, nhưng thực tế không về $0$ vì tổng $339$ suất chia cho $73$ người là $4.64$ ca/người, nên luôn có người $4$ ca, có người $5$ ca, cộng thêm lịch bận cá nhân. Và quan trọng là độ chênh lệch này bị chặn và không to ra theo thời gian, chứng minh tính ổn định thực tế của hệ thống.

- Độ chênh không tăng theo thời gian: đây là biểu hiện thực tế của tính ổn định.
Từ tuần 12 đến tuần 44, độ phân tán mệt mỏi giữ ổn định: độ lệch chuẩn xoay quanh mức $1.42$, khoảng chênh lớn nhất ($\max - \min$) giữa hai giám thị khoảng $6.6$, và hệ số Gini duy trì ở mức thấp ($0.115$).

## 3. Cơ chế phản hồi mệt mỏi tắt độ chênh nhanh
- Trị riêng theo hướng độ chênh là: $a − b\hat{\gamma} = 0.8 − 0.184 = 0.616$, vì giá trị này nằm trong khoảng $(0, 1)$ nên độ chênh mệt mỏi giảm một nửa sau khoảng $1.4$ tuần và hội tụ đơn điệu (không bị dao động qua lại).
- Kiểm chứng thực nghiệm: Đo trực tiếp từ quỹ đạo mô phỏng cho kết quả $\hat{m} = 0.263$, tốc độ hội tụ thực tế thậm chí còn nhanh hơn dự đoán lý thuyết.
- Ổn định chỉ mất khi $b\gamma > 1 + a = 1.8$, tức là khi trọng số phạt khiến ILP phản ứng quá gắt với mức mệt mỏi hiện tại.

## 4. Công bằng mệt mỏi không đồng nghĩa với công bằng khối lượng công việc (hình phải)
- Tỷ lệ chênh lệch số ca cộng dồn $(\max - \min)/\text{trung bình}$ bị chững lại ở mức $0.23$ suốt từ tuần 10 đến tuần 44, chứ không tiến về $0$.
- Nguyên nhân nằm ở cơ chế hồi phục: mô hình hiện tại tính điểm hồi phục dựa trên số ngày nghỉ. Thống kê cho thấy hệ số tương quan giữa tổng số ca và số ngày nghỉ của từng giám thị lên tới $+0.78$. Tức tạo ra một kẽ hở là những người bị xếp dồn nhiều ca vào ít ngày có nhiều ngày nghỉ hơn, từ đó điểm mệt mỏi giảm nhanh hơn (trông ít mệt hơn), nên khiến vòng lặp ILP tuần sau lại tiếp tục ưu tiên giao thêm ca cho họ.
## 5. Kết luận và hướng cải tiến
- Điểm cân bằng ổn định của hệ vòng kín đảm bảo mức mệt mỏi trung bình hội tụ và giữ cho độ chênh lệch mệt mỏi giữa các giám thị luôn bị chặn.
- **Hạn chế:** Do cách tính hồi phục theo ngày nghỉ nên mô hình chỉ mới đảm bảo công bằng về trạng thái mệt mỏi chứ chưa đảm bảo công bằng về tổng khối lượng công việc dài hạn.
- **Cải tiến**: Để khắc phục, có thể điều chỉnh mô hình theo một trong ba hướng: (1) là tính mức hồi phục theo số ca trống thay vì số ngày nghỉ, (2) là áp đặt giới hạn số ca tối đa trong một ngày (kết hợp ràng buộc Module 3), hoặc (3) là thêm khoản phạt độ lệch tải cộng dồn vào hàm mục tiêu ILP.