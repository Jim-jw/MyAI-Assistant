
import asyncio

from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="chrome",
            headless=False,
        )

        page = await browser.new_page(
            viewport={"width": 1440, "height": 900},
            locale="zh-CN",
        )

            
        def on_console(msg):
            print(
                "[CONSOLE]",
                msg.type,
                msg.text[:1000],
                "LOCATION:",
                msg.location,
                flush=True,
            )


        page.on("console", on_console)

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
                str(error),
                flush=True,
            ),
        )

        page.on(
            "framenavigated",
            lambda frame: print(
                "[NAV]",
                "MAIN" if frame == page.main_frame else "CHILD",
                frame.url,
                flush=True,
            ),
        )

        try:

            await page.add_init_script("""
            (() => {
                const originalBack = history.back;
                history.back = function() {
                    console.log("[TRACE] history.back called", new Error().stack);
                    return originalBack.apply(this, arguments);
                };

                const originalGo = history.go;
                history.go = function() {
                    console.log("[TRACE] history.go called", arguments[0], new Error().stack);
                    return originalGo.apply(this, arguments);
                };

                const originalClose = window.close;
                window.close = function() {
                    console.log("[TRACE] window.close called", new Error().stack);
                    return originalClose.apply(this, arguments);
                };
            })();
            """)

            response = await page.goto(
                "https://www.zhipin.com/shanghai/?ka=header-home",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            print(
                "[INITIAL]",
                response.status if response else None,
                page.url,
                flush=True,
            )

            for second in range(1, 8):
                await asyncio.sleep(1)

                try:
                    info = await page.evaluate(
                        """() => ({
                            url: location.href,
                            title: document.title,
                            historyLength: history.length,
                            referrer: document.referrer
                        })"""
                    )
                    print(
                        "[STATE]",
                        second,
                        info,
                        flush=True,
                    )
                except Exception as error:
                    print(
                        "[EVALUATE ERROR]",
                        repr(error),
                        flush=True,
                    )

        finally:
            await browser.close()


asyncio.run(main())
