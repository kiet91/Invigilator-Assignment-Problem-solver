# Module 2: Đặc tả các ràng buộc mềm và Hàm mục tiêu

## 1. Sở thích địa điểm (Location preference):  
* **Phân loại sở thích của giám thị:**
  - Gần Cơ sở 1 (thích CS1).
  - Gần Cơ sở 2 (thích CS2).
  - Cân bằng (không có ưu tiên).
* **Định nghĩa biến phạt:**  
    $P_{loc, i}$: điểm phạt địa điểm của giám thị $i$. 
* **Điều kiện phạt:**   
    Điểm phạt này phát sinh mỗi khi hệ thống phân công giám thị $i$ coi thi tại cơ sở không khớp với nhóm nguyện vọng của họ.

## 2. Giới hạn mệt mỏi (Fatigue limits):
* **Ý nghĩa:**
    Hạn chế việc một giám thị nhận quá nhiều ca trong cả đợt thi.
* **Định nghĩa biến phạt:**   
    $P_{fat, i} \ge 0$: số ca giám thị $i$ nhận vượt ngưỡng $\tau = \lceil \bar{w} \rceil = 11$.
* **Ràng buộc:**
    $$P_{fat, i} \ge w_i - \tau$$
* **Hạn chế:** ngưỡng tính trên tổng tải nên khi L1 đã cân bằng (tải 10–11) thì $P_{fat} = 0$, chưa kiểm soát số ca trong một ngày. Hướng cải tiến: phạt số ca trong một ngày vượt ngưỡng.

## 3.Trọng số phạt (Penalty weights):  
* **Ý nghĩa:**  
  Để mô hình tự động cân bằng giữa việc tối ưu hóa độ công bằng (L1 Deviation) và sự hài lòng cá nhân, các điểm phạt sẽ được nhân với trọng số tương ứng là $W_{fair}$, $W_{loc}$ và $W_{fat}$.
* **Khoảng giá trị:**  
  Giá trị của các trọng số này được quy định nằm trong khoảng [0.5, 2.0].
* **Điều kiện khởi tạo:**  
    Được sinh ra ngẫu nhiên nhưng cố định thông qua mã hạt giống của nhóm bằng lệnh dòng lệnh sau: `python tools/make_seed.py CO2011-261-L-2510138 --weights`.

## 4. Hàm mục tiêu:
Hàm mục tiêu cộng dồn phần tối ưu hóa độ công bằng ($L_1$) và tổng điểm phạt từ ràng buộc mềm:  

$$\text{Objective} = \min \left( W_{fair} \sum_{i \in I} d_i + W_{\text{loc}} \sum_{i \in I} P_{\text{loc}, i} + W_{\text{fat}} \sum_{i \in I} P_{\text{fat}, i} \right)$$

Với trọng số seed: $0.69 \times 36.33 + 0.57 \times 40 + 1.66 \times 0 = 47.87$.