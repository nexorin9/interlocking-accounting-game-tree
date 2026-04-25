"""纯策略纳什均衡求解器.

用枚举法（brute force）计算多方博弈的纯策略纳什均衡。
给定所有参与者的策略组合，遍历并找出无人愿意单方面改变的策略配置。
"""

from itertools import product
from typing import Dict, List, Optional, Tuple

from src.models.game_state import GameState, StrategyProfile, EquilibriumResult
from src.models.hospital import Hospital
from src.models.strategy import Strategy, StrategyType
from src.models.payoff_function import PayoffFunction


class PureStrategySolver:
    """纯策略纳什均衡求解器.

    使用枚举法（brute force）计算纯策略纳什均衡。
    对于每个策略组合，检查是否有任何玩家可以通过单方面改变策略来提高收益。
    """

    def __init__(self, payoff_function: Optional[PayoffFunction] = None):
        """初始化求解器.

        Args:
            payoff_function: 收益函数，用于计算各方收益。如果为None，使用默认收益函数。
        """
        self.payoff_function = payoff_function or PayoffFunction()

    def find_equilibria(self, game_state: GameState) -> List[EquilibriumResult]:
        """查找所有纯策略纳什均衡.

        枚举所有可能的策略组合，找出无人愿意单方面改变的配置。

        Args:
            game_state: 博弈状态，包含所有参与者和可选的交易记录

        Returns:
            List[EquilibriumResult]: 所有找到的纳什均衡结果列表
        """
        if not game_state.hospitals:
            return []

        hospitals = game_state.hospitals

        # 构建每个医院的策略空间
        strategy_spaces = [h.available_strategies for h in hospitals]

        # 枚举所有策略组合
        all_profiles = list(product(*strategy_spaces))

        equilibria = []
        for profile in all_profiles:
            strategy_profile_list = self._create_strategy_profile(profile, hospitals)

            if self.is_nash_equilibrium(strategy_profile_list, hospitals):
                # 计算均衡收益
                expected_payoffs = self._compute_payoffs(strategy_profile_list, hospitals, game_state)

                equilibrium_result = EquilibriumResult(
                    equilibrium_strategies=strategy_profile_list,
                    expected_payoffs=expected_payoffs,
                    equilibrium_type="pure",
                    convergence_info={
                        "total_profiles_checked": len(all_profiles),
                        "equilibria_count": 0,  # 稍后更新
                    },
                )
                equilibria.append(equilibrium_result)

        # 更新收敛信息中的均衡数量
        for eq in equilibria:
            eq.convergence_info["equilibria_count"] = len(equilibria)

        return equilibria

    def is_nash_equilibrium(
        self,
        strategy_profile: List[StrategyProfile],
        hospitals: List[Hospital],
    ) -> bool:
        """检查给定的策略配置是否构成纳什均衡.

        纳什均衡的定义：在这个策略配置下，没有任何玩家能够通过
        单方面改变自己的策略来获得更高的收益。

        Args:
            strategy_profile: 策略配置列表
            hospitals: 医院列表（与策略配置一一对应）

        Returns:
            bool: 如果是纳什均衡返回True，否则返回False
        """
        if len(strategy_profile) != len(hospitals):
            return False

        # 计算当前配置下每个玩家的收益
        current_payoffs = {}
        for i, sp in enumerate(strategy_profile):
            hospital = hospitals[i]
            payoff = self._compute_single_payoff(hospital, sp.strategy, hospitals, strategy_profile)
            current_payoffs[hospital.id] = payoff

        # 检查每个玩家是否有动机单方面改变策略
        for i, sp in enumerate(strategy_profile):
            hospital = hospitals[i]
            current_strategy = sp.strategy
            current_payoff = current_payoffs[hospital.id]

            # 尝试该玩家所有其他可能的策略
            for alternative_strategy in hospital.available_strategies:
                if alternative_strategy.id == current_strategy.id:
                    continue

                # 计算如果该玩家单独改变策略后的收益
                alternative_payoff = self._compute_single_payoff(
                    hospital, alternative_strategy, hospitals, strategy_profile
                )

                # 如果改变策略能获得更高收益，则不是纳什均衡
                if alternative_payoff > current_payoff + 1e-6:  # 使用小量避免浮点误差
                    return False

        return True

    def _create_strategy_profile(
        self,
        strategy_tuple: Tuple[Strategy, ...],
        hospitals: List[Hospital],
    ) -> List[StrategyProfile]:
        """从策略元组创建策略配置文件.

        Args:
            strategy_tuple: 策略元组
            hospitals: 医院列表

        Returns:
            List[StrategyProfile]: 策略配置文件
        """
        return [
            StrategyProfile(
                hospital_id=hospitals[i].id,
                strategy=strategy_tuple[i],
                payoff=0.0,
            )
            for i in range(len(hospitals))
        ]

    def _compute_payoffs(
        self,
        strategy_profile: List[StrategyProfile],
        hospitals: List[Hospital],
        game_state: GameState,
    ) -> Dict[str, float]:
        """计算所有医院在给定策略配置下的收益.

        Args:
            strategy_profile: 策略配置
            hospitals: 医院列表
            game_state: 博弈状态

        Returns:
            Dict[str, float]: 各医院的收益字典
        """
        payoffs = {}
        for i, sp in enumerate(strategy_profile):
            hospital = hospitals[i]
            payoff = self._compute_single_payoff(hospital, sp.strategy, hospitals, strategy_profile)
            payoffs[hospital.id] = payoff

        return payoffs

    def _compute_single_payoff(
        self,
        hospital: Hospital,
        strategy: Strategy,
        all_hospitals: List[Hospital],
        strategy_profile: List[StrategyProfile],
    ) -> float:
        """计算单个医院在特定策略下的收益.

        Args:
            hospital: 目标医院
            strategy: 策略
            all_hospitals: 所有医院
            strategy_profile: 当前策略配置

        Returns:
            float: 收益值
        """
        # 使用收益修正系数计算收益
        modifier = strategy.payoff_modifier

        # 基准收益 = 医院基础收益 × 策略修正系数
        base_payoff = hospital.base_payoff

        # 考虑其他医院的策略影响（game_theory_effect）
        # 这里简化为：多记账策略对其他医院有负外部性，少记账有正外部性
        game_effect = 0.0
        for i, sp in enumerate(strategy_profile):
            other_hospital = all_hospitals[i]
            if other_hospital.id == hospital.id:
                continue

            other_strategy_type = sp.strategy.strategy_type
            other_modifier = other_strategy_type.payoff_modifier

            # 其他医院多记账时，当前医院受损（因为内部结算资源被稀释）
            # 其他医院少记账时，当前医院受益
            if other_modifier > 1.0:
                # 多记账医院：从池中多拿，所以其他医院少拿
                game_effect -= (other_modifier - 1.0) * hospital.base_payoff * 0.1
            elif other_modifier < 1.0:
                # 少记账医院：向池中多贡献
                game_effect += (1.0 - other_modifier) * hospital.base_payoff * 0.1

        payoff = base_payoff * modifier + game_effect

        return payoff

    def find_best_equilibrium(
        self,
        game_state: GameState,
        criterion: str = "total_payoff",
    ) -> Optional[EquilibriumResult]:
        """从多个均衡中选择最优的.

        Args:
            game_state: 博弈状态
            criterion: 选择标准：
                - "total_payoff": 总收益最高
                - "fairness": 最公平（收益差异最小）
                - "stability": 最稳定（各方收益最均衡）

        Returns:
            Optional[EquilibriumResult]: 最优均衡，如果没有找到则返回None
        """
        equilibria = self.find_equilibria(game_state)

        if not equilibria:
            return None

        if criterion == "total_payoff":
            # 选择总收益最高的
            return max(
                equilibria,
                key=lambda eq: sum(eq.expected_payoffs.values()),
            )
        elif criterion == "fairness":
            # 选择收益差异最小的（使用基尼系数的逆）
            def fairness_score(eq: EquilibriumResult) -> float:
                payoffs = list(eq.expected_payoffs.values())
                if not payoffs:
                    return 0.0
                mean_payoff = sum(payoffs) / len(payoffs)
                if mean_payoff == 0:
                    return 0.0
                variance = sum((p - mean_payoff) ** 2 for p in payoffs) / len(payoffs)
                # 方差越小越公平
                return -variance

            return max(equilibria, key=fairness_score)
        elif criterion == "stability":
            # 选择各方收益最接近的
            def stability_score(eq: EquilibriumResult) -> float:
                payoffs = sorted(eq.expected_payoffs.values())
                if len(payoffs) < 2:
                    return float("inf")
                # 收益差距越小越稳定
                return -(payoffs[-1] - payoffs[0])

            return max(equilibria, key=stability_score)
        else:
            # 默认返回第一个
            return equilibria[0]

    def explain_equilibrium(self, equilibrium: EquilibriumResult) -> str:
        """生成均衡结果的可读解释.

        Args:
            equilibrium: 均衡结果

        Returns:
            str: 可读的解释文本
        """
        lines = []
        lines.append("=" * 60)
        lines.append("纯策略纳什均衡分析")
        lines.append("=" * 60)
        lines.append(f"均衡类型: {equilibrium.equilibrium_type}")
        lines.append(f"检查的策略组合数: {equilibrium.convergence_info.get('total_profiles_checked', 'N/A')}")
        lines.append(f"找到的均衡数量: {equilibrium.convergence_info.get('equilibria_count', 'N/A')}")
        lines.append("")
        lines.append("各医院策略配置:")

        for sp in equilibrium.equilibrium_strategies:
            lines.append(f"  - {sp.hospital_id}: {sp.strategy.label}")

        lines.append("")
        lines.append("期望收益（万元）:")
        for hospital_id, payoff in equilibrium.expected_payoffs.items():
            lines.append(f"  - {hospital_id}: {payoff:.2f}")

        total = sum(equilibrium.expected_payoffs.values())
        lines.append(f"  总计: {total:.2f}")
        lines.append("=" * 60)

        return "\n".join(lines)