# MODULE 1: LOGIC
## Lý do chọn bộ giải Z3
- Z3 hỗ trợ nhiều kiểu dữ liệu hơn Python SAT.
- Z3 có độ phức tạp thấp hơn Python SAT, sử dụng ngôn ngữ code thông dụng và dễ tiếp cận hơn.

## Giả định về dữ liệu
- **Lịch bận:** dataset không có, nên nhóm cho ngẫu nhiên 20% số cặp (giám thị, phiên) là bận, dùng seed của nhóm. Không lấy các cặp đã có trong lịch gốc, nên lịch gốc luôn hợp lệ (`baseline_z3 = SAT` là do cách tạo dữ liệu).
- **Trùng giờ:** hai phiên trùng giờ khi cùng `MS Ca thi`. Đúng vì mọi ca dài 150 phút theo 5 khung giờ cố định nối tiếp nhau.
- **Cơ sở:** lấy từ cột `Nhiệm vụ` (LTK → CS1, DiAn → CS2). Cách này điền được 28 dòng bị thiếu cơ sở.
- **Phiên thi:** `Session_ID` = mã ca + cơ sở. Nhóm không phân biệt vai trò Trưởng HĐ / Thư ký / CBCT để mô hình đơn giản hơn.


# MODULE 2: LINEAR & INTERGER PROGRAMING
## Lý do chọn mô hình L1 Deviation thay vì Min-max load
- **Phương án 1 - Phương sai (Variance):**   
Giả sử:  $\overline{w}$: Mức phân công công việc trung bình mong đợi của Khoa (ca/người).   
&emsp;&emsp;&nbsp;&nbsp;&nbsp;&nbsp; $w_i$: Công việc thực tế của từng giám thị.  
$\rightarrow$ Phương sai được tính bằng $(\overline{w} - w_i)^2$   
$\rightarrow$ Đây là hàm bậc 2.  
$\rightarrow$ Khiến cho bài toán trở thành dạng MIQP (cực kỳ phức tạp) dẫn đến phá vỡ quy luật ILP.  
$\rightarrow$ Loại bỏ phương án 1.

- **Phương án 2 - Mô hình Min-Max (Min-Max load):**   
Giả sử:  $w_i$: Khối lượng công việc thực tế của từng giám thị.  
&emsp;&emsp;&nbsp;&nbsp;&nbsp;&nbsp; $t$: Biến phụ trợ đại diện cho ngưỡng công việc lớn nhất.  
$\rightarrow$ Mô hình thiết lập hàm mục tiêu ép đỉnh công việc xuống mức thấp nhất bằng công thức $\min t$ với ràng buộc $t \ge w_i$.  
$\rightarrow$ Đây là hàm tuyến tính (tuân thủ đúng chuẩn ILP), nhưng chỉ tập trung vào việc "gọt đỉnh" người làm nhiều nhất.  
$\rightarrow$ Tạo ra điểm mù trong phân bổ toàn cục: hệ thống sẽ đánh giá lịch phân công $(2, 1, 1)$ và $(2, 2, 0)$ là hoàn toàn tốt như nhau vì mức max đều bằng 2.  
$\rightarrow$ Không tối ưu được sự công bằng tuyệt đối cho toàn bộ tập thể.  
$\rightarrow$ Loại bỏ phương án 2.

- **Phương án 3 - Độ lệch L1 (L1 Deviation):**   
Giả sử:  $\overline{w}$: Mức phân công công việc trung bình mong đợi của Khoa (ca/người).   
&emsp;&emsp;&nbsp;&nbsp;&nbsp;&nbsp; $w_i$: Công việc thực tế của từng giám thị.  
$\rightarrow$ Mô hình thiết lập hàm mục tiêu tính tổng khoảng cách tuyệt đối đến mức trung bình $\overline{w}$.  
$\rightarrow$ Khắc phục được điểm mù của phương án 2 nhờ khả năng kéo tất cả mọi người về sát mức trung bình (ưu tiên lịch phân công $(2, 1, 1)$ hơn $(2, 2, 0)$).
$\rightarrow$ Đảm bảo tính công bằng toàn cục cho tập thể.  
$\rightarrow$ Dễ dàng được "tuyến tính hóa" để tuân thủ nghiêm ngặt chuẩn quy hoạch tuyến tính nguyên (ILP) bằng cách sử dụng các biến phụ trợ $d_i$ cùng hai hệ bất phương trình ràng buộc: $d_i \ge w_i - \overline{w}$ và $d_i \ge \overline{w} - w_i$.  
$\rightarrow$ Giải quyết trọn vẹn bài toán.  
$\rightarrow$ Chọn phương án 3

