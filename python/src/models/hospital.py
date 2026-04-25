"""医联体成员医院数据模型."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .strategy import Strategy, StrategyType, PREDEFINED_STRATEGIES


@dataclass
class Hospital:
    """医联体成员医院.

    Attributes:
        id: 医院唯一标识
        name: 医院名称
        base_payoff: 基准收益（历史平均结算额，单位：万元）
        bed_count: 床位数
        specialty配置: 专科配置列表
        available_strategies: 该医院可用的策略列表
        current_strategy: 当前选择的策略
        historical_payoffs: 历史收益记录
    """

    id: str
    name: str
    base_payoff: float
    bed_count: int = 500
    specialties: List[str] = field(default_factory=list)
    available_strategies: List[Strategy] = field(default_factory=list)
    current_strategy: Optional[Strategy] = field(default=None, repr=False)
    historical_payoffs: List[float] = field(default_factory=list)

    def __post_init__(self):
        # 默认可用策略：全部5种策略
        if not self.available_strategies:
            self.available_strategies = self._default_strategies()

    def _default_strategies(self) -> List[Strategy]:
        """生成该医院的默认策略集."""
        return [
            Strategy.from_type(st, self.id)
            for st in StrategyType
        ]

    def set_strategy(self, strategy_type: StrategyType) -> None:
        """设置医院当前策略."""
        strategy = Strategy.from_type(strategy_type, self.id)
        self.current_strategy = strategy

    def set_strategy_by_id(self, strategy_id: str) -> None:
        """通过策略ID设置当前策略."""
        for s in self.available_strategies:
            if s.id == strategy_id:
                self.current_strategy = s
                return
        raise ValueError(f"Unknown strategy id: {strategy_id}")

    def get_payoff_modifier(self) -> float:
        """获取当前策略的收益修正系数."""
        if self.current_strategy is None:
            return 1.0
        return self.current_strategy.payoff_modifier

    def add_historical_payoff(self, payoff: float) -> None:
        """添加历史收益记录."""
        self.historical_payoffs.append(payoff)

    @property
    def average_payoff(self) -> float:
        """计算历史平均收益."""
        if not self.historical_payoffs:
            return self.base_payoff
        return sum(self.historical_payoffs) / len(self.historical_payoffs)

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "id": self.id,
            "name": self.name,
            "base_payoff": self.base_payoff,
            "bed_count": self.bed_count,
            "specialties": self.specialties,
            "available_strategies": [s.to_dict() for s in self.available_strategies],
            "current_strategy": self.current_strategy.to_dict() if self.current_strategy else None,
            "payoff_modifier": self.get_payoff_modifier(),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Hospital":
        """从字典反序列化."""
        strategies = [
            Strategy(
                id=s["id"],
                name=s["name"],
                strategy_type=StrategyType(s["strategy_type"]),
                description=s.get("description", ""),
            )
            for s in data.get("available_strategies", [])
        ]
        current = None
        if data.get("current_strategy"):
            cs = data["current_strategy"]
            current = Strategy(
                id=cs["id"],
                name=cs["name"],
                strategy_type=StrategyType(cs["strategy_type"]),
                description=cs.get("description", ""),
            )
        return cls(
            id=data["id"],
            name=data["name"],
            base_payoff=data["base_payoff"],
            bed_count=data.get("bed_count", 500),
            specialties=data.get("specialties", []),
            available_strategies=strategies,
            current_strategy=current,
            historical_payoffs=data.get("historical_payoffs", []),
        )

    def __repr__(self) -> str:
        return (
            f"Hospital(id={self.id!r}, name={self.name!r}, "
            f"base_payoff={self.base_payoff}, bed_count={self.bed_count})"
        )
