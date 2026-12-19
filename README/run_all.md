# Hướng dẫn chạy run_all.py

## Yêu cầu
Python 3.10 đến 3.12 (đã kiểm tra trên 3.12.10). Python 3.13 trở lên không cài được các phiên bản trong `requirements.txt`.

Trên Windows, nếu chưa có Python 3.12:

```powershell
winget install -e --id Python.Python.3.12
```

## Cài đặt
Chạy từ thư mục gốc của repo. Virtual environment `.venv312` đã được `.gitignore` bỏ qua nên không bị commit.

**Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv312
.venv312\Scripts\python -m pip install -r requirements.txt
```

## Chạy

```powershell
.venv312\Scripts\python run_all.py --seed 238190710
```

Chỉ chạy một phần:

```powershell
.venv312\Scripts\python run_all.py --seed 238190710 --stage m1
.venv312\Scripts\python run_all.py --seed 238190710 --stage m2
```

`--stage` nhận `all` (mặc định), `m1`, `m2`, `m3`, `m4`, `m5`. 

## Lỗi thường gặp

| Lỗi | Nguyên nhân | Cách xử lý |
|---|---|---|
| `No module named 'pandas'` | Đang dùng Python ngoài venv | Gọi đúng `.venv312\Scripts\python` |
| `LpVariable has no attribute 'dicts'` | Đang dùng PuLP 4 | Như trên, code cần `pulp==2.8.0` |
| `the following arguments are required: --seed` | Thiếu seed | Thêm `--seed 238190710` |
