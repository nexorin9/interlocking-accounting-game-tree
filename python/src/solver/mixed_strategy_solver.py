"""混合策略纳什均衡求解器.

计算混合策略纳什均衡（每个参与者以一定概率选择各策略）。
对多方博弈使用枚举+最佳响应方法求混合均衡。
"""

from itertools import product
from typing import Dict, List, Optional, Tuple

from src.models.game_state import GameState, StrategyProfile, EquilibriumResult
from src.models.hospital import Hospital
from src.models.strategy import Strategy, StrategyType
from src.models.payoff_function import PayoffFunction


class MixedStrategyProfile:
    """混合策略配置.

    表示一个医院在各策略上的概率分布。

    Attributes:
        hospital_id: 医院ID
        strategy_probabilities: 策略ID到概率的映射
    """

    def __init__(self, hospital_id: str, strategy_probabilities: Dict[str, float]):
        """初始化混合策略配置.

        Args:
            hospital_id: 医院ID
            strategy_probabilities: 策略ID到概率的映射，概率之和应为1
        """
        self.hospital_id = hospital_id
        self.strategy_probabilities = strategy_probabilities

    def get_probability(self, strategy_id: str) -> float:
        """获取选择特定策略的概率."""
        return self.strategy_probabilities.get(strategy_id, 0.0)

    def get_expected_payoff(
        self,
        hospital: Hospital,
        all_hospitals: List[Hospital],
        all_profiles: List["MixedStrategyProfile"],
        payoff_function: PayoffFunction,
    ) -> float:
        """计算期望收益.

        对所有可能的策略组合加权平均。

        Args:
            hospital: 目标医院
            all_hospitals: 所有医院列表
            all_profiles: 所有医院的混合策略配置
            payoff_function: 收益函数

        Returns:
            float: 期望收益
        """
        # 获取该医院的索引
        hospital_idx = next(i for i, h in enumerate(all_hospitals) if h.id == hospital.id)
        hospital_profile = all_profiles[hospital_idx]

        # 构建各医院策略空间的笛卡尔积
        strategy_spaces = [h.available_strategies for h in all_hospitals]

        expected_payoff = 0.0
        total_prob = 0.0

        for strategy_tuple in product(*strategy_spaces):
            # 计算这个特定策略组合的概率
            combo_prob = 1.0
            for i, strategy in enumerate(strategy_tuple):
                profile = all_profiles[i]
                combo_prob *= profile.get_probability(strategy.id)

            # 计算该组合下目标医院的收益
            payoff = self._compute_payoff_for_combination(
                hospital, strategy_tuple, all_hospitals, payoff_function
            )

            expected_payoff += combo_prob * payoff
            total_prob += combo_prob

        # 归一化（理论上total_prob应为1）
        if total_prob > 0:
            expected_payoff /= total_prob

        return expected_payoff

    def _compute_payoff_for_combination(
        self,
        hospital: Hospital,
        strategy_tuple: Tuple[Strategy, ...],
        all_hospitals: List[Hospital],
        payoff_function: PayoffFunction,
    ) -> float:
        """计算特定策略组合下医院的收益.

        Args:
            hospital: 目标医院
            strategy_tuple: 各医院的策略元组
            all_hospitals: 所有医院列表
            payoff_function: 收益函数

        Returns:
            float: 收益值
        """
        # 找到医院在元组中的索引
        hospital_idx = next((i for i, h in enumerate(all_hospitals) if h.id == hospital.id), -1)
        if hospital_idx < 0:
            return 0.0

        my_strategy = strategy_tuple[hospital_idx]

        # 计算基础收益
        modifier = my_strategy.payoff_modifier
        base_payoff = hospital.base_payoff

        # 计算其他医院策略带来的博弈效应
        game_effect = 0.0
        for i, strategy in enumerate(strategy_tuple):
            if i == hospital_idx:
                continue

            other_hospital = all_hospitals[i]
            other_modifier = strategy.strategy_type.payoff_modifier

            if other_modifier > 1.0:
                game_effect -= (other_modifier - 1.0) * hospital.base_payoff * 0.1
            elif other_modifier < 1.0:
                game_effect += (1.0 - other_modifier) * hospital.base_payoff * 0.1

        payoff = base_payoff * modifier + game_effect
        return payoff

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "hospital_id": self.hospital_id,
            "strategy_probabilities": self.strategy_probabilities,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "MixedStrategyProfile":
        """从字典反序列化."""
        return cls(
            hospital_id=data["hospital_id"],
            strategy_probabilities=data["strategy_probabilities"],
        )

    def __repr__(self) -> str:
        probs_str = ", ".join(
            f"{sid}: {p:.2f}"
            for sid, p in self.strategy_probabilities.items()
        )
        return f"MixedStrategyProfile({self.hospital_id}, {{{probs_str}}})"


