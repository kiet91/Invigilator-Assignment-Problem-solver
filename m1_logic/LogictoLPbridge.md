# Module 1: Cầu nối Logic và LP

## 1. Định nghĩa các biến:
- $x_{ij} \in \{0,1\}$: biến nhị phân.
- $x_{ij}=1$: giám thị $i$ được phân công coi ca thi $j$  
(tương đương $Assign(i,j)$ = True).
- $x_{ij}=0$: giám thị $i$ không được phân công coi ca thi $j$  
(tương đương $Assign(i,j)$ = False).
- $r_j$: số giám thị cần cho ca thi $j$.

**Quy tắc chuyển đổi:** literal $a \mapsto x_a$, literal $\neg a \mapsto (1 - x_a)$, một clause tuyển $\mapsto$ tổng $\ge 1$.

## 2. Chuyển đổi các luật cứng (Hard Rules):
### Capacity (Sức chứa):
* Công thức logic:   
  $$
  \forall j \in J, \exists i_1, i_2 \in I : (i_1 \neq i_2 \land Assign(i_1, j) \land Assign(i_2, j) \land \forall i_3 \in I \, ((i_3 \neq i_1 \land i_3 \neq i_2) \to \neg Assign(i_3, j)))
  $$
* Dạng CNF: "đúng $r_j$" = "ít nhất $r_j$" ∧ "nhiều nhất $r_j$".
  * Nhiều nhất $r_j$: gồm $\binom{n}{r_j+1}$ clause.

  * Ít nhất $r_j$: gồm $\binom{n}{n-r_j+1}$ clause. 

* Công thức LP:  
  $$
  \sum_{i \in I} x_{ij} = r_j \quad \forall j \in J
  $$  
  Tổng số giám thị được phân công cho mỗi ca $j$ phải bằng chính xác $r_j$. 

### No double-booking (không trùng lịch):  
* Công thức logic:   
  $$
  \forall i \in I, \forall j_1, j_2 \in J : (Overlap(j_1, j_2) \land Assign(i, j_1) \rightarrow \neg Assign(i, j_2))
  $$   

* Dạng CNF: $\neg x_{i,j_1} \lor \neg x_{i,j_2}$, chuyển thành $(1 - x_{i,j_1}) + (1 - x_{i,j_2}) \ge 1$ $\iff$ $x_{i,j_1} + x_{i,j_2} \le 1$.

* Công thức LP:   
  $$
  x_{i,j_1} + x_{i,j_2} \le 1 \qquad \forall i \in I,\ \forall j_1, j_2 \in J : Overlap(j_1, j_2)
  $$

  Nếu 2 ca trùng giờ, một giám thị chỉ được chọn nhiều nhất 1 ca.

### Availability (tính khả dụng):   
* Công thức logic:  
  $$
  \forall i \in I, \forall j \in J : Busy(i, j) \rightarrow \neg Assign(i, j) 
  $$

* Dạng CNF: $\neg x_{ij}$, chuyển thành $(1 - x_{ij}) \ge 1$, tức $x_{ij} = 0$.

* Công thức LP:   
  $$
  x_{ij} = 0 \qquad \forall i \in I,\ \forall j \in J : Busy(i, j)
  $$ 
  Không phân công đối với các giám thị đã báo bận.

