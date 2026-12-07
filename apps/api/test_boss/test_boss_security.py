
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

        def on_response(response):
            request = response.request

            if request.is_navigation_request():
                print(
                    "[NAV RESPONSE]",
                    response.status,
                    response.url,
                    flush=True,
                )

            elif response.status >= 400:
                print(
                    "[HTTP ERROR]",
                    response.status,
                    response.url,
                    flush=True,
                )

        def on_request_failed(request):
            print(
                "[REQUEST FAILED]",
                request.url,
                request.failure,
                flush=True,
            )

        page.on("response", on_response)
        page.on("requestfailed", on_request_failed)

        try:
            print("========== BOSS 安全响应检查 ==========")

            response = await page.goto(
                "https://www.zhipin.com/",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            print("初始响应状态:", response.status if response else None)
            print("初始 URL:", page.url)
            print("初始标题:", await page.title())

            for second in range(1, 11):
                await asyncio.sleep(1)

                print(
                    "[SECOND]",
                    second,
                    "URL:", page.url,
                    "TITLE:", await page.title(),
                    flush=True,
                )

        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
