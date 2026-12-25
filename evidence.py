"""演示如何整理两份反方意见。全部材料与意见由人工设定，不调用模型。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class Source:
    origin: str  # 上游出处编号，转载与原件共用一个编号
    note: str


@dataclass(frozen=True)
class Review:
    channel: str
    reference: str
    challenge: str


# 演示只需三段虚构材料，无真实证券或财务记录。
PACK = {
    "A": Source("试用记录", "设备乙已在一家客户的关键工序上通过试用。"),
    "B": Source("试用记录", "行业通讯转述材料 A，称客户验证取得进展。"),
    "C": Source("财务摘要", "当期净利润 12 个单位，经营现金净流出 4 个单位。"),
}

REVIEWS = (
    Review("甲", "A", "一家客户的试用能否代表批量采购？"),
    Review("乙", "B", "这条报道能否单独证明已开始稳定供货？"),
    Review("乙", "C", "现有回款是否足以支持扩大交付？"),
)


def review_packet(sources: dict[str, Source], reviews: Sequence[Review]) -> dict:
    """按上游出处归并反对意见，保留每条分歧。无法定位的引用单列。

    出处编号由人提前核对，不做文本相似度猜测。
    结果是复核清单，不能衡量来源的真实性或观点的可信度。
    """
    groups: dict[str, list[Review]] = {}
    pending: list[Review] = []
    for entry in reviews:
        source = sources.get(entry.reference)
        if not source or not source.origin.strip():
            pending.append(entry)
            continue
        groups.setdefault(source.origin, []).append(entry)
    return {"groups": groups, "pending": pending}


def main() -> None:
    result = review_packet(PACK, REVIEWS)
    print("模拟材料与模拟意见，未调用模型。")
    print(f"{len(REVIEWS)} 条意见，{len(result['groups'])} 个不同出处。")
    for origin, items in result["groups"].items():
        print(f"\n{origin}")
        for item in items:
            print(f"  [{item.channel} / 材料 {item.reference}] {item.challenge}")
    print(f"\n找不到出处的意见共 {len(result['pending'])} 条。")


if __name__ == "__main__":
    main()
