import json

import minecraft_launcher_lib as mll

from core.config import CLIENT_ID, REDIRECT_URL, DATA_DIR, ACCOUNT_FILE

PLACEHOLDER = "DIEN_CLIENT_ID_AZURE_VAO_DAY"


def is_configured():
    """Đã điền CLIENT_ID thật trong core/config.py chưa."""
    return CLIENT_ID.strip() not in ("", PLACEHOLDER)


def start_login():
    """Trả về (url_dang_nhap, state, code_verifier)."""
    return mll.microsoft_account.get_secure_login_data(CLIENT_ID, REDIRECT_URL)


def finish_login(redirect_url, state, code_verifier):
    """Đổi URL redirect (có mã code) thành tài khoản Minecraft."""
    auth_code = mll.microsoft_account.parse_auth_code_url(redirect_url, state)
    data = mll.microsoft_account.complete_login(
        CLIENT_ID, None, REDIRECT_URL, auth_code, code_verifier
    )
    return _clean(data)


def refresh(account):
    """Làm mới token. Trả về tài khoản mới, hoặc None nếu phải đăng nhập lại."""
    try:
        data = mll.microsoft_account.complete_refresh(
            CLIENT_ID, None, REDIRECT_URL, account["refresh_token"]
        )
    except Exception:
        return None
    return _clean(data)


def _clean(data):
    return {
        "id": data["id"],
        "name": data["name"],
        "access_token": data["access_token"],
        "refresh_token": data["refresh_token"],
    }


def save_account(account):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ACCOUNT_FILE.write_text(json.dumps(account), encoding="utf-8")


def load_account():
    try:
        return json.loads(ACCOUNT_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def clear_account():
    try:
        ACCOUNT_FILE.unlink()
    except FileNotFoundError:
        pass