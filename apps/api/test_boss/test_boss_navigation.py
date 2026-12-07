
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

        cdp = await context.new_cdp_session(page)

        def print_event(name):
            def handler(data):
                print(
                    "[CDP]",
                    name,
                    data,
                    flush=True,
                )
            return handler

        await cdp.send("Page.enable")

        cdp.on(
            "Page.frameRequestedNavigation",
            print_event("REQUESTED_NAVIGATION"),
        )

        cdp.on(
            "Page.frameScheduledNavigation",
            print_event("SCHEDULED_NAVIGATION"),
        )

        cdp.on(
            "Page.frameNavigated",
            print_event("FRAME_NAVIGATED"),
        )

        page.on(
            "framenavigated",
            lambda frame: print(
                "[PLAYWRIGHT NAV]",
                "MAIN" if frame == page.main_frame else "CHILD",
                frame.url,
                flush=True,
            ),
        )

        page.on(
            "close",
            lambda: print("[PAGE CLOSED]", flush=True),
        )

        page.on(
            "crash",
            lambda: print("[PAGE CRASHED]", flush=True),
        )

        page.on(
            "pageerror",
            lambda error: print(
                "[PAGE ERROR]",
                error,
                flush=True,
            ),
        )

        page.on(
            "console",
            lambda msg: print(
                "[CONSOLE]",
                msg.type,
                msg.text,
                flush=True,
            ) if msg.type == "error" else None,
        )

        try:
            print("========== BOSS 导航原因诊断 ==========", flush=True)

            await page.goto(
                "https://www.zhipin.com/",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            print("初始 URL:", page.url, flush=True)

            for second in range(1, 16):
                await asyncio.sleep(1)

                print(
                    "[SECOND]",
                    second,
                    "URL:",
                    page.url,
                    "TITLE:",
                    await page.title(),
                    flush=True,
                )

        finally:
            await cdp.detach()
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