class MixedStrategySolver:
    """混合策略纳什均衡求解器.

    使用枚举+最佳响应方法计算混合策略纳什均衡。
    对于ε-近似均衡，允许每个玩家的策略在其最佳响应的ε范围内。
    """

    def __init__(self, payoff_function: Optional[PayoffFunction] = None):
        """初始化求解器.

        Args:
            payoff_function: 收益函数，用于计算各方收益
        """
        self.payoff_function = payoff_function or PayoffFunction()
        # 离散化精度：每个策略概率的离散化步长
        self.granularity = 0.1  # 10%步长

    def find_equilibrium(
        self,
        game_state: GameState,
        epsilon: float = 0.01,
    ) -> List[EquilibriumResult]:
        """查找所有混合策略纳什均衡（ε-近似）.

        使用枚举法遍历离散化的混合策略空间，
        找出每个玩家都是ε-最佳响应的策略配置。

        Args:
            game_state: 博弈状态
            epsilon: ε近似参数，默认0.01（1%）

        Returns:
            List[EquilibriumResult]: 所有找到的近似均衡结果列表
        """
        if not game_state.hospitals:
            return []

        hospitals = game_state.hospitals
        n_players = len(hospitals)

        # 生成所有可能的离散化混合策略
        all_mixed_profiles = self._generate_all_mixed_profiles(hospitals)

        equilibria = []
        for mixed_profile in all_mixed_profiles:
            if self._is_epsilon_nash(mixed_profile, hospitals, epsilon):
                # 计算期望收益
                expected_payoffs = self._compute_expected_payoffs(
                    mixed_profile, hospitals
                )

                # 转换为StrategyProfile格式
                strategy_profiles = self._mixed_to_strategy_profiles(
                    mixed_profile, hospitals
                )

                equilibrium_result = EquilibriumResult(
                    equilibrium_strategies=strategy_profiles,
                    expected_payoffs=expected_payoffs,
                    equilibrium_type="mixed",
                    convergence_info={
                        "total_profiles_checked": len(all_mixed_profiles),
                        "equilibria_count": 0,  # 稍后更新
                        "epsilon": epsilon,
                    },
                )
                equilibria.append(equilibrium_result)

        # 更新收敛信息
        for eq in equilibria:
            eq.convergence_info["equilibria_count"] = len(equilibria)

        return equilibria

    def expected_payoff(
        self,
        hospital: Hospital,
        mixed_strategy_profile: MixedStrategyProfile,
        all_hospitals: List[Hospital],
        all_mixed_profiles: List[MixedStrategyProfile],
    ) -> float:
        """计算医院在混合策略配置下的期望收益.

        Args:
            hospital: 目标医院
            mixed_strategy_profile: 该医院的混合策略配置
            all_hospitals: 所有医院列表
            all_mixed_profiles: 所有医院的混合策略配置

        Returns:
            float: 期望收益
        """
        return mixed_strategy_profile.get_expected_payoff(
            hospital, all_hospitals, all_mixed_profiles, self.payoff_function
        )

    def best_response(
        self,
        hospital: Hospital,
        opponent_profiles: List[MixedStrategyProfile],
        all_hospitals: List[Hospital],
    ) -> MixedStrategyProfile:
        """计算医院对其他玩家混合策略的最佳响应.

        Args:
            hospital: 目标医院
            opponent_profiles: 其他医院的混合策略配置
            all_hospitals: 所有医院列表

        Returns:
            MixedStrategyProfile: 最佳响应混合策略
        """
        # 构建完整的策略配置列表
        all_profiles = []
        hospital_idx = -1
        for i, h in enumerate(all_hospitals):
            if h.id == hospital.id:
                hospital_idx = i
                all_profiles.append(opponent_profiles[i] if i < len(opponent_profiles) else None)
            else:
                # 找到对手在列表中的位置
                opp_idx = next(
                    (j for j, oh in enumerate(all_hospitals) if oh.id == h.id and oh.id != hospital.id),
                    -1
                )
                if opp_idx >= 0 and opp_idx < len(opponent_profiles):
                    all_profiles.append(opponent_profiles[opp_idx])
                else:
                    all_profiles.append(None)

        if hospital_idx < 0:
            return MixedStrategyProfile(hospital.id, {})

        # 找到该医院的正确索引
        actual_idx = -1
        for i, h in enumerate(all_hospitals):
            if h.id == hospital.id:
                actual_idx = i
                break

        # 对每个可能的纯策略，计算期望收益
        strategy_payoffs = {}
        for strategy in hospital.available_strategies:
            # 构造一个只选择该策略的混合配置
            single_strategy_profile = MixedStrategyProfile(
                hospital.id,
                {s.id: 1.0 if s.id == strategy.id else 0.0 for s in hospital.available_strategies}
            )

            # 替换医院位置
            test_profiles = all_profiles.copy()
            test_profiles[actual_idx] = single_strategy_profile

            payoff = single_strategy_profile.get_expected_payoff(
                hospital, all_hospitals, test_profiles, self.payoff_function
            )
            strategy_payoffs[strategy.id] = payoff

        # 找到最高收益的策略
        best_strategy_id = max(strategy_payoffs, key=strategy_payoffs.get)
        best_payoff = strategy_payoffs[best_strategy_id]

        # 返回100%选择最佳策略的混合配置
        return MixedStrategyProfile(
            hospital.id,
            {s.id: 1.0 if s.id == best_strategy_id else 0.0 for s in hospital.available_strategies}
        )

    def _generate_all_mixed_profiles(
        self,
        hospitals: List[Hospital],
    ) -> List[List[MixedStrategyProfile]]:
        """生成所有可能的离散化混合策略配置组合.

        Args:
            hospitals: 医院列表

        Returns:
            List of mixed strategy profile combinations
        """
        # 为每个医院生成可能的混合策略
        hospital_mixed_strategies = []
        for hospital in hospitals:
            mixed_strategies = self._generate_single_hospital_mixed(hospital)
            hospital_mixed_strategies.append(mixed_strategies)

        # 笛卡尔积
        all_combinations = list(product(*hospital_mixed_strategies))
        return all_combinations

    def _generate_single_hospital_mixed(
        self,
        hospital: Hospital,
    ) -> List[MixedStrategyProfile]:
        """为单个医院生成所有可能的离散化混合策略.

        使用枚举方式生成概率分布。

        Args:
            hospital: 医院

        Returns:
            List[MixedStrategyProfile]: 混合策略列表
        """
        strategies = hospital.available_strategies
        n_strategies = len(strategies)

        if n_strategies == 0:
            return []

        if n_strategies == 1:
            # 只有一个策略时，只有一种混合
            return [MixedStrategyProfile(
                hospital.id,
                {strategies[0].id: 1.0}
            )]

        # 生成所有可能的概率组合
        # 概率值为 0, 0.1, 0.2, ..., 1.0
        all_probs = []
        prob_values = [i * self.granularity for i in range(int(1.0 / self.granularity) + 1)]
        for p in product(prob_values, repeat=n_strategies):
            if abs(sum(p) - 1.0) < 1e-6:  # 概率和为1
                all_probs.append(p)

        # 转换为MixedStrategyProfile
        mixed_profiles = []
        for probs in all_probs:
            profile_dict = {
                strategies[i].id: probs[i]
                for i in range(n_strategies)
            }
            mixed_profiles.append(MixedStrategyProfile(hospital.id, profile_dict))

        return mixed_profiles

    def _is_epsilon_nash(
        self,
        mixed_profiles: List[MixedStrategyProfile],
        hospitals: List[Hospital],
        epsilon: float,
    ) -> bool:
        """检查混合策略配置是否是ε-纳什均衡.

        Args:
            mixed_profiles: 各医院的混合策略配置
            hospitals: 医院列表
            epsilon: ε参数

        Returns:
            bool: 是否为ε-均衡
        """
        for i, hospital in enumerate(hospitals):
            # 计算当前混合策略的期望收益
            current_payoff = mixed_profiles[i].get_expected_payoff(
                hospital, hospitals, mixed_profiles, self.payoff_function
            )

            # 计算最佳响应纯策略的收益
            best_response = self.best_response(hospital, mixed_profiles, hospitals)
            best_payoff = best_response.get_expected_payoff(
                hospital, hospitals, mixed_profiles, self.payoff_function
            )

            # 如果当前策略的收益低于最佳响应超过ε，则不是ε-均衡
            if current_payoff < best_payoff - epsilon:
                return False

        return True

    def _compute_expected_payoffs(
        self,
        mixed_profiles: List[MixedStrategyProfile],
        hospitals: List[Hospital],
    ) -> Dict[str, float]:
        """计算所有医院在混合策略下的期望收益.

        Args:
            mixed_profiles: 混合策略配置
            hospitals: 医院列表

        Returns:
            Dict[str, float]: 各医院ID到期望收益的映射
        """
        payoffs = {}
        for i, hospital in enumerate(hospitals):
            payoff = mixed_profiles[i].get_expected_payoff(
                hospital, hospitals, mixed_profiles, self.payoff_function
            )
            payoffs[hospital.id] = payoff
        return payoffs

    def _mixed_to_strategy_profiles(
        self,
        mixed_profiles: List[MixedStrategyProfile],
        hospitals: List[Hospital],
    ) -> List[StrategyProfile]:
        """将混合策略配置转换为策略配置文件.

        Args:
            mixed_profiles: 混合策略配置
            hospitals: 医院列表

        Returns:
            List[StrategyProfile]: 策略配置文件
        """
        result = []
        for i, hospital in enumerate(hospitals):
            mp = mixed_profiles[i]
            # 选择概率最高的策略作为代表
            best_strategy_id = max(
                mp.strategy_probabilities,
                key=mp.strategy_probabilities.get
            )
            best_strategy = next(
                s for s in hospital.available_strategies
                if s.id == best_strategy_id
            )

            payoff = mp.get_expected_payoff(
                hospital, hospitals, mixed_profiles, self.payoff_function
            )

            result.append(StrategyProfile(
                hospital_id=mp.hospital_id,
                strategy=best_strategy,
                payoff=payoff,
            ))

        return result

    def find_best_equilibrium(
        self,
        game_state: GameState,
        criterion: str = "total_payoff",
        epsilon: float = 0.01,
    ) -> Optional[EquilibriumResult]:
        """从多个均衡中选择最优的.

        Args:
            game_state: 博弈状态
            criterion: 选择标准
            epsilon: ε参数

        Returns:
            Optional[EquilibriumResult]: 最优均衡
        """
        equilibria = self.find_equilibrium(game_state, epsilon)

        if not equilibria:
            return None

        if criterion == "total_payoff":
            return max(
                equilibria,
                key=lambda eq: sum(eq.expected_payoffs.values()),
            )
        elif criterion == "fairness":
            def fairness_score(eq: EquilibriumResult) -> float:
                payoffs = list(eq.expected_payoffs.values())
                if not payoffs:
                    return 0.0
                mean_payoff = sum(payoffs) / len(payoffs)
                if mean_payoff == 0:
                    return 0.0
                variance = sum((p - mean_payoff) ** 2 for p in payoffs) / len(payoffs)
                return -variance

            return max(equilibria, key=fairness_score)
        elif criterion == "stability":
            def stability_score(eq: EquilibriumResult) -> float:
                payoffs = sorted(eq.expected_payoffs.values())
                if len(payoffs) < 2:
                    return float("inf")
                return -(payoffs[-1] - payoffs[0])

            return max(equilibria, key=stability_score)
        else:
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
        lines.append("混合策略纳什均衡分析")
        lines.append("=" * 60)
        lines.append(f"均衡类型: {equilibrium.equilibrium_type}")
        lines.append(f"检查的策略组合数: {equilibrium.convergence_info.get('total_profiles_checked', 'N/A')}")
        lines.append(f"找到的均衡数量: {equilibrium.convergence_info.get('equilibria_count', 'N/A')}")
        lines.append(f"ε参数: {equilibrium.convergence_info.get('epsilon', 'N/A')}")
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