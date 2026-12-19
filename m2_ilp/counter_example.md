# Module 2: Ví dụ phản chứng - Nới lỏng biến nhị phân thành biến liên tục 

## 1. Mô hình sai (Wrong modeling):
* Giả sử ban đầu khai báo biến phân công $x_{ij}$ là biến số thực liên tục (Continuous) $x_{ij} \in [0, 1]$ thay vì biến nhị phân (Binary) $x_{ij} \in \{0, 1\}$.
* Lý do có thể dẫn tới lựa chọn này:
  - Do bài toán Quy hoạch tuyến tính nguyên (ILP) thuộc lớp NP-hard nên tốn rất nhiều thời gian giải nếu dữ liệu lớn. Việc chọn biến liên tục (Linear Relaxation) giúp bộ giải (solver) áp dụng thuật toán Simplex và chạy xong trong vài giây thay vì mất hàng giờ với thuật toán Branch-and-Bound.
  - Do thiết lập sai kiểu dữ liệu ban đầu. Ví dụ: khi khai báo `LpVariable` trong thư viện PuLP mà quên truyền tham số `cat='Binary'`, mặc định kiểu biến sẽ là số thực liên tục (Continuous) $\rightarrow$ Bộ giải sẽ tự động chạy mô hình dưới dạng LP liên tục.
  - Hay nghĩ rằng máy giải ra nghiệm số thực thì chỉ cần viết thêm hàm làm tròn về 0 hoặc 1. Tuy nhiên, trong bài toán phân công kết hợp hàm mục tiêu $L_1$, việc làm tròn này sẽ phá vỡ ràng buộc sức chứa của ca thi hoặc gây trùng lịch.

## 2. Thiết lập mô hình thu nhỏ (Mini-model Setup): 
* **Dữ liệu đầu vào:** 4 giám thị ($i_1, i_2, i_3, i_4$) và 3 ca thi ($j_1, j_2, j_3$).
* **Tham số:**
  - *Thời gian:* Ca 1 và ca 2 diễn ra **cùng một khung giờ**.
  - *Địa điểm:* Ca 1 và ca 2 ở Cơ sở 1 (CS1). Ca 3 ở Cơ sở 2 (CS2).
  - *Tổng số phân công:* 3 ca $\times$ 2 người/ca = 6. 
  - *Mức công việc trung bình:* $\bar{w} = \frac{3 \text{ ca} \times 2 \text{ người/ca}}{4 \text{ giám thị}} = 1.5$ ca/người.
* **Biến quyết định:**
  - $x_{ij} \in [0, 1]$: Mức độ giám thị $i$ được phân công coi thi ca $j$.
  - $w_i = \sum_{j=1}^3 x_{ij}$ : Tổng khối lượng công việc của giám thị $i$.
  - $d_i \ge 0$: Biến phụ trợ đo độ lệch tuyệt đối $L_1$ của giám thị $i$.
* **Ràng buộc cứng:**
  - *Sức chứa:* Mỗi ca cần đúng 2 giám thị:
     $$\sum_{i=1}^{4} x_{ij} = 2 \quad \forall j \in \{j_1, j_2, j_3\}$$
  - *Không trùng lịch:* Giám thị không thể coi Ca 1 và Ca 2 cùng lúc:
     $$x_{i1} + x_{i2} \le 1 \quad \forall i \in \{1, 2, 3, 4\}$$
  - *Tính khả dụng:* (Giả định trong kịch bản này cả 4 giám thị đều rảnh).
* **Ràng buộc mềm:**
  - *Giới hạn mệt mỏi* ($P_{fat, i}$): Ngưỡng $\tau = 1$ ca, tính trên tổng tải của mỗi người. Phạt nếu tổng ca làm vượt quá 1: $P_{fat, i} \ge w_i - 1$ và $P_{fat, i} \ge 0$.
  - *Sở thích địa điểm:* Toàn bộ 4 giám thị đều chỉ thích coi thi ở CS1.
