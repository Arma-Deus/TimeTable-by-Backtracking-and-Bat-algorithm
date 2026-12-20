# -*- coding: utf-8 -*-
"""Giao dien desktop PySide6 cho chuong trinh xep thoi khoa bieu AI."""

from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QThread, Signal, QRectF, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPainterPath, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from scheduler.common import export_schedule_csv, export_fitness_history, find_violations
from scheduler.config import DAYS, LESSONS, PERIODS, ROOMS, validate_input_data

APP_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = APP_DIR / "results"


class SchedulerWorker(QThread):
    """Chay thuat toan trong thread rieng de giao dien khong bi dung."""

    log = Signal(str)
    completed = Signal(object)

    def __init__(self, algorithm: str, output_dir: Path, bats: int, iterations: int, seed: int):
        super().__init__()
        self.algorithm = algorithm
        self.output_dir = output_dir
        self.bats = bats
        self.iterations = iterations
        self.seed = seed

    def run(self) -> None:
        results: dict[str, dict[str, Any]] = {}
        try:
            validate_input_data()
            selected = []
            if self.algorithm in ("both", "backtracking"):
                selected.append("backtracking")
            if self.algorithm in ("both", "bat"):
                selected.append("bat")

            for key in selected:
                if key == "backtracking":
                    self.log.emit("Đang chạy thuật toán Backtracking + SimpleAI...")
                    try:
                        from scheduler.backtracking_solver import solve_backtracking
                        schedule, elapsed = solve_backtracking(LESSONS)
                        violations = find_violations(schedule, LESSONS) if schedule else [
                            "Backtracking không tìm thấy lời giải phù hợp."
                        ]
                        output_path = None
                        if schedule:
                            output_path = export_schedule_csv(
                                schedule, self.output_dir / "backtracking" / "timetable.csv", LESSONS
                            )
                        results[key] = {
                            "schedule": schedule,
                            "elapsed": elapsed,
                            "violations": violations,
                            "output_path": output_path,
                            "ok": bool(schedule) and not violations,
                        }
                    except Exception as exc:  # hien thi loi trong giao dien
                        results[key] = {"schedule": None, "ok": False, "error": str(exc), "violations": []}

                elif key == "bat":
                    self.log.emit(
                        f"Đang chạy Bat Algorithm: {self.bats} cá thể, "
                        f"tối đa {self.iterations} vòng lặp, seed {self.seed}..."
                    )
                    try:
                        from scheduler.bat_solver import solve_bat
                        schedule, initial_fitness, best_fitness, history, elapsed = solve_bat(
                            lessons=LESSONS,
                            bat_count=self.bats,
                            max_iterations=self.iterations,
                            seed=self.seed,
                        )
                        violations = find_violations(schedule, LESSONS)
                        output_path = export_schedule_csv(
                            schedule, self.output_dir / "bat" / "timetable.csv", LESSONS
                        )
                        history_path = export_fitness_history(
                            history, self.output_dir / "bat" / "fitness_history.csv"
                        )
                        results[key] = {
                            "schedule": schedule,
                            "initial_fitness": initial_fitness,
                            "best_fitness": best_fitness,
                            "history": history,
                            "elapsed": elapsed,
                            "violations": violations,
                            "output_path": output_path,
                            "history_path": history_path,
                            "ok": not violations,
                        }
                    except Exception as exc:
                        results[key] = {"schedule": None, "ok": False, "error": str(exc), "violations": []}

            self.completed.emit(results)
        except Exception as exc:
            self.completed.emit({"_fatal": {"ok": False, "error": str(exc)}})


