from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QCheckBox,
    QSpinBox,
    QPushButton,
    QProgressBar,
    QMessageBox,
)
from PySide6.QtCore import Qt, QThread, Signal

from core import auth, java_manager


class VersionLoader(QThread):
    """Tải danh sách phiên bản từ Mojang (chạy nền để không đơ giao diện)."""

    loaded = Signal(list)
    failed = Signal(str)

    def run(self):
        try:
            self.loaded.emit(java_manager.get_versions())
        except Exception as error:
            self.failed.emit(str(error))


class PlayWorker(QThread):
    """Làm mới đăng nhập, cài game nếu cần, rồi khởi động Minecraft."""

    status = Signal(str)
    progress = Signal(int)
    max_changed = Signal(int)
    account_updated = Signal(dict)
    launched = Signal()
    failed = Signal(str)

    def __init__(self, version_id, account, ram_gb):
        super().__init__()
        self.version_id = version_id
        self.account = account
        self.ram_gb = ram_gb

    def run(self):
        try:
            self.status.emit("Đang kiểm tra đăng nhập...")
            fresh = auth.refresh(self.account)
            if fresh is None:
                self.failed.emit(
                    "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại."
                )
                return
            auth.save_account(fresh)
            self.account_updated.emit(fresh)

            if not java_manager.is_installed(self.version_id):
                callback = {
                    "setStatus": lambda text: self.status.emit(text),
                    "setProgress": lambda value: self.progress.emit(value),
                    "setMax": lambda value: self.max_changed.emit(value),
                }
                java_manager.install(self.version_id, callback)

            self.status.emit("Đang khởi động game...")
            command = java_manager.build_command(
                self.version_id, fresh, self.ram_gb
            )
            java_manager.launch(command)
            self.launched.emit()
        except Exception as error:
            self.failed.emit(str(error))


class JavaPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main = main_window
        self.versions = []
        self.worker = None

        layout = QVBoxLayout(self)

        heading = QLabel("Minecraft Java Edition")
        heading.setStyleSheet(
            "font-size: 30px; font-weight: bold; color: white;"
            "background: transparent;"
        )
        layout.addWidget(heading)
        layout.addSpacing(20)

        label_style = "color: #cfd6ff; background: transparent;"
        field_style = """
            QComboBox, QSpinBox {
                background-color: rgba(32, 37, 56, 220);
                color: white;
                border: 1px solid #4655a0;
                border-radius: 6px;
                padding: 6px;
            }
            QComboBox QAbstractItemView {
                background-color: #202538;
                color: white;
                selection-background-color: #4655a0;
            }
        """

        # Chọn phiên bản
        version_label = QLabel("Phiên bản")
        version_label.setStyleSheet(label_style)
        layout.addWidget(version_label)

        row = QHBoxLayout()
        self.version_box = QComboBox()
        self.version_box.setStyleSheet(field_style)
        self.version_box.setMinimumWidth(240)
        self.version_box.addItem("Đang tải danh sách...")
        row.addWidget(self.version_box)

        self.show_all = QCheckBox("Hiện cả snapshot và bản cũ")
        self.show_all.setStyleSheet(label_style)
        self.show_all.toggled.connect(self.fill_versions)
        row.addWidget(self.show_all)
        row.addStretch()
        layout.addLayout(row)

        layout.addSpacing(12)

        # RAM
        ram_label = QLabel("RAM cấp cho game (GB)")
        ram_label.setStyleSheet(label_style)
        layout.addWidget(ram_label)

        self.ram = QSpinBox()
        self.ram.setRange(1, 32)
        self.ram.setValue(4)
        self.ram.setFixedWidth(100)
        self.ram.setStyleSheet(field_style)
        layout.addWidget(self.ram)

        layout.addSpacing(20)

        # Nút chơi
        self.play_button = QPushButton("PLAY")
        self.play_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_button.setFixedHeight(54)
        self.play_button.setFixedWidth(240)
        self.play_button.setStyleSheet("""
            QPushButton {
                background-color: #4655a0;
                color: white;
                font-size: 20px;
                font-weight: bold;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover { background-color: #5a6bd0; }
            QPushButton:disabled { background-color: #333a5c; color: #8a90b0; }
        """)
        self.play_button.clicked.connect(self.on_play)
        layout.addWidget(self.play_button)

        layout.addSpacing(12)

        self.status = QLabel("")
        self.status.setStyleSheet(label_style)
        layout.addWidget(self.status)

        self.bar = QProgressBar()
        self.bar.setVisible(False)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(10)
        self.bar.setStyleSheet("""
            QProgressBar { background-color: #202538; border-radius: 5px; }
            QProgressBar::chunk { background-color: #8295ff; border-radius: 5px; }
        """)
        layout.addWidget(self.bar)

        layout.addStretch()

        self.loader = VersionLoader()
        self.loader.loaded.connect(self.on_versions_loaded)
        self.loader.failed.connect(self.on_versions_failed)
        self.loader.start()

    # ---- Danh sách phiên bản ----
    def on_versions_loaded(self, versions):
        self.versions = versions
        self.fill_versions()

    def on_versions_failed(self, error):
        self.version_box.clear()
        self.version_box.addItem("Không tải được danh sách")
        self.status.setText(f"Lỗi mạng: {error}")

    def fill_versions(self):
        if not self.versions:
            return
        show_all = self.show_all.isChecked()
        self.version_box.clear()
        for item in self.versions:
            if show_all or item["type"] == "release":
                self.version_box.addItem(item["id"])

    # ---- Bấm PLAY ----
    def on_play(self):
        if not self.versions:
            QMessageBox.information(
                self, "Chờ chút", "Danh sách phiên bản chưa tải xong."
            )
            return

        if self.main.account is None:
            if not self.main.open_login():
                return

        self.play_button.setEnabled(False)
        self.bar.setVisible(True)
        self.bar.setValue(0)
        self.bar.setMaximum(0)  # chạy kiểu "đang chờ" cho tới khi biết tổng

        self.worker = PlayWorker(
            self.version_box.currentText(), self.main.account, self.ram.value()
        )
        self.worker.status.connect(self.status.setText)
        self.worker.max_changed.connect(self.bar.setMaximum)
        self.worker.progress.connect(self.bar.setValue)
        self.worker.account_updated.connect(self.main.set_account)
        self.worker.launched.connect(self.on_launched)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def on_launched(self):
        self.status.setText("Game đã khởi động. Chúc bạn chơi vui!")
        self.finish_play()

    def on_failed(self, error):
        self.status.setText("")
        QMessageBox.warning(self, "Không chạy được game", error)
        self.finish_play()

    def finish_play(self):
        self.bar.setVisible(False)
        self.play_button.setEnabled(True)