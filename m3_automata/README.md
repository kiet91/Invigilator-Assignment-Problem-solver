# m3_automata: luật thời gian bằng DFA

## Chạy

```bash
python run_all.py --seed 238190710 --stage m3
```

Hoặc chạy riêng: `python m3_automata/build_automata.py`. Chạy mất khoảng 2 phút, phần lớn là lần giải lại ILP có DFA.

## Đầu ra

Mọi file được sinh lại sau mỗi lần chạy và luôn giống nhau.

| File | Nội dung |
|---|---|
| `dfa_consecutive.json` | Không quá 2 ngày làm liên tiếp. `w0`–`w2` là độ dài chuỗi ngày làm hiện tại, `dead` là vi phạm |
| `dfa_night_rest.json` | Sau ngày có ca đêm phải nghỉ. `afterN` là hôm qua làm ca đêm |
| `dfa_7_day_window.json` | Tối đa 4 ngày làm trong mọi cửa sổ 7 ngày. Trạng thái lưu 6 ngày gần nhất dưới dạng bit |
| `dfa_balance.json` | Req 3.4(a): \|#M − #A\| ≤ 3 trên mọi tiền tố. Bộ đếm từ −3 đến 3 và trạng thái `trap` |
| `product.json` | Tích của 3 DFA đầu (259 trạng thái) |
| `minimal.json` | Kết quả tối thiểu hóa (15 trạng thái) |
| `minimization.json` | `{"product_states": 259, "minimized_states": 15}` |

`dfa_balance.json` không nằm trong phép nhân. Chứng minh ngôn ngữ cân bằng tuyệt đối không chính quy nằm trong `m3_3.4.md`. Lý do chọn k = 4 nằm trong `Decision_3.1.md`.

## Chuỗi lịch

Mỗi giám thị có một ký hiệu cho mỗi ngày lịch, từ 18/05 đến 13/06 (27 ngày):
- Ký hiệu là loại của ca cuối cùng trong ngày, tức ưu tiên N > A > M.
- Ca trước 12h là M, trước 18h là A, còn lại là N.
- Ngày không có ca là `-`.

## Kiểm tra trong `run_m3`

- So từng DFA với hàm brute-force trên mọi chuỗi dài tối đa 8 và 20.000 chuỗi ngẫu nhiên theo seed.
- `DFA.is_minimal()` kiểm tra mọi cặp trạng thái đều phân biệt được (Myhill–Nerode), cho DFA tối thiểu và DFA cân bằng.
- Req 3.3: giải lại mô hình M2 có thêm DFA tối thiểu qua `RegularConstraintBuilder.constrain_solver`, so với lời giải không có DFA.
- Đếm số giám thị có chuỗi được chấp nhận, trên baseline và trên hai lời giải.

| Với seed 238190710 | Không DFA | Có DFA |
|---|---|---|
| Mục tiêu Z | 47.8668 | 49.5768 |
| Σd | 36.3288 | 36.3288 |
| Thỏa cả 3 luật | 21/73 | 73/73 |

Baseline thỏa cả 3 luật ở 41/73 giám thị.