class FitnessChart(QWidget):
    """Bieu do fitness nhe, khong can them thu vien ve do thi."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.history: list[tuple[int, int]] = []
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_history(self, history: list[tuple[int, int]] | None) -> None:
        self.history = history or []
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - ten ham Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#FFFFFF"))

        area = QRectF(58, 18, max(20, self.width() - 82), max(20, self.height() - 58))
        if not self.history:
            painter.setPen(QColor("#8492A6"))
            painter.drawText(self.rect(), Qt.AlignCenter, "Chạy Bat Algorithm để xem biểu đồ hội tụ")
            painter.end()
            return

        xs = [int(point[0]) for point in self.history]
        ys = [int(point[1]) for point in self.history]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        if max_x == min_x:
            max_x = min_x + 1
        if max_y == min_y:
            max_y = min_y + 1
        y_pad = (max_y - min_y) * 0.08
        min_y_plot = max(0, min_y - y_pad)
        max_y_plot = max_y + y_pad
        if max_y_plot == min_y_plot:
            max_y_plot += 1

        painter.setFont(QFont("Segoe UI", 8))
        for fraction in range(5):
            y = area.top() + area.height() * fraction / 4
            painter.setPen(QPen(QColor("#E9EEF5"), 1, Qt.DashLine))
            painter.drawLine(int(area.left()), int(y), int(area.right()), int(y))
            value = max_y_plot - (max_y_plot - min_y_plot) * fraction / 4
            painter.setPen(QColor("#8391A5"))
            painter.drawText(QRectF(2, y - 9, 48, 18), Qt.AlignRight | Qt.AlignVCenter, f"{value:.0f}")

        painter.setPen(QPen(QColor("#D8E0EA"), 1))
        painter.drawLine(int(area.left()), int(area.bottom()), int(area.right()), int(area.bottom()))
        painter.drawLine(int(area.left()), int(area.top()), int(area.left()), int(area.bottom()))
        painter.setPen(QColor("#8391A5"))
        painter.drawText(QRectF(area.left(), area.bottom() + 8, 60, 18), Qt.AlignLeft, str(min_x))
        painter.drawText(QRectF(area.right() - 70, area.bottom() + 8, 70, 18), Qt.AlignRight, str(max(xs)))
        painter.drawText(QRectF(area.left(), area.bottom() + 25, area.width(), 18), Qt.AlignCenter, "Vòng lặp")

        path = QPainterPath()
        for index, (x_value, y_value) in enumerate(self.history):
            x = area.left() + (x_value - min_x) / (max_x - min_x) * area.width()
            y = area.bottom() - (y_value - min_y_plot) / (max_y_plot - min_y_plot) * area.height()
            if index == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        painter.setPen(QPen(QColor("#2878D0"), 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(path)
        last_x = area.left() + (xs[-1] - min_x) / (max_x - min_x) * area.width()
        last_y = area.bottom() - (ys[-1] - min_y_plot) / (max_y_plot - min_y_plot) * area.height()
        painter.setBrush(QBrush(QColor("#2878D0")))
        painter.setPen(QPen(QColor("#FFFFFF"), 2))
        painter.drawEllipse(QRectF(last_x - 4, last_y - 4, 8, 8))
        painter.end()


def make_card(title: str, subtitle: str | None = None) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(9)
    heading = QLabel(title)
    heading.setObjectName("cardTitle")
    layout.addWidget(heading)
    if subtitle:
        sub = QLabel(subtitle)
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        layout.addWidget(sub)
    return frame, layout


def make_metric(title: str, value: str, detail: str) -> QFrame:
    frame = QFrame()
    frame.setObjectName("metricCard")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(17, 14, 17, 14)
    layout.setSpacing(4)
    label = QLabel(title)
    label.setObjectName("metricTitle")
    number = QLabel(value)
    number.setObjectName("metricValue")
    note = QLabel(detail)
    note.setObjectName("metricDetail")
    layout.addWidget(label)
    layout.addWidget(number)
    layout.addWidget(note)
    return frame


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Timetable | Hệ thống xếp thời khóa biểu")
        self.resize(1440, 920)
        self.setMinimumSize(1120, 760)
        self.output_dir = DEFAULT_OUTPUT_DIR
        self.results: dict[str, dict[str, Any]] = {}
        self.worker: SchedulerWorker | None = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())
        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(28, 22, 28, 20)
        main_layout.setSpacing(18)
        main_layout.addWidget(self._build_header())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_dashboard_page())
        self.stack.addWidget(self._build_schedule_page())
        self.stack.addWidget(self._build_data_page())
        self.stack.addWidget(self._build_bat_page())
        main_layout.addWidget(self.stack, 1)
        root.addWidget(main_area, 1)

        self._apply_style()
        self._refresh_data_page()
        self._log("Ứng dụng đã sẵn sàng. Dữ liệu mẫu được nạp từ scheduler/config.py.")

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 24, 18, 20)
        layout.setSpacing(9)

        logo = QLabel("◈  SMART\n   TIMETABLE")
        logo.setObjectName("logo")
        layout.addWidget(logo)
        desc = QLabel("AI SCHEDULING SYSTEM")
        desc.setObjectName("sideCaption")
        layout.addWidget(desc)
        layout.addSpacing(28)

        self.nav_buttons: list[QPushButton] = []
        nav_items = [
            ("▦", "Tổng quan", 0),
            ("▤", "Thời khóa biểu", 1),
            ("▣", "Dữ liệu đầu vào", 2),
            ("⌁", "Phân tích BAT", 3),
        ]
        for icon, text, index in nav_items:
            button = QPushButton(f"{icon}    {text}")
            button.setProperty("nav", True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, i=index: self._navigate(i))
            layout.addWidget(button)
            self.nav_buttons.append(button)
        self.nav_buttons[0].setProperty("active", True)

        layout.addStretch(1)
        info = QLabel(f"{len(LESSONS)} buổi học  •  {len(DAYS)} ngày  •  {len(ROOMS)} phòng")
        info.setObjectName("sideInfo")
        info.setWordWrap(True)
        layout.addWidget(info)
        open_button = QPushButton("Mở thư mục kết quả ↗")
        open_button.setObjectName("sideAction")
        open_button.clicked.connect(self._open_output_folder)
        layout.addWidget(open_button)
        version = QLabel("DESKTOP EDITION 1.0")
        version.setObjectName("sideVersion")
        layout.addWidget(version)
        return sidebar

    def _build_header(self) -> QWidget:
        header = QWidget()
        row = QHBoxLayout(header)
        row.setContentsMargins(0, 0, 0, 0)
        titles = QVBoxLayout()
        title = QLabel("Hệ thống xếp thời khóa biểu")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Tối ưu lịch học bằng Backtracking và Bat Algorithm kết hợp SimpleAI CSP")
        subtitle.setObjectName("pageSubtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        row.addLayout(titles)
        row.addStretch(1)
        self.status_badge = QLabel("●  SẴN SÀNG")
        self.status_badge.setObjectName("statusReady")
        row.addWidget(self.status_badge, 0, Qt.AlignVCenter)
        return header

    def _build_dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        intro = QHBoxLayout()
        welcome = QVBoxLayout()
        h = QLabel("Bảng điều khiển")
        h.setObjectName("sectionTitle")
        p = QLabel("Thiết lập thuật toán và tạo thời khóa biểu tự động.")
        p.setObjectName("muted")
        welcome.addWidget(h)
        welcome.addWidget(p)
        intro.addLayout(welcome)
        intro.addStretch(1)
        layout.addLayout(intro)

        metrics = QHBoxLayout()
        metrics.setSpacing(13)
        metrics.addWidget(make_metric("TỔNG SỐ BUỔI HỌC", str(len(LESSONS)), "Dữ liệu cần xếp"))
        metrics.addWidget(make_metric("LỚP HỌC", str(len({x['class_name'] for x in LESSONS})), "Nhóm lớp trong dữ liệu"))
        metrics.addWidget(make_metric("PHÒNG HỌC", str(len(ROOMS)), "Phòng lý thuyết và thực hành"))
        metrics.addWidget(make_metric("KHUNG THỜI GIAN", f"{len(DAYS)} × {len(PERIODS)}", "Ngày học × tiết mỗi ngày"))
        layout.addLayout(metrics)

        body = QHBoxLayout()
        body.setSpacing(16)
        settings_card, settings = make_card("Cấu hình chạy thuật toán", "Chọn phương pháp tìm kiếm và điều chỉnh tham số cho Bat Algorithm.")
        form = QGridLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)

        form.addWidget(QLabel("Thuật toán"), 0, 0)
        self.algorithm_combo = QComboBox()
        self.algorithm_combo.addItem("Chạy cả hai thuật toán", "both")
        self.algorithm_combo.addItem("Backtracking + SimpleAI", "backtracking")
        self.algorithm_combo.addItem("Bat Algorithm + SimpleAI CSP", "bat")
        form.addWidget(self.algorithm_combo, 0, 1)

        form.addWidget(QLabel("Số cá thể (BAT)"), 1, 0)
        self.bats_spin = QSpinBox()
        self.bats_spin.setRange(1, 1000)
        self.bats_spin.setValue(40)
        form.addWidget(self.bats_spin, 1, 1)

        form.addWidget(QLabel("Số vòng lặp tối đa"), 2, 0)
        self.iterations_spin = QSpinBox()
        self.iterations_spin.setRange(0, 100000)
        self.iterations_spin.setValue(300)
        form.addWidget(self.iterations_spin, 2, 1)

        form.addWidget(QLabel("Random seed"), 3, 0)
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(0, 2147483647)
        self.seed_spin.setValue(3)
        form.addWidget(self.seed_spin, 3, 1)

        form.addWidget(QLabel("Thư mục lưu kết quả"), 4, 0)
        folder_row = QHBoxLayout()
        self.folder_label = QLabel(str(self.output_dir))
        self.folder_label.setObjectName("pathLabel")
        self.folder_label.setWordWrap(True)
        folder_row.addWidget(self.folder_label, 1)
        browse = QPushButton("Chọn...")
        browse.setObjectName("secondaryButton")
        browse.clicked.connect(self._choose_output_folder)
        folder_row.addWidget(browse)
        form.addLayout(folder_row, 4, 1)
        settings.addLayout(form)

        buttons = QHBoxLayout()
        self.run_button = QPushButton("▶   BẮT ĐẦU XẾP LỊCH")
        self.run_button.setObjectName("primaryButton")
        self.run_button.setMinimumHeight(46)
        self.run_button.clicked.connect(self._start_run)
        buttons.addWidget(self.run_button, 1)
        self.open_results_button = QPushButton("Mở kết quả")
        self.open_results_button.setObjectName("secondaryButton")
        self.open_results_button.setMinimumHeight(46)
        self.open_results_button.clicked.connect(self._open_output_folder)
        buttons.addWidget(self.open_results_button)
        settings.addLayout(buttons)

        note = QLabel("Ràng buộc: không trùng lịch lớp, giảng viên, phòng học; hai buổi cùng môn/lớp phải ở hai ngày khác nhau.")
        note.setObjectName("noteBox")
        note.setWordWrap(True)
        settings.addWidget(note)

        overview_card, overview = make_card("Thông tin mô hình", "Mô hình CSP được chia sẻ cho hai bộ giải.")
        overview.addWidget(self._info_row("Biến CSP", f"{len(LESSONS)} buổi học"))
        overview.addWidget(self._info_row("Ràng buộc cặp", f"{len(LESSONS) * (len(LESSONS) - 1) // 2} cặp biến"))
        overview.addWidget(self._info_row("Miền giá trị", "Ngày × tiết × phòng phù hợp"))
        overview.addWidget(self._info_row("Backtracking", "SimpleAI · MRV · LCV · Inference"))
        overview.addWidget(self._info_row("BAT fitness", "Fitness = 0 là không vi phạm"))
        overview.addStretch(1)
        self.last_run_label = QLabel("Chưa có lần chạy nào trong phiên này.")
        self.last_run_label.setObjectName("noteBox")
        self.last_run_label.setWordWrap(True)
        overview.addWidget(self.last_run_label)

        body.addWidget(settings_card, 3)
        body.addWidget(overview_card, 2)
        layout.addLayout(body, 1)

        log_card, log_layout = make_card("Nhật ký hoạt động")
        self.log_view = QTextEdit()
        self.log_view.setObjectName("logView")
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(115)
        self.log_view.setMaximumHeight(145)
        log_layout.addWidget(self.log_view)
        layout.addWidget(log_card)
        return page

    def _info_row(self, label: str, value: str) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 3, 0, 3)
        left = QLabel(label)
        left.setObjectName("muted")
        right = QLabel(value)
        right.setObjectName("infoValue")
        right.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(left)
        layout.addStretch(1)
        layout.addWidget(right)
        return row

    def _build_schedule_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        top = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("Thời khóa biểu kết quả")
        title.setObjectName("sectionTitle")
        sub = QLabel("Danh sách các buổi học sau khi thuật toán hoàn tất.")
        sub.setObjectName("muted")
        titles.addWidget(title)
        titles.addWidget(sub)
        top.addLayout(titles)
        top.addStretch(1)
        self.schedule_combo = QComboBox()
        self.schedule_combo.addItem("Backtracking", "backtracking")
        self.schedule_combo.addItem("Bat Algorithm", "bat")
        self.schedule_combo.currentIndexChanged.connect(self._refresh_schedule_table)
        top.addWidget(self.schedule_combo)
        export_button = QPushButton("↓  Xuất CSV")
        export_button.setObjectName("primaryButton")
        export_button.clicked.connect(self._export_selected_schedule)
        top.addWidget(export_button)
        layout.addLayout(top)

        table_card, table_layout = make_card("Chi tiết phân công", "Bảng có thể được mở bằng Excel sau khi xuất CSV.")
        self.schedule_table = QTableWidget(0, 7)
        self.schedule_table.setHorizontalHeaderLabels(["Mã buổi", "Lớp", "Ngày", "Tiết", "Môn học", "Giảng viên", "Phòng"])
        self._configure_table(self.schedule_table)
        table_layout.addWidget(self.schedule_table)
        layout.addWidget(table_card, 1)
        self.schedule_summary = QLabel("Chưa có dữ liệu thời khóa biểu. Hãy chạy thuật toán từ trang Tổng quan.")
        self.schedule_summary.setObjectName("noteBox")
        self.schedule_summary.setWordWrap(True)
        layout.addWidget(self.schedule_summary)
        return page

    def _build_data_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        title = QLabel("Dữ liệu đầu vào")
        title.setObjectName("sectionTitle")
        subtitle = QLabel("Dữ liệu mẫu hiện được khai báo trong scheduler/config.py.")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        lesson_card, lesson_layout = make_card("Danh sách buổi học", f"{len(LESSONS)} buổi học được dùng chung cho cả hai thuật toán.")
        self.lesson_table = QTableWidget(0, 6)
        self.lesson_table.setHorizontalHeaderLabels(["Mã buổi", "Lớp", "Môn học", "Giảng viên", "Loại phòng", "Nhóm buổi"])
        self._configure_table(self.lesson_table)
        lesson_layout.addWidget(self.lesson_table)
        layout.addWidget(lesson_card, 1)

        bottom = QHBoxLayout()
        room_card, room_layout = make_card("Danh sách phòng")
        self.room_table = QTableWidget(0, 2)
        self.room_table.setHorizontalHeaderLabels(["Mã phòng", "Loại phòng"])
        self._configure_table(self.room_table)
        room_layout.addWidget(self.room_table)
        time_card, time_layout = make_card("Khung thời gian")
        time_layout.addWidget(self._info_row("Ngày học", " · ".join(DAYS)))
        time_layout.addWidget(self._info_row("Tiết mỗi ngày", ", ".join(map(str, PERIODS))))
        time_layout.addWidget(self._info_row("Tổng slot LT", str(len(DAYS) * len(PERIODS) * sum(1 for x in ROOMS.values() if x == "LT"))))
        time_layout.addWidget(self._info_row("Tổng slot LAB", str(len(DAYS) * len(PERIODS) * sum(1 for x in ROOMS.values() if x == "LAB"))))
        bottom.addWidget(room_card, 1)
        bottom.addWidget(time_card, 2)
        layout.addLayout(bottom)
        return page

    def _build_bat_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        title = QLabel("Phân tích Bat Algorithm")
        title.setObjectName("sectionTitle")
        subtitle = QLabel("Theo dõi fitness tốt nhất qua các vòng lặp tối ưu.")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        metrics = QHBoxLayout()
        self.bat_initial_label = QLabel("—")
        self.bat_best_label = QLabel("—")
        self.bat_iterations_label = QLabel("—")
        self.bat_elapsed_label = QLabel("—")
        for label, title_text, detail in [
            (self.bat_initial_label, "FITNESS BAN ĐẦU", "Giá trị nhỏ hơn tốt hơn"),
            (self.bat_best_label, "FITNESS TỐT NHẤT", "0 nghĩa là thỏa mọi ràng buộc"),
            (self.bat_iterations_label, "SỐ VÒNG ĐÃ CHẠY", "Số vòng lặp thực tế"),
            (self.bat_elapsed_label, "THỜI GIAN", "Giây"),
        ]:
            card = QFrame()
            card.setObjectName("metricCard")
            v = QVBoxLayout(card)
            v.setContentsMargins(16, 13, 16, 13)
            t = QLabel(title_text)
            t.setObjectName("metricTitle")
            label.setObjectName("metricValue")
            d = QLabel(detail)
            d.setObjectName("metricDetail")
            v.addWidget(t)
            v.addWidget(label)
            v.addWidget(d)
            metrics.addWidget(card)
        layout.addLayout(metrics)

        chart_card, chart_layout = make_card("Đường hội tụ fitness")
        self.fitness_chart = FitnessChart()
        chart_layout.addWidget(self.fitness_chart)
        layout.addWidget(chart_card, 1)
        self.bat_status_label = QLabel("Chưa có dữ liệu BAT. Chạy Bat Algorithm để tạo biểu đồ.")
        self.bat_status_label.setObjectName("noteBox")
        self.bat_status_label.setWordWrap(True)
        layout.addWidget(self.bat_status_label)
        return page

    @staticmethod
    def _configure_table(table: QTableWidget) -> None:
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setShowGrid(False)
        table.setMinimumHeight(240)

    def _refresh_data_page(self) -> None:
        self.lesson_table.setRowCount(len(LESSONS))
        for row, lesson in enumerate(LESSONS):
            values = [
                lesson["id"], lesson["class_name"], lesson["subject"],
                lesson["teacher"], lesson["room_type"], lesson.get("repeat_key", "—"),
            ]
            for col, value in enumerate(values):
                self.lesson_table.setItem(row, col, QTableWidgetItem(str(value)))
        self.room_table.setRowCount(len(ROOMS))
        for row, (room, room_type) in enumerate(ROOMS.items()):
            self.room_table.setItem(row, 0, QTableWidgetItem(room))
            self.room_table.setItem(row, 1, QTableWidgetItem(room_type))

    def _navigate(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setProperty("active", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

    def _choose_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu kết quả", str(self.output_dir))
        if folder:
            self.output_dir = Path(folder)
            self.folder_label.setText(str(self.output_dir))

    def _open_output_folder(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output_dir.resolve())))

    def _start_run(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        self.run_button.setEnabled(False)
        self.run_button.setText("ĐANG XỬ LÝ...")
        self.status_badge.setText("●  ĐANG CHẠY")
        self.status_badge.setObjectName("statusRunning")
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)
        self._log("=" * 58)
        self._log("Bắt đầu một phiên xếp thời khóa biểu.")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.worker = SchedulerWorker(
            algorithm=self.algorithm_combo.currentData(),
            output_dir=self.output_dir,
            bats=self.bats_spin.value(),
            iterations=self.iterations_spin.value(),
            seed=self.seed_spin.value(),
        )
        self.worker.log.connect(self._log)
        self.worker.completed.connect(self._on_run_completed)
        self.worker.start()

    def _on_run_completed(self, results: dict) -> None:
        self.results = results
        if "bat" in results and "backtracking" not in results:
            index = self.schedule_combo.findData("bat")
            self.schedule_combo.setCurrentIndex(index)

        elif "backtracking" in results and "bat" not in results:
            index = self.schedule_combo.findData("backtracking")
        self.schedule_combo.setCurrentIndex(index)

        self.run_button.setEnabled(True)
        self.run_button.setText("▶   BẮT ĐẦU XẾP LỊCH")
        if "_fatal" in results:
            self.status_badge.setText("●  LỖI DỮ LIỆU")
            self.status_badge.setObjectName("statusError")
            self._log("Lỗi: " + results["_fatal"].get("error", "Không xác định"))
            QMessageBox.critical(self, "Không thể chạy", results["_fatal"].get("error", "Lỗi không xác định"))
        else:
            successful = [key for key, value in results.items() if value.get("ok")]
            failed = [key for key, value in results.items() if not value.get("ok")]
            if failed:
                self.status_badge.setText("●  CÓ CẢNH BÁO")
                self.status_badge.setObjectName("statusWarning")
            else:
                self.status_badge.setText("●  HOÀN TẤT")
                self.status_badge.setObjectName("statusReady")
            for key, result in results.items():
                name = "Backtracking" if key == "backtracking" else "Bat Algorithm"
                if result.get("error"):
                    self._log(f"{name}: LỖI — {result['error']}")
                else:
                    state = "HỢP LỆ" if result.get("ok") else "CHƯA HỢP LỆ"
                    self._log(f"{name}: {state} | thời gian {result.get('elapsed', 0):.6f} giây")
                    if result.get("schedule"):
                        self._log(f"Đã xếp {len(result['schedule'])}/{len(LESSONS)} buổi học.")
                    if result.get("violations"):
                        self._log(f"Số vi phạm: {len(result['violations'])}.")
                    if result.get("output_path"):
                        self._log(f"CSV: {result['output_path']}")
            self.last_run_label.setText(
                f"Lần chạy gần nhất: {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}\n"
                f"Thành công: {len(successful)} thuật toán · Cần kiểm tra: {len(failed)} thuật toán."
            )
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)
        self._refresh_schedule_table()
        self._refresh_bat_page()
        if any(value.get("schedule") for value in results.values() if isinstance(value, dict)):
            self._navigate(1)

    def _refresh_schedule_table(self) -> None:
        if not hasattr(self, "schedule_table"):
            return
        key = self.schedule_combo.currentData()
        result = self.results.get(key, {})
        schedule = result.get("schedule")
        if not schedule:
            self.schedule_table.setRowCount(0)
            if result.get("error"):
                self.schedule_summary.setText("Không tạo được thời khóa biểu: " + result["error"])
            else:
                self.schedule_summary.setText("Chưa có dữ liệu thời khóa biểu cho thuật toán này.")
            return

        lesson_by_id = {lesson["id"]: lesson for lesson in LESSONS}
        rows = []
        day_order = {day: index for index, day in enumerate(DAYS)}
        for lesson_id, (day, period, room) in schedule.items():
            lesson = lesson_by_id.get(lesson_id)
            if lesson:
                rows.append((
                    lesson["class_name"], day_order.get(day, 999), period,
                    [lesson_id, lesson["class_name"], day, period, lesson["subject"], lesson["teacher"], room],
                ))
        rows.sort(key=lambda item: (item[0], item[1], item[2]))
        self.schedule_table.setRowCount(len(rows))
        for row, item in enumerate(rows):
            for col, value in enumerate(item[3]):
                cell = QTableWidgetItem(str(value))
                if col in (0, 1, 2, 3, 6):
                    cell.setTextAlignment(Qt.AlignCenter)
                self.schedule_table.setItem(row, col, cell)
        state = "HỢP LỆ" if result.get("ok") else f"CÓ {len(result.get('violations', []))} VI PHẠM"
        self.schedule_summary.setText(
            f"{state}  ·  {len(rows)}/{len(LESSONS)} buổi học  ·  "
            f"Thời gian: {result.get('elapsed', 0):.6f} giây"
        )

    def _refresh_bat_page(self) -> None:
        result = self.results.get("bat", {})
        if not result:
            return
        if result.get("error"):
            self.bat_status_label.setText("Không thể chạy BAT: " + result["error"])
            return
        history = result.get("history", [])
        self.fitness_chart.set_history(history)
        self.bat_initial_label.setText(str(result.get("initial_fitness", "—")))
        self.bat_best_label.setText(str(result.get("best_fitness", "—")))
        self.bat_iterations_label.setText(str(max(0, len(history) - 1)))
        self.bat_elapsed_label.setText(f"{result.get('elapsed', 0):.4f}")
        state = "Lời giải hợp lệ — không còn vi phạm." if result.get("ok") else (
            f"Lời giải còn {len(result.get('violations', []))} vi phạm. "
            "BAT là thuật toán metaheuristic nên không bảo đảm tìm được nghiệm hợp lệ ở mọi lần chạy."
        )
        self.bat_status_label.setText(state)

    def _export_selected_schedule(self) -> None:
        key = self.schedule_combo.currentData()
        result = self.results.get(key, {})
        schedule = result.get("schedule")
        if not schedule:
            QMessageBox.information(self, "Chưa có dữ liệu", "Hãy chạy thuật toán trước khi xuất thời khóa biểu.")
            return
        default_name = "timetable_backtracking.csv" if key == "backtracking" else "timetable_bat.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "Xuất thời khóa biểu", str(self.output_dir / default_name), "CSV (*.csv)"
        )
        if not path:
            return
        target = Path(path)
        if target.suffix.lower() != ".csv":
            target = target.with_suffix(".csv")
        export_schedule_csv(schedule, target, LESSONS)
        QMessageBox.information(self, "Xuất thành công", f"Đã lưu thời khóa biểu tại:\n{target}")

    def _log(self, message: str) -> None:
        if not hasattr(self, "log_view"):
            return
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_view.append(f"<span style='color:#8794A8'>[{stamp}]</span>  {message}")

    def _apply_style(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { font-family: 'Segoe UI', 'Arial'; font-size: 10pt; color: #203047; }
            QMainWindow { background: #F3F6FA; }
            #sidebar { background: #142B45; }
            #logo { color: #FFFFFF; font-size: 20pt; font-weight: 800; letter-spacing: 1px; }
            #sideCaption { color: #8DA6C1; font-size: 8pt; letter-spacing: 2px; }
            #sideInfo { color: #B7C7D9; font-size: 9pt; padding: 10px 2px; }
            #sideVersion { color: #7188A1; font-size: 8pt; padding-top: 12px; }
            QPushButton[nav="true"] { text-align: left; color: #C4D1DF; background: transparent; border: 0; border-radius: 8px; padding: 12px 13px; font-weight: 600; }
            QPushButton[nav="true"]:hover { background: #203D5D; color: white; }
            QPushButton[nav="true"][active="true"] { background: #2A527B; color: #FFFFFF; }
            #sideAction { background: #203D5D; border: 1px solid #355575; color: #DCE8F4; border-radius: 8px; padding: 10px; }
            #sideAction:hover { background: #2A527B; }
            #pageTitle { color: #152B43; font-size: 22pt; font-weight: 750; }
            #pageSubtitle, #muted { color: #7C8BA0; }
            #sectionTitle { color: #172E49; font-size: 17pt; font-weight: 700; }
            #statusReady, #statusRunning, #statusWarning, #statusError { border-radius: 14px; padding: 8px 13px; font-size: 9pt; font-weight: 700; }
            #statusReady { background: #E2F6EC; color: #168451; }
            #statusRunning { background: #FFF3D6; color: #9A6900; }
            #statusWarning { background: #FFF0DE; color: #A85A12; }
            #statusError { background: #FCE8E8; color: #B42318; }
            #card { background: #FFFFFF; border: 1px solid #E6ECF2; border-radius: 13px; }
            #cardTitle { color: #1A314C; font-size: 11pt; font-weight: 700; }
            #metricCard { background: #FFFFFF; border: 1px solid #E6ECF2; border-radius: 12px; }
            #metricTitle { color: #8291A5; font-size: 8pt; font-weight: 700; letter-spacing: .5px; }
            #metricValue { color: #1B3959; font-size: 21pt; font-weight: 750; }
            #metricDetail { color: #8A98AA; font-size: 8pt; }
            #infoValue { color: #29435F; font-weight: 600; }
            #noteBox { background: #F0F6FC; border: 1px solid #DFEAF5; border-radius: 8px; color: #48627E; padding: 10px 12px; }
            #pathLabel { color: #63758B; font-size: 9pt; }
            QComboBox, QSpinBox { background: #FFFFFF; border: 1px solid #DCE4ED; border-radius: 7px; padding: 8px 10px; min-height: 20px; }
            QComboBox:focus, QSpinBox:focus { border: 1px solid #4389D1; }
            QComboBox::drop-down { border: 0; width: 25px; }
            #primaryButton { background: #236DB5; color: #FFFFFF; border: 0; border-radius: 8px; padding: 10px 16px; font-weight: 700; }
            #primaryButton:hover { background: #185D9F; }
            #primaryButton:disabled { background: #9BB8D5; }
            #secondaryButton { background: #EDF3F9; color: #31516F; border: 1px solid #DCE6F0; border-radius: 8px; padding: 8px 12px; font-weight: 600; }
            #secondaryButton:hover { background: #E2ECF6; }
            #logView { background: #F8FAFC; border: 1px solid #E8EEF4; border-radius: 8px; color: #43556B; font-family: Consolas, monospace; font-size: 9pt; }
            QTableWidget { background: #FFFFFF; alternate-background-color: #F7FAFD; border: 1px solid #E6ECF2; border-radius: 8px; padding: 4px; selection-background-color: #DCEBFA; selection-color: #183B60; }
            QHeaderView::section { background: #F0F4F8; color: #50647B; border: 0; border-bottom: 1px solid #DDE5ED; padding: 10px 7px; font-weight: 700; }
            QTableWidget::item { padding: 7px; border: 0; }
            QScrollBar:vertical { background: #F1F4F8; width: 10px; margin: 0; }
            QScrollBar::handle:vertical { background: #C7D3E0; border-radius: 5px; min-height: 25px; }
        """)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Timetable")
    app.setOrganizationName("AI Timetable Project")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
