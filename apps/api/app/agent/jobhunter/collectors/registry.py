
from typing import Dict, Type

from app.agent.jobhunter.collectors.base import BaseCollector


class CollectorRegistry:
    """招聘平台采集器注册中心。"""

    _collectors: Dict[str, Type[BaseCollector]] = {}

    @classmethod
    def register(
        cls,
        collector_class: Type[BaseCollector]
    ):
        """注册采集器。"""

        platform = collector_class.platform

        if not platform:
            raise ValueError("采集器 platform 不能为空")

        if platform in cls._collectors:
            raise ValueError(
                "采集器已注册: {}".format(platform)
            )

        cls._collectors[platform] = collector_class

        return collector_class

    @classmethod
    def get(cls, platform: str):
        """根据平台名称获取采集器。"""

        collector_class = cls._collectors.get(platform)

        if collector_class is None:
            raise ValueError(
                "未找到采集器: {}".format(platform)
            )

        return collector_class

    @classmethod
    def create(cls, platform: str) -> BaseCollector:
        """创建采集器实例。"""

        collector_class = cls.get(platform)

        return collector_class()

    @classmethod
    def list_platforms(cls):
        """获取所有已注册平台。"""

        return list(cls._collectors.keys())
