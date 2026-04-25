"""医联体内部交易记录生成器."""

import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from src.models.hospital import Hospital
from src.models.transaction_record import TransactionRecord, ServiceType
from src.models.strategy import StrategyType


class TransactionGenerator:
    """医联体内部交易记录生成器.

    生成医联体成员医院之间的服务记录（代做检验、代做影像、
    手术协作、药品调拨、床位共享），支持注入博弈策略参数
    （多记账系数范围）。

    Attributes:
        seed: 随机种子，用于可重现的测试数据
    """

    # 各服务类型的内部结算单价范围（万元）
    INTERNAL_PRICE_RANGES: Dict[ServiceType, Tuple[float, float]] = {
        ServiceType.LAB: (0.05, 0.50),          # 检验：500-5000元/次
        ServiceType.IMAGING: (0.20, 1.50),       # 影像：2000-15000元/次
        ServiceType.SURGERY: (1.00, 5.00),       # 手术：1万-5万/台
        ServiceType.PHARMACY: (0.10, 0.80),      # 药品：1000-8000元/批
        ServiceType.BED_SHARING: (0.05, 0.30),   # 床位：500-3000元/天
        ServiceType.CONSULTATION: (0.10, 0.50),  # 会诊：1000-5000元/次
    }

    # 各服务类型的数量范围（每次交易的单位数）
    QUANTITY_RANGES: Dict[ServiceType, Tuple[int, int]] = {
        ServiceType.LAB: (5, 50),            # 5-50人次/批次
        ServiceType.IMAGING: (1, 10),        # 1-10人次/批次
        ServiceType.SURGERY: (1, 3),         # 1-3台/批次
        ServiceType.PHARMACY: (10, 100),     # 10-100单位/批
        ServiceType.BED_SHARING: (1, 15),    # 1-15床位天
        ServiceType.CONSULTATION: (1, 5),    # 1-5人次/批次
    }

    def __init__(self, seed: int = 42):
        """初始化生成器.

        Args:
            seed: 随机种子，用于可重现的测试数据
        """
        self.seed = seed
        self.rng = random.Random(seed)

    def service_type_distribution(self) -> Dict[ServiceType, float]:
        """获取服务类型分布权重.

        Returns:
            服务类型到权重的映射，权重之和为1
        """
        return ServiceType.distribution_weights()

    def _select_service_type(self) -> ServiceType:
        """根据权重分布随机选择服务类型."""
        weights = self.service_type_distribution()
        types = list(weights.keys())
        probabilities = list(weights.values())
        return self.rng.choices(types, weights=probabilities, k=1)[0]

    def _select_hospital_pair(
        self,
        hospitals: List[Hospital],
        exclude_self: bool = True
    ) -> Tuple[Hospital, Hospital]:
        """随机选择一对医院（服务提供方和请求方）.

        Args:
            hospitals: 医院列表
            exclude_self: 是否排除自我服务（from != to）

        Returns:
            (服务提供方, 服务请求方) 医院对
        """
        if exclude_self:
            # 排除自我服务，确保有至少2家医院
            if len(hospitals) < 2:
                raise ValueError("需要至少2家医院才能生成跨机构交易")
            # 随机选两个不同的医院
            pair = self.rng.sample(hospitals, 2)
            return pair[0], pair[1]
        else:
            hospital = self.rng.choice(hospitals)
            return hospital, hospital

    def _generate_base_transaction(
        self,
        hospitals: List[Hospital],
        base_time: datetime
    ) -> TransactionRecord:
        """生成一条基础交易记录（无博弈注入）.

        Args:
            hospitals: 医院列表
            base_time: 基准时间

        Returns:
            TransactionRecord 对象
        """
        from_hospital, to_hospital = self._select_hospital_pair(hospitals)
        service_type = self._select_service_type()

        # 获取价格和数量范围
        price_range = self.INTERNAL_PRICE_RANGES[service_type]
        qty_range = self.QUANTITY_RANGES[service_type]

        # 随机生成内部结算单价和数量
        internal_price = self.rng.uniform(*price_range)
        quantity = float(self.rng.randint(*qty_range))

        # 实际金额 = 数量 × 单价
        actual_amount = quantity * internal_price

        # 记录金额初始等于实际金额（后续可注入博弈）
        recorded_quantity = quantity
        recorded_amount = actual_amount
        gap = 0.0

        # 生成唯一ID（使用确定性方式，基于随机种子）
        uuid_part = ''.join(self.rng.choice('0123456789ABCDEF') for _ in range(12))
        record_id = f"TXN_{uuid_part}"

        # 随机偏移时间（0-7天内的任意时刻）
        time_offset = timedelta(
            hours=self.rng.randint(0, 23),
            minutes=self.rng.randint(0, 59),
            seconds=self.rng.randint(0, 59)
        )
        timestamp = base_time + time_offset

        return TransactionRecord(
            id=record_id,
            from_hospital=from_hospital.id,
            to_hospital=to_hospital.id,
            service_type=service_type,
            quantity=quantity,
            recorded_quantity=recorded_quantity,
            internal_price=round(internal_price, 4),
            actual_amount=round(actual_amount, 4),
            recorded_amount=round(recorded_amount, 4),
            gap=round(gap, 4),
            timestamp=timestamp,
            notes="",
        )

    def generate_transactions(
        self,
        hospitals: List[Hospital],
        n_records: int,
        strategy_bias: Optional[Dict[str, StrategyType]] = None,
    ) -> List[TransactionRecord]:
        """生成医联体内部交易记录列表.

        Args:
            hospitals: 医院列表（至少2家）
            n_records: 要生成的交易记录数量
            strategy_bias: 可选，各医院的策略偏好
                - key: 医院ID
                - value: StrategyType（多记账/少记账策略）
                若不提供，则全部使用实记账策略

        Returns:
            TransactionRecord 列表
        """
        if len(hospitals) < 2:
            raise ValueError("需要至少2家医院才能生成交易记录")

        # 基准时间：最近30天
        base_time = datetime.now() - timedelta(days=30)

        transactions = []

        # 构建医院ID到策略的映射
        hospital_strategies = {}
        for h in hospitals:
            if strategy_bias and h.id in strategy_bias:
                hospital_strategies[h.id] = strategy_bias[h.id]
            else:
                hospital_strategies[h.id] = StrategyType.TRUTHFUL

        for i in range(n_records):
            # 生成基础交易
            txn = self._generate_base_transaction(hospitals, base_time)

            # 根据服务提供方的策略注入博弈行为
            provider_strategy = hospital_strategies.get(txn.from_hospital)
            if provider_strategy and provider_strategy != StrategyType.TRUTHFUL:
                txn = self._apply_strategy_to_transaction(txn, provider_strategy)

            transactions.append(txn)

        return transactions

    def _apply_strategy_to_transaction(
        self,
        txn: TransactionRecord,
        strategy: StrategyType
    ) -> TransactionRecord:
        """将策略注入到交易记录中.

        Args:
            txn: 原始交易记录
            strategy: 策略类型

        Returns:
            修改后的交易记录（注入博弈行为）
        """
        # 计算收益修正系数
        modifier = strategy.payoff_modifier

        # 根据策略类型决定多记账还是少记账
        if modifier > 1.0:
            # 多记账策略：增加记录数量
            bias_factor = modifier - 1.0  # e.g., 0.15 for moderate_over
            recorded_quantity = txn.quantity * (1 + bias_factor)
        elif modifier < 1.0:
            # 少记账策略：减少记录数量
            bias_factor = 1.0 - modifier  # e.g., 0.10 for moderate_under
            recorded_quantity = txn.quantity * (1 - bias_factor)
        else:
            # 实记账：不修改
            recorded_quantity = txn.quantity

        # 重新计算记录金额和缺口
        recorded_amount = recorded_quantity * txn.internal_price
        gap = recorded_amount - txn.actual_amount

        return TransactionRecord(
            id=txn.id,
            from_hospital=txn.from_hospital,
            to_hospital=txn.to_hospital,
            service_type=txn.service_type,
            quantity=txn.quantity,
            recorded_quantity=round(recorded_quantity, 4),
            internal_price=txn.internal_price,
            actual_amount=txn.actual_amount,
            recorded_amount=round(recorded_amount, 4),
            gap=round(gap, 4),
            timestamp=txn.timestamp,
            notes=f"gaming:{strategy.value}",
        )

    def inject_gaming(
        self,
        transactions: List[TransactionRecord],
        bias_factor: float = 0.15,
        target_strategy: StrategyType = StrategyType.MODERATE_OVER
    ) -> List[TransactionRecord]:
        """向已有交易记录注入博弈行为（多记账/少记账）.

        这是一个后处理函数，用于在已生成的交易上注入或修改博弈行为。
        用于对比场景（normal vs gaming）.

        Args:
            transactions: 原始交易记录列表（实记账状态）
            bias_factor: 博弈强度因子
                - 正值：多记账（e.g., 0.15 表示多记15%）
                - 负值：少记账（e.g., -0.10 表示少记10%）
            target_strategy: 目标策略类型（用于标记和描述）

        Returns:
            注入博弈后的交易记录列表（原始列表的深拷贝）
        """
        result = []

        for txn in transactions:
            # 计算修改后的记录数量
            if bias_factor > 0:
                # 多记账
                recorded_quantity = txn.quantity * (1 + bias_factor)
            elif bias_factor < 0:
                # 少记账
                recorded_quantity = txn.quantity * (1 + bias_factor)
            else:
                # 无偏差
                recorded_quantity = txn.quantity

            # 重新计算记录金额和缺口
            recorded_amount = recorded_quantity * txn.internal_price
            gap = recorded_amount - txn.actual_amount

            result.append(TransactionRecord(
                id=txn.id,
                from_hospital=txn.from_hospital,
                to_hospital=txn.to_hospital,
                service_type=txn.service_type,
                quantity=txn.quantity,
                recorded_quantity=round(recorded_quantity, 4),
                internal_price=txn.internal_price,
                actual_amount=txn.actual_amount,
                recorded_amount=round(recorded_amount, 4),
                gap=round(gap, 4),
                timestamp=txn.timestamp,
                notes=f"injected:{target_strategy.value}({bias_factor:+.0%})",
            ))

        return result

    def generate_scenario_transactions(
        self,
        hospitals: List[Hospital],
        n_records: int,
        scenario_type: str = "normal"
    ) -> List[TransactionRecord]:
        """根据场景类型生成交易记录.

        Args:
            hospitals: 医院列表
            n_records: 交易记录数量
            scenario_type: 场景类型
                - "normal": 正常场景（全部实记账）
                - "gaming_A": 博弈场景A（部分医院多记账）
                - "gaming_B": 博弈场景B（部分医院少记账）
                - "mixed": 混合场景（多记账+少记账混合）

        Returns:
            交易记录列表
        """
        if scenario_type == "normal":
            # 正常场景：全部实记账
            return self.generate_transactions(hospitals, n_records)

        elif scenario_type in ("gaming_A", "gaming_B", "mixed"):
            # 博弈场景：为各医院分配策略
            strategy_bias = {}

            for h in hospitals:
                if scenario_type == "gaming_A":
                    # 多记账场景：大型医院多记账，小型医院实记账
                    if h.bed_count >= 500:
                        strategy_bias[h.id] = StrategyType.MODERATE_OVER
                    else:
                        strategy_bias[h.id] = StrategyType.TRUTHFUL

                elif scenario_type == "gaming_B":
                    # 少记账场景：基层医院少记账
                    if h.bed_count < 200:
                        strategy_bias[h.id] = StrategyType.MODERATE_UNDER
                    else:
                        strategy_bias[h.id] = StrategyType.TRUTHFUL

                else:  # mixed
                    # 混合场景：随机分配
                    roll = self.rng.random()
                    if roll < 0.3:
                        strategy_bias[h.id] = StrategyType.MODERATE_OVER
                    elif roll < 0.4:
                        strategy_bias[h.id] = StrategyType.MODERATE_UNDER
                    elif roll < 0.5:
                        strategy_bias[h.id] = StrategyType.AGGRESSIVE_OVER
                    else:
                        strategy_bias[h.id] = StrategyType.TRUTHFUL

            return self.generate_transactions(hospitals, n_records, strategy_bias)

        else:
            raise ValueError(f"Unknown scenario type: {scenario_type}")

    def get_transaction_summary(
        self,
        transactions: List[TransactionRecord]
    ) -> Dict:
        """获取交易记录摘要统计.

        Args:
            transactions: 交易记录列表

        Returns:
            包含统计信息的字典
        """
        if not transactions:
            return {
                "total_records": 0,
                "total_actual_amount": 0.0,
                "total_recorded_amount": 0.0,
                "total_gap": 0.0,
                "gaming_ratio": 0.0,
                "by_service_type": {},
            }

        total_actual = sum(t.actual_amount for t in transactions)
        total_recorded = sum(t.recorded_amount for t in transactions)
        total_gap = sum(t.gap for t in transactions)
        gaming_count = sum(1 for t in transactions if t.is_gaming)

        # 按服务类型统计
        by_service: Dict[str, Dict] = {}
        for st in ServiceType:
            st_txns = [t for t in transactions if t.service_type == st]
            if st_txns:
                by_service[st.value] = {
                    "count": len(st_txns),
                    "total_actual": sum(t.actual_amount for t in st_txns),
                    "total_recorded": sum(t.recorded_amount for t in st_txns),
                    "total_gap": sum(t.gap for t in st_txns),
                }

        return {
            "total_records": len(transactions),
            "total_actual_amount": round(total_actual, 4),
            "total_recorded_amount": round(total_recorded, 4),
            "total_gap": round(total_gap, 4),
            "gap_ratio": round(total_gap / total_actual, 4) if total_actual > 0 else 0.0,
            "gaming_count": gaming_count,
            "gaming_ratio": round(gaming_count / len(transactions), 4),
            "by_service_type": by_service,
        }
