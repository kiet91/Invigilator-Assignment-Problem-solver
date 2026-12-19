# Module 1: Đặc tả vị từ

## 1. Tập hợp:
- $I$: Tập hợp các giám thị coi thi
- $J$: Tập hợp các ca thi
- $C$: Tập hợp các cơ sở thi

## 2. Tham số:
- $r_j \in \mathbb{Z}_{>0}$ với $j \in J$: số giám thị cần cho ca thi $j$ (lấy từ dữ liệu)

## 3. Các vị từ:
Với $i \in I$, $j \in J$, $c \in C$.
- $Assign(i, j)$: giám thị $i$ được phân công coi ca thi $j$
- $Busy(i, j)$: giám thị $i$ bận ca thi $j$ (không coi thi ca $j$ được)
- $Overlap(j, k)$: Ca thi $j$ trùng ca thi $k$

    $\rightarrow$ Overlap đối xứng ($Overlap(j,k) \leftrightarrow Overlap(k,j)$) và không phản xạ ($\neg Overlap(j,j)$). Trong dữ liệu, $Overlap(j,k)$ đúng khi $j \neq k$ và hai phiên có cùng MS Ca thi.
- $AtCampus(j, c)$: Ca thi $j$ được tổ chức tại cơ sở $c$
- $Prefer(i, c)$: giám thị $i$ thích coi ca thi tại cơ sở $c$

    $\rightarrow$ Hai vị từ AtCampus và Prefer không dùng trong luật cứng, chúng dùng cho ràng buộc mềm về sở thích cơ sở ở Module 2.

## 4. Đặc tả các luật cứng (Hard Rules):
### Capacity (Sức chứa): Mỗi ca thi $j$ cần đúng $r_j$ giám thị
$$\forall j \in J, \exists i_1, i_2 \in I :\ \Big(i_1 \neq i_2 \land Assign(i_1, j) \land Assign(i_2, j) \land \forall i_3 \in I \ ( i_3 \neq i_1 \land i_3 \neq i_2 \rightarrow \neg Assign(i_3, j)) \Big)$$
Công thức trên viết cho trường hợp $r_j = 2$. Với $r_j$ bất kỳ cần $r_j$ lượng từ tồn tại nên công thức rất dài; đây là lý do luật đếm được chuyển sang bất phương trình
* Với mọi ca thi $j$, tồn tại chính xác 2 giám thị khác nhau được phân công cho ca thi $j$, không có người thứ 3

### No double-booking (không trùng lịch) : Một giám thị không thể coi hai ca thi khác nhau tại cùng một thời gian
$$\forall i \in I, \forall j_1, j_2 \in J : \Big(Overlap(j_1, j_2) \land Assign(i, j_1) \rightarrow \neg Assign(i, j_2)\Big)$$
* Mọi giám thị đều không thể coi thi 2 ca $j_1$, $j_2$ khác nhau nếu hai ca đó trùng thời gian

### Availability (tính khả dụng) : Nếu giám thị bận thì không coi thi ca đó
$$\forall i \in I, \forall j \in J : \Big(Busy(i, j) \rightarrow \neg Assign(i, j) \Big) $$
* Mọi giám thị $i$ bận ca thi $j$ bất kỳ thì không được phân công coi ca thi $j$ đó.