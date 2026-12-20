# Hướng dẫn sử dụng — Smart Timetable

Ứng dụng xếp thời khóa biểu sử dụng hai phương pháp **Backtracking** và **Bat Algorithm**, cùng dùng mô hình ràng buộc CSP của SimpleAI. Dự án có giao diện desktop PySide6 và chế độ dòng lệnh.

## 1. Yêu cầu

- Python 3.9 trở lên.
- Các thư viện trong `requirements.txt`.

## 2. Cài đặt

Mở Terminal/CMD tại thư mục dự án và chạy:

```bash
python -m pip install -r requirements.txt
```

## 3. Chạy giao diện ứng dụng

```bash
python gui.py
```

Trong giao diện:

1. Vào **Tổng quan** và chọn thuật toán cần chạy.
2. Điều chỉnh số cá thể, số vòng lặp và random seed nếu chạy BAT.
3. Chọn thư mục lưu kết quả (nếu cần), sau đó nhấn **BẮT ĐẦU XẾP LỊCH**.
4. Xem lịch ở mục **Thời khóa biểu**; chọn thuật toán để chuyển kết quả.
5. Nhấn **Xuất CSV** để lưu bảng lịch. Với BAT, lịch sử fitness được lưu tại `results/bat/fitness_history.csv`.
6. Mục **Phân tích BAT** hiển thị biểu đồ hội tụ fitness.

## 4. Chạy bằng dòng lệnh

```bash
python main.py
python main.py --algorithm backtracking
python main.py --algorithm bat
```

Có thể thay đổi tham số BAT:

```bash
python main.py --algorithm bat --bats 40 --iterations 300 --seed 3
```

## 5. Dữ liệu và ràng buộc

Sửa dữ liệu mẫu tại `scheduler/config.py`:

- `DAYS`: các ngày học.
- `PERIODS`: các tiết trong ngày.
- `ROOMS`: mã phòng và loại phòng (`LT`, `LAB`).
- `LESSONS`: danh sách buổi học cần xếp.

Các ràng buộc hiện tại: không trùng thời gian của cùng lớp, giảng viên hoặc phòng; hai buổi có cùng `repeat_key` phải được xếp ở hai ngày khác nhau.

## 6. Cấu trúc chính

- `gui.py`: giao diện desktop PySide6.
- `main.py`: điểm chạy dòng lệnh.
- `scheduler/config.py`: dữ liệu và tham số mặc định.
- `scheduler/csp_model.py`: mô hình CSP dùng SimpleAI.
- `scheduler/backtracking_solver.py`: bộ giải Backtracking.
- `scheduler/bat_solver.py`: phần triển khai Bat Algorithm.
- `scheduler/common.py`: kiểm tra ràng buộc và xuất CSV.
- `tests/`: kiểm thử logic xếp lịch.

**Lưu ý:** SimpleAI cung cấp cấu trúc `CspProblem` và các thành phần CSP. Vòng lặp Bat Algorithm được triển khai riêng trong `scheduler/bat_solver.py`; SimpleAI không cung cấp sẵn thuật toán BAT. BAT là metaheuristic nên không bảo đảm mọi lần chạy đều tìm được nghiệm hợp lệ.

## 7. Chạy kiểm thử

```bash
python -m unittest discover -s tests -v
```