## Lý do lựa chọn solver PuLP
- **Phương án 1 - solver SCIP:**  
    Là solver chuyên dùng để xử lý các bài toán phức tạp như tối thiểu hóa phương sai thực tế (MIQP).  
    Nhóm dã đưa bài toán về chuẩn ILP cơ bản.  
    → Loại bỏ phương án 1.

- **Phương án 2 - solver OR-Tools:**  
    Cú pháp thiết lập mảng và khai báo biến của nó hơi phức tạp.
    → Loại bỏ phương án 2.  

- **Phương án 3 - solver PuLP:**  
    Solver này đủ sức mạnh để xử lý mượt mà mô hình ILP (kết hợp hàm mục tiêu L1 và các điểm phạt mềm).  
    Cú pháp viết phương trình khá trực quan, gần gũi với ngôn ngữ toán học tự nhiên.   
    $\rightarrow$ Dễ dàng "dịch" trực tiếp các hệ bất phương trình.
    $\rightarrow$ Chọn phương án 2.

# Module 3: Automata & Formal Languages
## Lý do lựa chọn $k=4$
- Trong ràng buộc "không quá 2 ngày làm liên tiếp", số ngày tối đa có thể làm trong cửa sổ 7 ngày là 5 ngày (ví dụ: W-WW-WW). Khi đó nếu chọn $k>=5$ thì sẽ không bao giờ vi phạm.
- Nếu chọn $k<=2$ thì sẽ khiến cho ràng buộc "không quá 2 ngày làm liên tiếp" vô dụng.  

$\rightarrow$ Có thể chọn $k=3$ hoặc $k=4$ để tối ưu bài toán. Trong dự án này, nhóm quyết định chọn $k=4$.

# Module 4: Discrete Dynamical Systems
## Chọn hướng đi
- Nhóm chọn hướng A: vòng lặp đóng, giải lại ILP theo từng tuần.
- Giải thích lý do: \
Có điểm cố định thật: Khối lượng công việc $w_{n+1}=w_n+A_nx_n$ chỉ là bộ đếm, không có cân bằng. Mệt mỏi có sự hồi phục, từ đó có trạng thái cân bằng.  
Có phản hồi từ ILP: Mệt mỏi tuần này làm tăng hệ số phạt khi gán ca tuần sau. Lịch được gán lại tác động ngược lên mệt mỏi, tạo thành vòng lặp đóng.  


## Thiết lập hệ thức truy hồi
- Sự thay đổi của mức độ mệt mỏi sau một tuần:      
    <div align="center">

    $$F_{i,n+1} = aF_{i,n} + b\ell_{i,n}-r\rho_{i,n} \tag{1} $$

    </div> 
 
    Trong đó:  
    $n \in \mathbb{N} $: chỉ số thời gian tính theo tuần $n=0,1,2,...$\
    $I$: tập hợp các giám thị.    
    $F_{i,n}$: Biến trạng thái thể hiện mức độ mệt mỏi của giám thị $i$ tại đầu tuần $n$.   
    $\ell_{i,n}$: số ca thi giám thị $i$ được gán trong tuần $n$.    
    $\rho_{i,n}$: số ngày nghỉ của giám thị $i$ trong tuần $n$    
    $a \in (0,1)$: Hệ số duy trì mệt mỏi tự nhiên (tỷ lệ mệt mỏi còn từ tuần trước sau khi nghỉ ngơi).  
    $b>0$: Hệ số gia tăng mệt mỏi khi phải gác thi trong tuần.  
    $r>0$: Hệ số phục hồi khi không có ca gác hoặc được nghỉ ngơi.  

- Số ca được gán phụ thuộc mệt mỏi:  
    Hệ số phạt trong mục tiêu ILP tuần $n$:  

    <div align="center">  

    $$\lambda_{i,n}=\lambda_0+kF_{i,n}$$

    </div> 

    Người càng mệt càng bị phạt khi gán thêm ca. Vì tổng số ca phải sắp xếp là cố định, ILP chuyển ca từ người mệt sang người khỏe. Mô hình hoá phản ứng đó bằng một hàm tuyến tính:

    <div align="center">  

    $$\ell_{i,n}=\overline\ell-\gamma(F_{i,n}-\overline F_n) \tag{2}$$

    </div> 

    Trong đó:  
    $\overline\ell$: số ca trung bình mỗi người mỗi tuần.  
    $\overline F_n$: mệt mỏi trung bình của cả nhóm.  
    $\gamma>0$: độ nhạy, tức ILP giảm bao nhiêu ca khi mệt mỏi tăng thêm 1 đơn vị.  

- Thay $(2)$ vào $(1)$ ta được hệ thức truy hồi:
  <div align="center">   
    
  $$F_{i,n+1}$$ = $$(a - b\gamma)F_{i,n}$$ + $$b\gamma\overline{F_n}$$ + $$b\overline{\ell}$$ - $$r\rho_{i,n}$$
  
  </div> 

    
