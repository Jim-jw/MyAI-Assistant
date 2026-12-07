
import asyncio
from playwright.async_api import async_playwright


URL = (
    "https://static.zhipin.com/"
    "zhipin-geek-seo/v5502/web/geek/js/main.js"
)


async def main():
    async with async_playwright() as p:
        request = await p.request.new_context()

        response = await request.get(URL)
        print("HTTP:", response.status)

        source = await response.text()
        print("JS length:", len(source))

        positions = [672427, 672505, 674397, 677438]

        for position in positions:
            start = max(0, position - 1000)
            end = min(len(source), position + 1500)

            print("\n" + "=" * 70)
            print("POSITION:", position)
            print(source[start:end])

        # 新增：查找 Rm() 函数
        pos = source.find("function Rm")

        print("\n" + "=" * 70)
        print("Rm POSITION:", pos)

        if pos != -1:
            print(source[pos:pos + 12000])
        else:
            print("没有找到 function Rm")

                # 提取 Rm() 函数完整源码
        rm_position = source.find("function Rm()")

        print("\n" + "=" * 70)
        print("Rm POSITION:", rm_position)

        if rm_position != -1:
            start = max(0, rm_position - 500)
            end = min(len(source), rm_position + 5000)

            print(source[start:end])
        else:
            print("没有找到 function Rm()")

                # 查找 Bm() 的所有调用位置
        print("\n========== Bm 调用位置 ==========")

        import re

        for match in re.finditer(r"\bBm\s*\(", source):
            pos = match.start()
            print("\nPOSITION:", pos)
            print(source[max(0, pos - 300):pos + 500])

        await request.dispose()


asyncio.run(main())
