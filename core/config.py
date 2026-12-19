from pathlib import Path

APP_NAME = "DG Launcher"

# ---- Đăng nhập Microsoft (Azure App) ----
# Dán Application (client) ID của app Azure bạn tạo vào đây.
CLIENT_ID = "71e6212c-57bd-451f-97a2-4f9356d5bb3a"
# Phải trùng với Redirect URI đã khai báo trong Azure
REDIRECT_URL = "http://localhost"

# ---- Thư mục dữ liệu của launcher ----
DATA_DIR = Path.home() / ".dglauncher"
GAME_DIR = DATA_DIR / "minecraft"
ACCOUNT_FILE = DATA_DIR / "account.json"