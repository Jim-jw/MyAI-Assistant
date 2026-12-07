
import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)

        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            locale="zh-CN",
        )

        page = await context.new_page()

        # 监听页面导航
        def on_navigation(frame):
            kind = "MAIN" if frame == page.main_frame else "CHILD"
            print("[NAV]", kind, frame.url, flush=True)

        # 监听失败请求
        def on_failed(request):
            print(
                "[FAILED]",
                request.url,
                request.failure,
                flush=True,
            )

        # 监听浏览器控制台错误
        def on_console(msg):
            if msg.type == "error":
                print("[CONSOLE]", msg.text, flush=True)

        page.on("framenavigated", on_navigation)
        page.on("requestfailed", on_failed)
        page.on("console", on_console)

        try:
            print("========== 开始访问 BOSS 直聘 ==========", flush=True)

            await page.goto(
                "https://www.zhipin.com/",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            print("初始 URL:", page.url, flush=True)
            print("初始标题:", await page.title(), flush=True)

            # 持续监控 20 秒
            for second in range(1, 21):
                await asyncio.sleep(1)

                print(
                    "[秒数]", second,
                    "| URL:", page.url,
                    "| 标题:", await page.title(),
                    "| Frame数量:", len(page.frames),
                    flush=True,
                )

            print("========== 测试结束 ==========", flush=True)

        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

