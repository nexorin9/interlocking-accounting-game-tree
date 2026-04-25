"""医联体结算博弈策略定义."""

from enum import Enum
from dataclasses import dataclass
from typing import Dict


class StrategyType(Enum):
    """策略类型枚举."""

    # 内部结算策略
    TRUTHFUL = "truthful"           # 实记账：按实际服务量结算
    MODERATE_OVER = "moderate_over" # 适度多记账：略微高报服务量
    AGGRESSIVE_OVER = "aggressive_over"  # 激进多记账：大幅高报服务量
    MODERATE_UNDER = "moderate_under"   # 适度少记账：略微低报服务量
    AGGRESSIVE_UNDER = "aggressive_under"  # 激进少记账：大幅低报服务量

    @property
    def label(self) -> str:
        """返回中文标签."""
        labels = {
            StrategyType.TRUTHFUL: "实记账",
            StrategyType.MODERATE_OVER: "适度多记账",
            StrategyType.AGGRESSIVE_OVER: "激进多记账",
            StrategyType.MODERATE_UNDER: "适度少记账",
            StrategyType.AGGRESSIVE_UNDER: "激进少记账",
        }
        return labels[self]

    @property
    def payoff_modifier(self) -> float:
        """收益修正系数（相对基准1.0）.

        - >1.0: 多记账策略，短期内收益更高
        - =1.0: 实记账策略，基准
        - <1.0: 少记账策略，短期收益低但风险低
        """
        modifiers = {
            StrategyType.TRUTHFUL: 1.0,
            StrategyType.MODERATE_OVER: 1.15,
            StrategyType.AGGRESSIVE_OVER: 1.35,
            StrategyType.MODERATE_UNDER: 0.90,
            StrategyType.AGGRESSIVE_UNDER: 0.75,
        }
        return modifiers[self]

    @property
    def description(self) -> str:
        """策略描述."""
        descriptions = {
            StrategyType.TRUTHFUL: "按实际服务量进行内部结算，不多报不漏报",
            StrategyType.MODERATE_OVER: "适度高报服务量（+15%），在监管边缘操作",
            StrategyType.AGGRESSIVE_OVER: "激进高报服务量（+35%），高收益高风险",
            StrategyType.MODERATE_UNDER: "适度低报服务量（-10%），保守策略",
            StrategyType.AGGRESSIVE_UNDER: "激进低报服务量（-25%），最低风险最低收益",
        }
        return descriptions[self]


@dataclass
class Strategy:
    """策略对象."""

    id: str
    name: str
    strategy_type: StrategyType
    description: str = ""

    def __post_init__(self):
        if not self.description:
            self.description = self.strategy_type.description

    @property
    def payoff_modifier(self) -> float:
        """获取收益修正系数."""
        return self.strategy_type.payoff_modifier

    @property
    def label(self) -> str:
        """获取中文标签."""
        return self.strategy_type.label

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "id": self.id,
            "name": self.name,
            "strategy_type": self.strategy_type.value,
            "payoff_modifier": self.payoff_modifier,
            "label": self.label,
            "description": self.description,
        }

    @classmethod
    def from_type(cls, strategy_type: StrategyType, hospital_id: str) -> "Strategy":
        """从策略类型创建策略对象."""
        return cls(
            id=f"{hospital_id}_{strategy_type.value}",
            name=strategy_type.label,
            strategy_type=strategy_type,
            description=strategy_type.description,
        )


# 预定义策略集（用于博弈建模）
PREDEFINED_STRATEGIES = {
    st.value: Strategy.from_type(st, "global")
    for st in StrategyType
}


def get_all_strategy_types() -> list[StrategyType]:
    """获取所有策略类型列表."""
    return list(StrategyType)
