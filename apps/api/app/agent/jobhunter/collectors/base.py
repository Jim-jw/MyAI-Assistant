
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import inspect


class BaseCollector(ABC):
    """招聘平台岗位采集器基类。"""

    platform: str = ""

    def __init__(self):
        if not self.platform:
            raise ValueError("采集器必须定义 platform")

    @abstractmethod
    async def initialize(self) -> None:
        """初始化采集器资源。"""
        raise NotImplementedError

    @abstractmethod
    async def search(
        self,
        keyword: str,
        city: str = "",
        page: int = 1,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """根据搜索条件获取岗位原始数据。"""
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """释放采集器资源。"""
        raise NotImplementedError

    
    async def collect(
        self,
        keyword: str,
        city: str = "",
        max_pages: int = 1,
        progress_callback=None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        执行多页岗位采集。

        返回原始岗位数据，不负责数据库保存。
        支持通过 progress_callback 报告分页进度。
        """

        if not keyword or not keyword.strip():
            raise ValueError("搜索关键词不能为空")

        if max_pages < 1:
            raise ValueError("max_pages 必须大于等于 1")

        results = []

        await self.initialize()

        try:
            for page in range(1, max_pages + 1):
                jobs = await self.search(
                    keyword=keyword,
                    city=city,
                    page=page,
                    **kwargs
                )

                if jobs:
                    results.extend(jobs)

                if progress_callback:
                    callback_result = progress_callback(
                        page,
                        max_pages,
                        len(results),
                    )

                    if inspect.isawaitable(callback_result):
                        await callback_result

                if not jobs:
                    break
                
        finally:
            await self.close()

        return results
