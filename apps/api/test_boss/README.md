# BOSS 直聘浏览器诊断工具

本目录用于复现和排查 Playwright 访问 BOSS 直聘页面时出现的导航异常、页面稳定性问题及浏览器环境检测现象。

## 环境要求

- macOS
- Python 3.9+
- Playwright
- 已安装 Playwright 对应的浏览器

在项目根目录激活虚拟环境后，进入 API 目录：

```bash
cd ~/Projects/MyAI-Assistant
source .venv/bin/activate
cd apps/api