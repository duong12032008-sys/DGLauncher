from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QMessageBox,
    QApplication,
)
from PySide6.QtCore import QUrl, Signal, Qt
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView

from core import auth
from core.config import REDIRECT_URL


class LoginPage(QWebEnginePage):
    """Trang web chặn việc chuyển hướng về REDIRECT_URL để lấy mã đăng nhập."""

    redirected = Signal(QUrl)

    def __init__(self, redirect_host, parent=None):
        super().__init__(parent)
        self._redirect_host = redirect_host

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        if is_main_frame and url.host() == self._redirect_host:
            # Không cho tải trang localhost (vì không có gì ở đó), chỉ lấy URL
            self.redirected.emit(url)
            return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)


class LoginDialog(QDialog):
    """Cửa sổ đăng nhập Microsoft. Thành công thì self.account có dữ liệu."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Đăng nhập Microsoft")
        self.resize(520, 680)

        self.account = None

        layout = QVBoxLayout(self)
        self.status = QLabel("Đang tải trang đăng nhập...")
        self.web = QWebEngineView()
        layout.addWidget(self.status)
        layout.addWidget(self.web, 1)

        url, self._state, self._verifier = auth.start_login()

        self.page = LoginPage(QUrl(REDIRECT_URL).host(), self)
        self.page.redirected.connect(
            self._on_redirect, Qt.ConnectionType.QueuedConnection
        )
        self.web.setPage(self.page)
        self.web.loadFinished.connect(
            lambda ok: self.status.setText(
                "Đăng nhập tài khoản Microsoft có Minecraft Java Edition"
            )
        )
        self.web.load(QUrl(url))

    def _on_redirect(self, url):
        text = url.toString()

        if "code=" not in text:
            QMessageBox.warning(
                self,
                "Đăng nhập thất bại",
                "Microsoft không trả về mã đăng nhập (có thể bạn đã từ chối).",
            )
            self.reject()
            return

        self.web.setVisible(False)
        self.status.setText("Đang hoàn tất đăng nhập...")
        QApplication.processEvents()

        try:
            self.account = auth.finish_login(text, self._state, self._verifier)
        except Exception as error:
            QMessageBox.warning(
                self,
                "Đăng nhập thất bại",
                "Không đăng nhập được.\n\n"
                "Kiểm tra tài khoản có Minecraft Java Edition và Azure App "
                f"đã được Microsoft duyệt dùng Minecraft API chưa.\n\nChi tiết: {error}",
            )
            self.reject()
            return

        auth.save_account(self.account)
        self.accept()