# Module 1: Logic (đặc tả và SAT)

Đặc tả các luật cứng của bài toán phân công giám thị bằng logic vị từ, kiểm tra tính thỏa được bằng Z3, và chuyển các luật sang bất phương trình tuyến tính cho Module 2.

## Các file

| File | Nội dung | Yêu cầu |
| --- | --- | --- |
| `predicatelogic.md` | Tập hợp, tham số, vị từ và công thức các luật cứng | 1.1 |
| `predicate_logic.py` | Lớp `IAP`: dựng luật bằng Z3, trả về model (SAT) hoặc unsat core tối thiểu (UNSAT) | 1.2 |
| `run_test.py` | Chạy 5 test case, ví dụ đồ chơi (cả bản CNF thuần), một lát dữ liệu và toàn bộ dữ liệu | 1.2 |
| `test_case.md` | Mô tả 5 test case và kết quả mong đợi | 1.2 |
| `sat_result.json` | Kết quả kiểm tra trên toàn bộ dữ liệu (tự sinh khi chạy) | 1.2 |
| `LogictoLPbridge.md` | Chuyển từng luật: logic → CNF → bất phương trình LP | 1.3 |

## Cách chạy

Từ thư mục gốc của repo:

    python run_all.py --seed <seed> --stage m1

Thay `<seed>` bằng số trong `data/seed.txt`.