"""医联体博弈场景生成器."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.models.hospital import Hospital
from src.models.game_state import GameState
from src.models.strategy import StrategyType
from src.simulator.hospital_generator import HospitalGenerator
from src.simulator.transaction_generator import TransactionGenerator


# 场景类型枚举
SCENARIO_TYPES = ["normal", "gaming_A", "gaming_B", "mixed"]


@dataclass
class GameScenario:
    """博弈场景.

    封装一个完整的博弈场景数据，包含元数据和GameState。

    Attributes:
        scenario_id: 场景唯一标识
        scenario_type: 场景类型（normal/gaming_A/gaming_B/mixed）
        description: 场景描述
        game_state: 博弈状态数据
        metadata: 附加元数据
        generated_at: 生成时间
    """

    scenario_id: str
    scenario_type: str
    description: str
    game_state: GameState
    metadata: Dict[str, Any] = field(default_factory=dict)
    generated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_type": self.scenario_type,
            "description": self.description,
            "game_state": self.game_state.to_dict(),
            "metadata": self.metadata,
            "generated_at": self.generated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "GameScenario":
        """从字典反序列化."""
        generated_at = data.get("generated_at")
        if isinstance(generated_at, str):
            generated_at = datetime.fromisoformat(generated_at)
        elif generated_at is None:
            generated_at = datetime.now()

        return cls(
            scenario_id=data["scenario_id"],
            scenario_type=data["scenario_type"],
            description=data.get("description", ""),
            game_state=GameState.from_dict(data["game_state"]),
            metadata=data.get("metadata", {}),
            generated_at=generated_at,
        )


class GameScenarioGenerator:
    """医联体博弈场景生成器.

    根据不同博弈假设生成完整场景数据（normal_scenario、
    gaming_scenario_A多记账、gaming_scenario_B少记账），
    输出JSON格式供可视化使用。

    Attributes:
        seed: 随机种子，用于可重现的测试数据
    """

    # 场景类型描述
    SCENARIO_DESCRIPTIONS = {
        "normal": "正常场景：所有医院均按实际服务量实记账，无博弈行为",
        "gaming_A": "博弈场景A（多记账型）：大型医院倾向适度多记账，小型医院实记账",
        "gaming_B": "博弈场景B（少记账型）：基层医院倾向适度少记账，大型医院实记账",
        "mixed": "混合博弈场景：各医院随机分配多记账/少记账策略",
    }

    def __init__(self, seed: int = 42):
        """初始化生成器.

        Args:
            seed: 随机种子，用于可重现的测试数据
        """
        self.seed = seed
        self.hospital_generator = HospitalGenerator(seed=seed)
        self.transaction_generator = TransactionGenerator(seed=seed)

    def generate_scenario(
        self,
        hospitals: Optional[List[Hospital]] = None,
        scenario_type: str = "normal",
        n_hospitals: int = 3,
        n_records: int = 50,
        size_distribution: str = "default",
    ) -> GameScenario:
        """生成博弈场景.

        Args:
            hospitals: 可选，预定义的医院列表（若不提供则自动生成）
            scenario_type: 场景类型
                - "normal": 正常场景（全部实记账）
                - "gaming_A": 博弈场景A（多记账为主）
                - "gaming_B": 博弈场景B（少记账为主）
                - "mixed": 混合场景
            n_hospitals: 医院数量（仅在未提供hospitals时生效）
            n_records: 交易记录数量
            size_distribution: 医院规模分布

        Returns:
            GameScenario 对象

        Raises:
            ValueError: 场景类型不支持时
        """
        if scenario_type not in SCENARIO_TYPES:
            raise ValueError(
                f"不支持的场景类型: {scenario_type}，支持: {SCENARIO_TYPES}"
            )

        # 生成或使用提供的医院
        if hospitals is None:
            hospitals = self.hospital_generator.generate_hospitals(
                n=n_hospitals,
                size_distribution=size_distribution,
            )

        # 生成交易记录
        transactions = self.transaction_generator.generate_scenario_transactions(
            hospitals=hospitals,
            n_records=n_records,
            scenario_type=scenario_type,
        )

        # 构建游戏状态
        scenario_id = f"SCEN_{uuid.uuid4().hex[:8].upper()}"
        game_state = GameState(
            id=scenario_id,
            name=self.SCENARIO_DESCRIPTIONS.get(scenario_type, scenario_type),
            hospitals=hospitals,
            transactions=transactions,
            round_number=1,
        )

        # 设置策略配置
        strategy_profiles = self._build_strategy_profile(hospitals, scenario_type)
        game_state.set_strategy_profile(strategy_profiles)

        # 构建场景对象
        scenario = GameScenario(
            scenario_id=scenario_id,
            scenario_type=scenario_type,
            description=self.SCENARIO_DESCRIPTIONS.get(scenario_type, ""),
            game_state=game_state,
            metadata={
                "n_hospitals": len(hospitals),
                "n_transactions": len(transactions),
                "size_distribution": size_distribution,
                "total_actual_amount": sum(t.actual_amount for t in transactions),
                "total_recorded_amount": sum(t.recorded_amount for t in transactions),
                "total_gap": sum(t.gap for t in transactions),
                "gaming_ratio": self._calc_gaming_ratio(transactions),
            },
        )

        return scenario

    def _build_strategy_profile(
        self,
        hospitals: List[Hospital],
        scenario_type: str,
    ) -> List:
        """根据场景类型构建医院策略配置.

        Args:
            hospitals: 医院列表
            scenario_type: 场景类型

        Returns:
            StrategyProfile 列表
        """
        from src.models.game_state import StrategyProfile
        from src.models.strategy import Strategy

        profiles = []
        for h in hospitals:
            strategy_type = self._get_hospital_strategy(h, scenario_type)
            strategy = Strategy.from_type(strategy_type, h.id)
            profile = StrategyProfile(
                hospital_id=h.id,
                strategy=strategy,
                payoff=0.0,
            )
            profiles.append(profile)

        return profiles

    def _get_hospital_strategy(
        self,
        hospital: Hospital,
        scenario_type: str,
    ) -> StrategyType:
        """根据医院属性和场景类型确定其策略.

        Args:
            hospital: 医院对象
            scenario_type: 场景类型

        Returns:
            StrategyType
        """
        rng_hack = __import__("random").Random(self.seed + hash(hospital.id))

        if scenario_type == "normal":
            return StrategyType.TRUTHFUL

        elif scenario_type == "gaming_A":
            # 多记账场景：大型医院多记账
            if hospital.bed_count >= 500:
                return StrategyType.MODERATE_OVER
            else:
                return StrategyType.TRUTHFUL

        elif scenario_type == "gaming_B":
            # 少记账场景：基层医院少记账
            if hospital.bed_count < 200:
                return StrategyType.MODERATE_UNDER
            else:
                return StrategyType.TRUTHFUL

        elif scenario_type == "mixed":
            # 混合场景：随机分配
            roll = rng_hack.random()
            if roll < 0.3:
                return StrategyType.MODERATE_OVER
            elif roll < 0.4:
                return StrategyType.MODERATE_UNDER
            elif roll < 0.5:
                return StrategyType.AGGRESSIVE_OVER
            else:
                return StrategyType.TRUTHFUL

        return StrategyType.TRUTHFUL

    def _calc_gaming_ratio(self, transactions) -> float:
        """计算博弈交易比例."""
        if not transactions:
            return 0.0
        gaming_count = sum(1 for t in transactions if t.is_gaming)
        return round(gaming_count / len(transactions), 4)

    def save_scenario(
        self,
        scenario: GameScenario,
        filepath: str,
    ) -> None:
        """保存场景到JSON文件.

        Args:
            scenario: GameScenario 对象
            filepath: 输出文件路径
        """
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(scenario.to_dict(), f, ensure_ascii=False, indent=2)

    def load_scenario(self, filepath: str) -> GameScenario:
        """从JSON文件加载场景.

        Args:
            filepath: 输入文件路径

        Returns:
            GameScenario 对象
        """
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return GameScenario.from_dict(data)

    def generate_comparison_set(
        self,
        n_hospitals: int = 3,
        n_records: int = 50,
    ) -> Dict[str, GameScenario]:
        """生成对比场景集合（normal + 所有博弈场景）.

        Args:
            n_hospitals: 医院数量
            n_records: 交易记录数量

        Returns:
            场景名称到GameScenario的字典
        """
        scenarios = {}
        for stype in SCENARIO_TYPES:
            scenario = self.generate_scenario(
                scenario_type=stype,
                n_hospitals=n_hospitals,
                n_records=n_records,
            )
            scenarios[stype] = scenario
        return scenarios
