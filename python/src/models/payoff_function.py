"""医联体结算博弈收益函数."""

from dataclasses import dataclass
from typing import Dict, List, Optional

from .hospital import Hospital
from .strategy import StrategyType


@dataclass
class PayoffFunction:
    """收益函数类.

    基于内部结算价和实际服务量计算医院在博弈中的收益。
    支持注入博弈策略参数（多记账系数、少记账系数）。

    收益计算逻辑：
    - 实记账：收益 = 实际服务量 × 内部结算价
    - 多记账：收益 = 实际服务量 × 内部结算价 × (1 + bias_factor)
    - 少记账：收益 = 实际服务量 × 内部结算价 × (1 - bias_factor)
    """

    def __init__(self, base_internal_price: float = 100.0):
        """初始化收益函数.

        Args:
            base_internal_price: 基准内部结算单价（单位：万元/服务单位）
        """
        self.base_internal_price = base_internal_price

    def compute_payoff(
        self,
        hospital: Hospital,
        transaction_records: List[Dict],
    ) -> float:
        """计算医院在给定交易记录下的收益。

        Args:
            hospital: 医院对象
            transaction_records: 交易记录列表，每条记录应包含：
                - service_type: 服务类型
                - quantity: 实际服务量
                - recorded_quantity: 记录服务量（用于多记账/少记账）
                - internal_price: 内部结算单价（可选，默认使用基准价）

        Returns:
            float: 计算得到的收益值（单位：万元）
        """
        if not transaction_records:
            return hospital.base_payoff

        total_payoff = 0.0
        payoff_modifier = hospital.get_payoff_modifier()

        for record in transaction_records:
            quantity = record.get("quantity", 0)
            internal_price = record.get("internal_price", self.base_internal_price)

            # 基准收益 = 实际服务量 × 内部结算价
            base_payoff = quantity * internal_price

            # 如果医院设置了策略，根据策略类型调整收益
            if hospital.current_strategy is not None:
                strategy_type = hospital.current_strategy.strategy_type
                recorded_quantity = record.get("recorded_quantity", quantity)

                if strategy_type in (StrategyType.MODERATE_OVER, StrategyType.AGGRESSIVE_OVER):
                    # 多记账策略：使用记录服务量（大于实际）
                    total_payoff += recorded_quantity * internal_price * payoff_modifier
                elif strategy_type in (StrategyType.MODERATE_UNDER, StrategyType.AGGRESSIVE_UNDER):
                    # 少记账策略：使用记录服务量（小于实际）
                    total_payoff += recorded_quantity * internal_price * payoff_modifier
                else:
                    # 实记账策略：按实际服务量
                    total_payoff += base_payoff
            else:
                # 无策略设置时使用实际服务量
                total_payoff += base_payoff

        return total_payoff

    def compute_payoff_from_strategy(
        self,
        hospital: Hospital,
        service_quantity: float,
        strategy_type: StrategyType,
        internal_price: Optional[float] = None,
    ) -> float:
        """根据策略类型直接计算收益（无需交易记录）。

        Args:
            hospital: 医院对象
            service_quantity: 实际服务量
            strategy_type: 策略类型
            internal_price: 内部结算单价（可选）

        Returns:
            float: 计算得到的收益值
        """
        if internal_price is None:
            internal_price = self.base_internal_price

        base_payoff = service_quantity * internal_price
        modifier = strategy_type.payoff_modifier

        return base_payoff * modifier

    def inject_strategy_bias(
        self,
        hospital: Hospital,
        bias_factor: float,
    ) -> Hospital:
        """为医院注入策略偏差。

        根据 bias_factor 的正负和大小，自动选择合适的策略：
        - bias_factor > 0.15: 激进多记账
        - 0 < bias_factor <= 0.15: 适度多记账
        - bias_factor == 0: 实记账
        - -0.15 <= bias_factor < 0: 适度少记账
        - bias_factor < -0.15: 激进少记账

        Args:
            hospital: 医院对象
            bias_factor: 偏差因子（正数=多记账，负数=少记账）

        Returns:
            Hospital: 修改后的医院对象（就地修改）
        """
        if bias_factor >= 0.20:
            hospital.set_strategy(StrategyType.AGGRESSIVE_OVER)
        elif bias_factor > 0.05:
            hospital.set_strategy(StrategyType.MODERATE_OVER)
        elif bias_factor <= -0.20:
            hospital.set_strategy(StrategyType.AGGRESSIVE_UNDER)
        elif bias_factor < -0.05:
            hospital.set_strategy(StrategyType.MODERATE_UNDER)
        else:
            hospital.set_strategy(StrategyType.TRUTHFUL)

        return hospital

    def calculate_settlement_gap(
        self,
        hospital: Hospital,
        actual_quantity: float,
        recorded_quantity: float,
        internal_price: Optional[float] = None,
    ) -> Dict[str, float]:
        """计算结算缺口（实际与记录的差异）。

        Args:
            hospital: 医院对象
            actual_quantity: 实际服务量
            recorded_quantity: 记录服务量
            internal_price: 内部结算单价（可选）

        Returns:
            Dict: 包含以下键的字典：
                - actual_payoff: 实际应结算
                - recorded_payoff: 记录应结算
                - gap: 结算缺口（recorded - actual）
                - gap_ratio: 缺口比例（gap / actual）
        """
        if internal_price is None:
            internal_price = self.base_internal_price

        actual_payoff = actual_quantity * internal_price
        recorded_payoff = recorded_quantity * internal_price
        gap = recorded_payoff - actual_payoff
        gap_ratio = gap / actual_payoff if actual_payoff != 0 else 0.0

        return {
            "actual_payoff": actual_payoff,
            "recorded_payoff": recorded_payoff,
            "gap": gap,
            "gap_ratio": gap_ratio,
        }

    def get_payoff_matrix(
        self,
        hospitals: List[Hospital],
        service_matrix: List[List[float]],
    ) -> List[List[float]]:
        """计算多医院多策略的收益矩阵。

        用于博弈分析，生成每个医院在不同策略组合下的收益。

        Args:
            hospitals: 医院列表
            service_matrix: 服务量矩阵 [hospital_idx][strategy_idx]

        Returns:
            List[List[float]]: 收益矩阵
        """
        payoff_matrix = []

        for i, hospital in enumerate(hospitals):
            hospital_payoffs = []
            for j, strategy_type in enumerate(StrategyType):
                hospital.set_strategy(strategy_type)
                payoff = self.compute_payoff_from_strategy(
                    hospital,
                    service_matrix[i][j] if j < len(service_matrix[i]) else 100.0,
                    strategy_type,
                )
                hospital_payoffs.append(payoff)
            payoff_matrix.append(hospital_payoffs)

        return payoff_matrix

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "base_internal_price": self.base_internal_price,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "PayoffFunction":
        """从字典反序列化."""
        return cls(
            base_internal_price=data.get("base_internal_price", 100.0),
        )
