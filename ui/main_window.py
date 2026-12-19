from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QStackedWidget,
    QFrame,
    QMessageBox,
)
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPixmap, QPainter, QColor, QLinearGradient, QIcon

from core import auth
from ui.login_dialog import LoginDialog
from ui.java_page import JavaPage

# Thư mục gốc dự án: DGLauncher/
BASE_DIR = Path(__file__).resolve().parent.parent
BACKGROUND_PATH = BASE_DIR / "assets" / "backgrounds" / "background.png"
LOGO_PATH = BASE_DIR / "assets" / "images" / "logo.png"
ICON_PATH = BASE_DIR / "assets" / "icons" / "app_icon.png"


class BackgroundWidget(QWidget):
    """Widget chính: vẽ ảnh nền (hoặc gradient nếu chưa có ảnh) + lớp phủ tối."""

    def __init__(self, image_path):
        super().__init__()
        self._pixmap = QPixmap(str(image_path))
        self._cache = None
        self._cache_size = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w, h = self.width(), self.height()

        if not self._pixmap.isNull():
            # Chỉ scale lại khi kích thước cửa sổ thay đổi
            if self._cache_size != (w, h):
                self._cache = self._pixmap.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._cache_size = (w, h)
            x = (self._cache.width() - w) // 2
            y = (self._cache.height() - h) // 2
            painter.drawPixmap(0, 0, self._cache, x, y, w, h)
        else:
            gradient = QLinearGradient(0, 0, w, h)
            gradient.setColorAt(0.0, QColor("#0f1424"))
            gradient.setColorAt(1.0, QColor("#1c2a5a"))
            painter.fillRect(self.rect(), gradient)

        # Lớp phủ tối để chữ dễ đọc (chỉnh số 150 để đậm/nhạt: 0-255)
        painter.fillRect(self.rect(), QColor(8, 10, 20, 150))


