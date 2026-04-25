"""医联体结算博弈状态数据模型."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .hospital import Hospital
from .strategy import Strategy, StrategyType
from .transaction_record import TransactionRecord


@dataclass
class StrategyProfile:
    """策略配置.

    表示每个医院在当前博弈中的策略选择。

    Attributes:
        hospital_id: 医院ID
        strategy: 当前选择的策略
        payoff: 当前收益
    """
    hospital_id: str
    strategy: Strategy
    payoff: float = 0.0

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "hospital_id": self.hospital_id,
            "strategy": self.strategy.to_dict(),
            "payoff": self.payoff,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "StrategyProfile":
        """从字典反序列化."""
        return cls(
            hospital_id=data["hospital_id"],
            strategy=Strategy(
                id=data["strategy"]["id"],
                name=data["strategy"]["name"],
                strategy_type=StrategyType(data["strategy"]["strategy_type"]),
                description=data["strategy"].get("description", ""),
            ),
            payoff=data.get("payoff", 0.0),
        )


@dataclass
class GameState:
    """博弈状态.

    表示医联体结算博弈的完整状态，包括参与者、策略配置和交易记录。

    Attributes:
        id: 博弈实例唯一标识
        name: 博弈名称（如 normal_scenario、gaming_scenario_A）
        hospitals: 参与的医院列表
        transactions: 交易记录列表
        strategy_profile: 每个医院的策略配置
        round_number: 当前轮次
        created_at: 创建时间
        notes: 备注
    """
    id: str
    name: str
    hospitals: List[Hospital] = field(default_factory=list)
    transactions: List[TransactionRecord] = field(default_factory=list)
    strategy_profile: List[StrategyProfile] = field(default_factory=list)
    round_number: int = 1
    created_at: datetime = field(default_factory=datetime.now)
    notes: str = ""

    def add_hospital(self, hospital: Hospital) -> None:
        """添加医院到博弈."""
        self.hospitals.append(hospital)

    def add_transaction(self, transaction: TransactionRecord) -> None:
        """添加交易记录."""
        self.transactions.append(transaction)

    def set_strategy_profile(self, profiles: List[StrategyProfile]) -> None:
        """设置策略配置."""
        self.strategy_profile = profiles

    def get_hospital_by_id(self, hospital_id: str) -> Optional[Hospital]:
        """根据ID获取医院."""
        for h in self.hospitals:
            if h.id == hospital_id:
                return h
        return None

    def get_strategy_profile(self, hospital_id: str) -> Optional[StrategyProfile]:
        """获取医院的策略配置."""
        for sp in self.strategy_profile:
            if sp.hospital_id == hospital_id:
                return sp
        return None

    def get_payoffs(self) -> Dict[str, float]:
        """获取各医院的当前收益字典."""
        return {sp.hospital_id: sp.payoff for sp in self.strategy_profile}

    def get_total_gap(self) -> float:
        """计算所有交易的总缺口."""
        return sum(t.gap for t in self.transactions)

    def get_gap_ratio(self) -> float:
        """计算总缺口比例."""
        total_actual = sum(t.actual_amount for t in self.transactions)
        if total_actual == 0:
            return 0.0
        return self.get_total_gap() / total_actual

    def get_hospital_payoffs(self) -> Dict[str, float]:
        """按医院汇总收益."""
        payoffs: Dict[str, float] = {h.id: 0.0 for h in self.hospitals}
        for t in self.transactions:
            # 作为服务提供方的收益（from_hospital获得收入）
            payoffs[t.from_hospital] += t.recorded_amount
        return payoffs

    def get_transaction_count(self) -> int:
        """获取交易记录数量."""
        return len(self.transactions)

    def get_service_type_distribution(self) -> Dict[str, int]:
        """获取服务类型分布."""
        dist: Dict[str, int] = {}
        for t in self.transactions:
            stype = t.service_type.value
            dist[stype] = dist.get(stype, 0) + 1
        return dist

    def get_hospital_pairs(self) -> List[Tuple[str, str]]:
        """获取所有医院配对."""
        pairs = []
        for t in self.transactions:
            pairs.append((t.from_hospital, t.to_hospital))
        return pairs

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "id": self.id,
            "name": self.name,
            "hospitals": [h.to_dict() for h in self.hospitals],
            "transactions": [t.to_dict() for t in self.transactions],
            "strategy_profile": [sp.to_dict() for sp in self.strategy_profile],
            "round_number": self.round_number,
            "created_at": self.created_at.isoformat(),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "GameState":
        """从字典反序列化."""
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        elif created_at is None:
            created_at = datetime.now()

        return cls(
            id=data["id"],
            name=data["name"],
            hospitals=[Hospital.from_dict(h) for h in data.get("hospitals", [])],
            transactions=[TransactionRecord.from_dict(t) for t in data.get("transactions", [])],
            strategy_profile=[StrategyProfile.from_dict(sp) for sp in data.get("strategy_profile", [])],
            round_number=data.get("round_number", 1),
            created_at=created_at,
            notes=data.get("notes", ""),
        )

    def __repr__(self) -> str:
        return (
            f"GameState(id={self.id!r}, name={self.name!r}, "
            f"hospitals={len(self.hospitals)}, transactions={len(self.transactions)}, "
            f"round={self.round_number})"
        )


@dataclass
class EquilibriumResult:
    """纳什均衡结果.

    Attributes:
        equilibrium_strategies: 均衡策略配置
        expected_payoffs: 各医院期望收益
        equilibrium_type: 均衡类型（pure/mixed）
        convergence_info: 收敛信息
        timestamp: 计算时间
    """
    equilibrium_strategies: List[StrategyProfile]
    expected_payoffs: Dict[str, float]
    equilibrium_type: str = "pure"  # pure or mixed
    convergence_info: Dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "equilibrium_strategies": [sp.to_dict() for sp in self.equilibrium_strategies],
            "expected_payoffs": self.expected_payoffs,
            "equilibrium_type": self.equilibrium_type,
            "convergence_info": self.convergence_info,
            "timestamp": self.timestamp.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "EquilibriumResult":
        """从字典反序列化."""
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
        elif timestamp is None:
            timestamp = datetime.now()

        return cls(
            equilibrium_strategies=[StrategyProfile.from_dict(sp) for sp in data.get("equilibrium_strategies", [])],
            expected_payoffs=data.get("expected_payoffs", {}),
            equilibrium_type=data.get("equilibrium_type", "pure"),
            convergence_info=data.get("convergence_info", {}),
            timestamp=timestamp,
        )
