
import os
import re
from pathlib import Path


def get_profile_dir(platform: str = "boss") -> Path:
    """获取指定平台的浏览器持久化用户目录。"""

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", platform):
        raise ValueError("无效的平台名称")

    custom_dir = os.getenv("JOBHUNTER_BROWSER_PROFILE_DIR")

    if custom_dir:
        profile_dir = Path(custom_dir).expanduser()
    else:
        profile_dir = (
            Path.home()
            / ".myai-assistant"
            / "browser"
            / platform
        )

    return profile_dir.resolve()


def ensure_profile_dir(platform: str = "boss") -> Path:
    """创建并返回浏览器用户数据目录。"""

    profile_dir = get_profile_dir(platform)
    profile_dir.mkdir(parents=True, exist_ok=True)

    return profile_dir


def get_session_status(platform: str = "boss") -> dict:
    """检查本地浏览器用户数据目录状态。"""

    profile_dir = get_profile_dir(platform)

    return {
        "platform": platform,
        "profile_dir": str(profile_dir),
        "exists": profile_dir.exists(),
        "is_directory": profile_dir.is_dir(),
    }