class MainWindow(QMainWindow):
    SIDEBAR_WIDTH = 230

    def __init__(self):
        super().__init__()

        self.setWindowTitle("DG Launcher")
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.resize(1200, 750)
        self.setMinimumSize(950, 600)

        self.account = auth.load_account()

        self.setup_ui()

    def setup_ui(self):
        central = BackgroundWidget(BACKGROUND_PATH)
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)

        # Thanh menu bên trái
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setMinimumWidth(0)
        sidebar.setMaximumWidth(self.SIDEBAR_WIDTH)
        sidebar.setStyleSheet(
            "#sidebar { background-color: rgba(23, 27, 41, 215); }"
        )

        sidebar_layout = QVBoxLayout(sidebar)

        # Logo: dùng ảnh nếu có, không thì dùng chữ
        logo = QLabel()
        logo.setStyleSheet("background: transparent;")
        logo_pixmap = QPixmap(str(LOGO_PATH))
        if not logo_pixmap.isNull():
            logo.setPixmap(
                logo_pixmap.scaledToWidth(
                    190, Qt.TransformationMode.SmoothTransformation
                )
            )
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        else:
            logo.setText("DG LAUNCHER")
            logo.setStyleSheet(
                "font-size: 25px; font-weight: bold; color: #8295ff;"
                "background: transparent;"
            )
        sidebar_layout.addWidget(logo)

        subtitle = QLabel("MINECRAFT LAUNCHER")
        subtitle.setStyleSheet("color: #777f99; background: transparent;")
        sidebar_layout.addWidget(subtitle)

        sidebar_layout.addSpacing(30)

        self.pages = QStackedWidget()
        self.pages.setStyleSheet("background: transparent;")
        self.buttons = []

        page_data = [
            ("HOME", "Welcome to DG Launcher"),
            ("JAVA EDITION", "Minecraft Java Edition"),
            ("BEDROCK EDITION", "Minecraft Bedrock Edition"),
            ("MOD MANAGER", "Minecraft Mod Manager"),
            ("SETTINGS", "Launcher Settings"),
        ]

        for index, (name, title) in enumerate(page_data):
            button = QPushButton(name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, i=index: self.change_page(i)
            )

            sidebar_layout.addWidget(button)
            self.buttons.append(button)

            if name == "JAVA EDITION":
                page = JavaPage(self)
            else:
                page = QWidget()
                page_layout = QVBoxLayout(page)

                heading = QLabel(title)
                heading.setStyleSheet(
                    "font-size: 30px; font-weight: bold; color: white;"
                    "background: transparent;"
                )

                page_layout.addWidget(heading)
                page_layout.addStretch()

            self.pages.addWidget(page)

        sidebar_layout.addStretch()

        self.login_button = QPushButton()
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.clicked.connect(self.on_login_clicked)
        sidebar_layout.addWidget(self.login_button)
        self.update_account_ui()

        version = QLabel("DG Launcher v0.1")
        version.setStyleSheet("color: #777f99; background: transparent;")
        sidebar_layout.addWidget(version)

        self.sidebar = sidebar

        # Nút ☰ đóng/mở sidebar (nằm ngoài sidebar để luôn bấm được)
        self.toggle_btn = QPushButton("☰")
        self.toggle_btn.setFixedSize(42, 42)
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(32, 37, 56, 200);
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 20px;
            }
            QPushButton:hover { background-color: #4655a0; }
        """)
        self.toggle_btn.clicked.connect(self.toggle_sidebar)

        right_layout = QVBoxLayout()
        right_layout.addWidget(
            self.toggle_btn, alignment=Qt.AlignmentFlag.AlignLeft
        )
        right_layout.addWidget(self.pages, 1)

        main_layout.addWidget(sidebar)
        main_layout.addLayout(right_layout, 1)

        self.change_page(0)

    # ---- Tài khoản ----
    def update_account_ui(self):
        if self.account:
            self.login_button.setText(f"{self.account['name']}  (Đăng xuất)")
            color = "rgba(46, 125, 80, 220)"
        else:
            self.login_button.setText("ĐĂNG NHẬP MICROSOFT")
            color = "rgba(70, 85, 160, 230)"
        self.login_button.setStyleSheet(f"""
            background-color: {color};
            color: white;
            border: none;
            padding: 12px;
            border-radius: 8px;
        """)

    def set_account(self, account):
        self.account = account
        self.update_account_ui()

    def open_login(self):
        """Mở cửa sổ đăng nhập. Trả về True nếu đăng nhập thành công."""
        if not auth.is_configured():
            QMessageBox.information(
                self,
                "Chưa cấu hình",
                "Hãy dán CLIENT_ID của Azure App vào core/config.py "
                "trước khi đăng nhập Microsoft.",
            )
            return False
        dialog = LoginDialog(self)
        if dialog.exec() and dialog.account:
            self.set_account(dialog.account)
            return True
        return False

    def on_login_clicked(self):
        if self.account:
            auth.clear_account()
            self.set_account(None)
        else:
            self.open_login()

    def toggle_sidebar(self):
        start = self.sidebar.width()
        end = 0 if start > 0 else self.SIDEBAR_WIDTH

        self.sidebar_anim = QPropertyAnimation(self.sidebar, b"maximumWidth")
        self.sidebar_anim.setDuration(250)
        self.sidebar_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.sidebar_anim.setStartValue(start)
        self.sidebar_anim.setEndValue(end)
        self.sidebar_anim.start()

    def change_page(self, index):
        self.pages.setCurrentIndex(index)

        for i, button in enumerate(self.buttons):
            if i == index:
                button.setStyleSheet("""
                    background-color: #4655a0;
                    color: white;
                    border: none;
                    padding: 14px;
                    border-radius: 8px;
                    text-align: left;
                """)
            else:
                button.setStyleSheet("""
                    background-color: rgba(32, 37, 56, 200);
                    color: white;
                    border: none;
                    padding: 14px;
                    border-radius: 8px;
                    text-align: left;
                """)