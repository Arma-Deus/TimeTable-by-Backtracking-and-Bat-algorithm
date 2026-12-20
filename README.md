# Giải bài toán xếp thời khóa biểu bằng Backtracking và Bat Algorithm

Dự án triển khai hai bộ giải trong cùng một repository. Hai thuật toán có module riêng, cùng sử dụng một mô hình ràng buộc CSP được khai báo bằng **SimpleAI** và cùng đọc dữ liệu đầu vào để có thể so sánh.

## Phân công công việc của từng thành viên

| STT | Họ và tên sinh viên | Mã số sinh viên | Phân công công việc | Tiến độ hoàn thành |
|:---:|----------------------|:---------------:|---------------------|:------------------:|
| 1 | Phạm Nguyễn Hoàng Việt | 31251024076 | Viết code chạy demo, làm giao diện GUI, viết chương 4 | 100% |
| 2 | Trần Trọng Nguyễn | 31252025718 | Viết chương 2, chương 3 | 100% |
| 3 | Lê Phước Thiện | 31251025722 | Làm slide, viết chương 5 | 100% |
| 4 | Lê Nguyễn Minh Khôi | 31251026324 | Thuyết trình, viết chương 1, chương 6 | 100% |


## 1. Cấu trúc dự án

```text
xep_lich_ai_github/
├── main.py                         # Điểm chạy chung, chọn thuật toán bằng CLI
├── gui.py                          # Giao diện desktop PySide6
├── run_gui.bat                     # Mở giao diện trên Windows
├── requirements.txt                # SimpleAI và PySide6
├── README.md
├── .gitignore
├── scheduler/
│   ├── __init__.py
│   ├── config.py                   # Dữ liệu mẫu và tham số BAT
│   ├── common.py                   # Miền giá trị, kiểm tra độc lập, CSV
│   ├── csp_model.py                # Mô hình CSP bằng SimpleAI dùng chung
│   ├── backtracking_solver.py      # Bộ giải Backtracking của SimpleAI
│   └── bat_solver.py              # Bat Algorithm tự cài đặt + SimpleAI CSP
├── tests/
│   └── test_scheduler.py
└── results/
    ├── backtracking/
    └── bat/
```

**Phân chia rõ ràng:** `backtracking_solver.py` chỉ chạy Backtracking; `bat_solver.py` chỉ triển khai vòng lặp Bat Algorithm. `csp_model.py` định nghĩa CSP bằng SimpleAI cho cả hai. Không gọi Backtracking hoặc Min-Conflicts bên trong BAT.

## 2. Công nghệ sử dụng

- Python 3.9 trở lên.
- `simpleai`: dùng `CspProblem` để khai báo biến, miền giá trị và các ràng buộc CSP.
- `PySide6`: xây dựng giao diện desktop gồm form cấu hình, bảng thời khóa biểu, dữ liệu đầu vào và biểu đồ fitness.
- Backtracking: gọi `backtrack` của SimpleAI với heuristic MCV, LCV và inference.
- Bat Algorithm: tự cài đặt các bước khởi tạo quần thể, cập nhật tần số/vận tốc/vị trí, local search, loudness và pulse rate. BAT đọc `variables`, `domains`, `constraints` từ đối tượng `CspProblem` của SimpleAI và tính fitness bằng cách đếm các ràng buộc CSP bị vi phạm.
- Thư viện chuẩn: `random`, `math`, `time`, `csv`, `argparse`, `pathlib`, `dataclasses`, `unittest`.

**Lưu ý về vai trò SimpleAI:** SimpleAI không cung cấp sẵn Bat Algorithm. Trong phiên bản này, SimpleAI cung cấp mô hình CSP và các hàm ràng buộc; vòng lặp tối ưu hóa Dơi vẫn do dự án tự triển khai. Vì thế có thể mô tả chính xác là **Bat Algorithm kết hợp mô hình CSP của SimpleAI**, không phải BAT có sẵn trong SimpleAI.

## 3. Cài đặt

Mở Terminal tại thư mục gốc repository:

```bash
python -m pip install -r requirements.txt
```

`requirements.txt` cài SimpleAI và PySide6. SimpleAI cần cho cả hai thuật toán; PySide6 dùng cho giao diện desktop. Nếu chỉ dùng CLI, PySide6 vẫn được cài theo file requirements chung.

## 4. Cách chạy

Mở giao diện desktop:

```bash
python gui.py
```

Trên Windows có thể chạy `run_gui.bat`. Giao diện cho phép chọn thuật toán, chỉnh tham số BAT, xem lịch, xem biểu đồ fitness và xuất CSV.

Chạy cả hai thuật toán bằng dòng lệnh:

```bash
python main.py
```

Chỉ chạy Backtracking:

```bash
python main.py --algorithm backtracking
```

Chỉ chạy BAT + SimpleAI CSP:

```bash
python main.py --algorithm bat
```