* **Hàm mục tiêu:** 
  $$\text{Objective} = \min \left( \sum_{i=1}^4 d_i + W_{loc} \sum_{i=1}^4 P_{loc, i} + W_{fat} \sum_{i=1}^4 P_{fat, i} \right)$$
  với điều kiện tuyến tính hóa $L_1$: $d_i \ge w_i - 1.5$ và $d_i \ge 1.5 - w_i$. $P_{loc, i}, P_{fat, i}$ là điểm phạt từ các ràng buộc mềm địa điểm và mệt mỏi với trọng số $W_{loc}, W_{fat} \in [0.5, 2.0]$.

## 3. Phân tích và kết quả của bộ giải (Solver):
Để tối thiểu hóa hàm mục tiêu, $x = 0.5$ cho mọi cặp là một nghiệm tối ưu của LP (LP có thể có nhiều nghiệm tối ưu). Dưới đây là cách mô hình hợp thức hóa nghiệm này:

* **Kiểm tra ràng buộc cứng (Hard Constraints):**
  - *Sức chứa (2 người/ca):* Tại mỗi ca $j$, $\sum_{i=1}^4 x_{ij} = 0.5 + 0.5 + 0.5 + 0.5 = 2.0$ (Thỏa mãn).
  - *Không trùng lịch:* Ca 1 và ca 2 trùng giờ, kiểm tra $x_{i1} + x_{i2} \le 1$ \implies $0.5 + 0.5 = 1.0 \le 1$. Máy tính tự động lách luật cho giám thị coi thi 0.5 ở Ca 1 và 0.5 ở Ca 2.
* **Tính độ lệch $L_1$ ($d_i$):** 
  - Khối lượng công việc của mỗi người: $w_i = \sum_{j=1}^3 x_{ij} = 0.5 \times 3 = 1.5$.
  - Thế vào hệ bất phương trình: $d_i \ge 1.5 - 1.5$ và $d_i \ge 1.5 - 1.5 \implies d_i = 0$. Sự công bằng đạt tối đa ($\sum d_i = 0$).
* **Điểm phạt mệt mỏi ($P_{fat, i}$):**
  - *Điều kiện phạt:* Khi $w_i$ vượt quá ngưỡng 1 ca/ngày ($P_{fat, i} \ge w_i - 1$).
  - *Tính toán:* Vì $w_i = 1.5$, khi đó điểm phạt mệt mỏi là một số thập phân: $P_{fat, i} = 1.5 - 1 = 0.5$. Tổng $P_{fat} = 4 \times 0.5 = 2$, bằng đúng nghiệm nguyên $(2, 2, 1, 1): 1 + 1 + 0 + 0 = 2$ 
* **Điểm phạt địa điểm ($P_{loc, i}$):**
  - *Điều kiện phạt:* Khi gác tại cơ sở không khớp nguyện vọng (Ca 3 ở CS2). Toán học biểu diễn: $P_{loc, i} = x_{i3}$.
  - *Tính toán:* Tương tự, tổng $P_{loc} = 4 \times 0.5 = 2$ cũng bằng nghiệm nghiên (2 người coi ca 3).

**Kết quả:** Với mọi trọng số bằng 1: $Z_{LP} = 0 + 2 + 2 = 4$, còn nghiệm nguyên tốt nhất $Z_{ILP} = 2 + 2 + 2 = 6$ chênh lệch nằm trọn ở độ lệch L1.

## 4. Kết luận tính vô lý:
Bộ giải xuất ra nghiệm tối ưu với lịch trình $x_{ij} = 0.5$ đều cho mọi giám thị. Dù nó đạt sự công bằng tuyệt đối trên phương diện toán học (độ lệch $L_1 = 0$) và thỏa mãn các ràng buộc cứng, nhưng nó hoàn toàn không thể thực thi trong thực tế. 
Ta không thể phân công "0.5 giám thị" vào một ca coi thi, hay yêu cầu họ coi nửa ca 1 và nửa ca 2 cùng lúc (hai ca trùng giờ) (ca 1 và ca 2 cùng ở CS1) Ví dụ này chứng minh rằng việc giữ nguyên tập giá trị nhị phân $x_{ij} \in \{0, 1\}$ là bắt buộc để mô hình đảm bảo tính thực tế.