import os
import subprocess

import minecraft_launcher_lib as mll

from core.config import GAME_DIR


def game_dir():
    GAME_DIR.mkdir(parents=True, exist_ok=True)
    return str(GAME_DIR)


def get_versions():
    """Danh sách phiên bản từ Mojang: [{'id': '1.21', 'type': 'release', ...}]"""
    return mll.utils.get_version_list()


def is_installed(version_id):
    installed = {v["id"] for v in mll.utils.get_installed_versions(game_dir())}
    return version_id in installed


def install(version_id, callback=None):
    """Tải game, thư viện, assets (và Java phù hợp) cho phiên bản này."""
    mll.install.install_minecraft_version(version_id, game_dir(), callback=callback)


def build_command(version_id, account, ram_gb=4):
    options = {
        "username": account["name"],
        "uuid": account["id"],
        "token": account["access_token"],
        "jvmArguments": [f"-Xmx{ram_gb}G", f"-Xms{min(2, ram_gb)}G"],
    }
    return mll.command.get_minecraft_command(version_id, game_dir(), options)


def launch(command):
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    return subprocess.Popen(command, cwd=game_dir(), creationflags=flags)