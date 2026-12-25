"""两项投资研究方法的小型复现。所有数值与代号均为虚构，Python 3.10+，无外部依赖。"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from math import isfinite
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class Supplier:
    name: str
    global_score: float
    local_score: float
    profit: float
    cash_flow: float
    evidence: str
    question: str

    @property
    def gap(self) -> bool:
        """盈利但经营现金净流出，仅提示进一步核实。"""
        return self.profit > 0 and self.cash_flow < 0


# 两列得分是独立设定的示例输入。没有拟合原项目的评分规则。
SUPPLIERS = (
    Supplier("设备甲", 9.2, 5.1, 18, 15,
             "产品已在多地量产，国内客户仍可选择其他供应商。",
             "核对客户复购记录和替换成本。技术优势是否带来了持续的议价能力？"),
    Supplier("设备乙", 6.3, 8.9, 12, -4,
             "全球业务规模较小，但已通过本地关键工序验证，可选供应商较少。",
             "核对设备验收进度、应收账款和存货。客户认证能否转成持续回款？"),
    Supplier("设备丙", 7.7, 7.2, 10, 8,
             "核心机型在多个客户处运行，本地也有可用的替代方案。",
             "比较不同客户的设备利用率，确认业绩是否依赖个别生产线。"),
    Supplier("设备丁", 4.8, 6.4, -2, 1,
             "样机进入试用，量产验证尚未完成。本地供应商数量有限。",
             "核对试用转量产的时间及良率。供应商少能否转化为实际订单？"),
)


def order_by(dimension: str, companies: Sequence[Supplier] = SUPPLIERS) -> list[Supplier]:
    if dimension not in {"global_score", "local_score"}:
        raise ValueError("未知比较维度")
    return sorted(companies, key=lambda c: (-getattr(c, dimension), c.name))


@dataclass(frozen=True)
class Disclosure:
    """同一报告期、同一字段的多次披露。day 按相对观察日计。"""
    day: int
    amount: float | None


def as_of(versions: Sequence[Disclosure], day: int) -> float | None:
    available = [item for item in versions if item.day <= day]
    if not available:
        return None
    latest = max(item.day for item in available)
    values = {item.amount for item in available if item.day == latest}
    if len(values) != 1:
        raise ValueError("同日版本冲突，需人工复核")
    return values.pop()


Series = Sequence[float | None]
# D-4 至 D+4 的模拟指数点位。D 为第 5 个观测值，所有序列按相同日期对齐。
CUT = 4
INDEX = (100, 100.8, 101.6, 101.3, 103, 104, 104.6, 105.3, 106.09)
SECTORS = {
    "行业甲": (100, 103, 102, 106, 110, 109, 107, 108, 104.5),
    "行业乙": (100, 100, 102, 101, 105, 107, 110, 111, 115.5),
    "行业丙": (None, 99, 102, 103, 104, 107, 106, 108, 110),
}
VERSIONS = (Disclosure(-1, 80), Disclosure(2, 55))


def change(series: Series) -> float | None:
    """演示只使用完整区间，缺失或非正点位不作零收益处理。"""
    if len(series) < 2 or any(p is None or not isfinite(p) or p <= 0 for p in series):
        return None
    return 100 * (series[-1] / series[0] - 1)


def snapshot(history: dict[str, Series], benchmark: Series) -> list[dict]:
    """此函数只接收当时可见的序列，返回相对基准的百分点差。"""
    base = change(benchmark)
    if base is None:
        raise ValueError("基准区间不完整")
    rows = []
    for name, values in history.items():
        if len(values) != len(benchmark):
            raise ValueError("行业和基准的观测日未对齐")
        growth = change(values)
        spread = None if growth is None else round(growth - base, 6)
        rows.append({"name": name, "spread": spread})
    return sorted(rows, key=lambda r: (
        r["spread"] is None, -(r["spread"] or 0), r["name"]))


def replay(sectors: dict[str, Series], benchmark: Series, cut: int) -> dict:
    """先固定观察日排序，随后独立计算后续表现。数据缺失的行业不参与比较。"""
    if not 1 <= cut < len(benchmark) - 1:
        raise ValueError("观察日前后均需有数据")
    if any(len(s) != len(benchmark) for s in sectors.values()):
        raise ValueError("完整序列的长度不一致")
    history = {k: s[:cut + 1] for k, s in sectors.items()}
    frozen = snapshot(history, benchmark[:cut + 1])
    after = {}
    for item in frozen:
        name = item["name"]
        growth = change(sectors[name][cut:])
        after[name] = (None if item["spread"] is None or growth is None
                       else round(growth, 6))
    base = change(benchmark[cut:])
    return {"ranking": frozen, "after": after,
            "baseline_after": None if base is None else round(base, 6)}


def example() -> dict:
    return {
        "suppliers": [dict(asdict(c), gap=c.gap) for c in SUPPLIERS],
        "order": {d: [c.name for c in order_by(d)] for d in ("global_score", "local_score")},
        "cut": CUT, "index": INDEX, "sectors": SECTORS,
        "replay": replay(SECTORS, INDEX, CUT),
        "disclosure": {"then": as_of(VERSIONS, 0), "later": as_of(VERSIONS, 2)},
    }


def embed(page: str) -> str:
    """只替换离线页面的内嵌示例数据，可直接通过 file 协议打开。"""
    marker = '<script id="sample" type="application/json">'
    before, sep, tail = page.partition(marker)
    _, end, after = tail.partition("</script>")
    if not (sep and end):
        raise ValueError("找不到示例数据区")
    payload = json.dumps(example(), ensure_ascii=False, indent=2).replace("<", r"\u003c")
    return before + sep + "\n" + payload + "\n" + end + after


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--update", action="store_true", help="更新离线页面的示例数据")
    group.add_argument("--check", action="store_true", help="检查页面和计算结果是否一致")
    args = parser.parse_args()
    if args.update or args.check:
        target = Path(__file__).with_name("index.html")
        current = target.read_text(encoding="utf-8")
        updated = embed(current)
        if args.update:
            target.write_text(updated, encoding="utf-8", newline="\n")
        elif current != updated:
            raise SystemExit("数据不一致，请先执行 python research.py --update")
        print("离线页面与 Python 示例一致")
        return
    print(json.dumps(example(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