Tùy chỉnh số dơi, số vòng lặp và seed:

```bash
python main.py --algorithm bat --bats 60 --iterations 500 --seed 10
```

Chọn thư mục lưu kết quả:

```bash
python main.py --algorithm both --output-dir ket_qua
```

## 5. Dữ liệu bài toán

Dữ liệu mẫu nằm tại `scheduler/config.py`:

- `DAYS`: các ngày có thể học.
- `PERIODS`: các tiết học trong ngày.
- `ROOMS`: mã phòng và loại phòng (`LT` hoặc `LAB`).
- `LESSONS`: danh sách các buổi học cần xếp.

Mỗi phần tử trong `LESSONS` gồm `id`, `subject`, `class_name`, `teacher`, `room_type` và `repeat_key`. Chỉnh sửa file này để thay dữ liệu thực nghiệm; cả hai thuật toán sẽ đọc cùng cấu hình.

## 6. Ràng buộc

1. Một lớp không học hai môn trong cùng ngày và tiết.
2. Một giảng viên không dạy hai lớp trong cùng ngày và tiết.
3. Một phòng không được sử dụng cho hai buổi trong cùng ngày và tiết.
4. Hai buổi có cùng `repeat_key` phải nằm ở hai ngày khác nhau.
5. Buổi học phải được xếp vào phòng đúng loại; miền giá trị được tạo chỉ chứa phòng phù hợp.

## 7. Vai trò SimpleAI và mô tả thuật toán

### Mô hình CSP dùng chung – `scheduler/csp_model.py`

- Mỗi buổi học là một biến CSP.
- Miền của mỗi biến là các bộ `(ngày, tiết, phòng)` phù hợp.
- Mỗi cặp buổi học có một ràng buộc nhị phân, trả về `True` khi hai buổi không xung đột.
- `CspProblem(variables, domains, constraints)` của SimpleAI lưu trữ mô hình này.

### Backtracking – `scheduler/backtracking_solver.py`

- Dùng `backtrack()` từ SimpleAI để tìm phép gán thỏa mãn CSP.
- Sử dụng MCV (`MOST_CONSTRAINED_VARIABLE`), LCV (`LEAST_CONSTRAINING_VALUE`) và `inference=True`.

### Bat Algorithm – `scheduler/bat_solver.py`

- Mỗi con dơi biểu diễn một thời khóa biểu; mỗi chiều vị trí là chỉ số slot của một buổi học trong miền CSP tương ứng.
- Quần thể được khởi tạo bằng các vị trí ngẫu nhiên trong `CspProblem.domains`.
- Mỗi cá thể được giải mã thành phép gán `buổi học -> slot`.
- Hàm fitness duyệt các cặp `(scope, constraint)` trong `CspProblem.constraints` của SimpleAI; mỗi ràng buộc bị vi phạm bị phạt 100 điểm. Fitness = 0 nghĩa là tất cả ràng buộc CSP đều thỏa mãn.
- Vòng lặp BAT tự cập nhật tần số, vận tốc, vị trí, tìm kiếm cục bộ theo loudness, pulse rate và chấp nhận nghiệm.
- BAT là metaheuristic nên không bảo đảm tìm được nghiệm hợp lệ trong mọi lần chạy.

## 8. Kết quả đầu ra

```text
results/
├── backtracking/
│   └── timetable.csv
└── bat/
    ├── timetable.csv
    └── fitness_history.csv
```

`fitness_history.csv` lưu fitness tốt nhất theo vòng lặp, có thể dùng để vẽ biểu đồ hội tụ. CSV dùng UTF-8 BOM để mở bằng Excel thuận tiện. Các file kết quả được Git bỏ qua để tránh làm rối repository.

## 9. Kiểm thử

Cài dependencies trước, sau đó chạy:

```bash
python -m unittest discover -s tests -v
```

## 10. Lưu ý khi thực nghiệm và so sánh

- Hai bộ giải dùng cùng biến, miền giá trị và ràng buộc CSP.
- Backtracking là tìm kiếm có hệ thống; BAT là thuật toán tối ưu gần đúng.
- Nên chạy BAT với nhiều seed và ghi nhận fitness, thời gian, tỷ lệ tìm được lịch hợp lệ. Không kết luận từ một lần chạy.
- Số liệu thời gian phải lấy trên máy thực nghiệm của nhóm.
- Dữ liệu hiện tại chỉ là dữ liệu minh họa; thay bằng dữ liệu thực tế nếu đề tài có.

## 11. Đưa dự án lên GitHub

Tạo repository mới rồi mở Terminal tại thư mục dự án:

```bash
git init
git add .
git commit -m "Add timetable scheduling with Backtracking and BAT"
git branch -M main
git remote add origin https://github.com/<username>/<repository>.git
git push -u origin main
```

Thay `<username>` và `<repository>` bằng thông tin repository của bạn.
