"""纳什均衡主求解器.

整合纯策略和混合策略求解器，根据博弈规模自动选择求解方法，
输出均衡结果和每个参与者的均衡策略概率。
"""

from typing import Optional

from src.models.game_state import GameState, EquilibriumResult
from .pure_strategy_solver import PureStrategySolver
from .mixed_strategy_solver import MixedStrategySolver


class GameEquilibriumSolver:
    """纳什均衡主求解器.

    根据博弈规模自动选择求解方法：
    - 小规模博弈（≤5个参与者，策略总数≤5）：使用纯策略枚举
    - 中规模博弈（≤8个参与者）：使用混合策略求解
    - 大规模博弈（>8个参与者）：使用近似方法

    Attributes:
        pure_solver: 纯策略求解器
        mixed_solver: 混合策略求解器
    """

    # 纯策略求解规模阈值
    # 对于纯策略枚举，组合数为 product(len(strategies_per_hospital))
    # 2医院各5策略 = 25组合；3医院各5策略 = 125组合；4医院各5策略 = 625组合
    # 5医院各5策略 = 3125组合（可接受）；6医院各5策略 = 15625组合（偏慢）
    PURE_STRATEGY_THRESHOLD_PLAYERS = 5
    PURE_STRATEGY_THRESHOLD_STRATEGIES = 20  # 放宽到20，允许2-3医院用纯策略枚举
    MIXED_STRATEGY_THRESHOLD_PLAYERS = 8

    def __init__(self):
        """初始化主求解器."""
        self.pure_solver = PureStrategySolver()
        self.mixed_solver = MixedStrategySolver()

    def solve(
        self,
        game_state: GameState,
        force_mode: Optional[str] = None,
    ) -> EquilibriumResult:
        """求解博弈均衡.

        根据博弈规模自动选择求解方法，或通过force_mode强制指定。

        Args:
            game_state: 博弈状态
            force_mode: 强制求解模式，可选 "pure"、"mixed" 或 None（自动）

        Returns:
            EquilibriumResult: 均衡结果
        """
        if not game_state.hospitals:
            return self._empty_result()

        n_players = len(game_state.hospitals)
        total_strategies = sum(len(h.available_strategies) for h in game_state.hospitals)

        # 确定求解模式
        if force_mode == "pure":
            mode = "pure"
        elif force_mode == "mixed":
            mode = "mixed"
        elif n_players <= self.PURE_STRATEGY_THRESHOLD_PLAYERS and total_strategies <= self.PURE_STRATEGY_THRESHOLD_STRATEGIES:
            mode = "pure"
        elif n_players <= self.MIXED_STRATEGY_THRESHOLD_PLAYERS:
            mode = "mixed"
        else:
            # 大规模博弈，使用近似纯策略求解
            mode = "pure_approximate"

        # 执行求解
        if mode == "pure":
            return self._solve_pure(game_state)
        elif mode == "mixed":
            return self._solve_mixed(game_state)
        else:
            return self._solve_pure_approximate(game_state)

    def _solve_pure(self, game_state: GameState) -> EquilibriumResult:
        """使用纯策略求解器求解."""
        equilibria = self.pure_solver.find_equilibria(game_state)

        if not equilibria:
            # 无纯策略均衡，尝试混合策略
            return self._solve_mixed(game_state)

        # 返回最优纯策略均衡（按总收益）
        best = self.pure_solver.find_best_equilibrium(game_state, "total_payoff")
        best.equilibrium_type = "pure"
        best.convergence_info["solver_mode"] = "pure_exact"
        return best

    def _solve_mixed(self, game_state: GameState, epsilon: float = 0.01) -> EquilibriumResult:
        """使用混合策略求解器求解."""
        # 对于小规模博弈，使用粗粒度以加快求解速度
        n_players = len(game_state.hospitals)
        if n_players <= 3:
            self.mixed_solver.granularity = 0.5  # 粗粒度：0, 0.5, 1.0

        equilibria = self.mixed_solver.find_equilibrium(game_state, epsilon)

        if not equilibria:
            # 无混合策略均衡，返回近似结果
            return self._no_equilibrium_result(game_state, "mixed")

        # 返回最优混合策略均衡
        best = self.mixed_solver.find_best_equilibrium(game_state, "total_payoff", epsilon)
        best.equilibrium_type = "mixed"
        best.convergence_info["solver_mode"] = "mixed_exact"
        return best

    def _solve_pure_approximate(self, game_state: GameState) -> EquilibriumResult:
        """大规模博弈的近似纯策略求解.

        通过采样策略空间来近似求解，避免组合爆炸。
        """
        import random

        # 采样多个策略组合进行评估
        hospitals = game_state.hospitals
        n_samples = min(1000, 10 ** len(hospitals))  # 限制采样数量

        best_profile = None
        best_payoff = float("-inf")
        all_profiles_checked = 0

        for _ in range(n_samples):
            all_profiles_checked += 1

            # 随机选择策略组合
            strategy_profile_list = []
            for hospital in hospitals:
                strategy = random.choice(hospital.available_strategies)
                from src.models.game_state import StrategyProfile
                sp = StrategyProfile(
                    hospital_id=hospital.id,
                    strategy=strategy,
                    payoff=0.0,
                )
                strategy_profile_list.append(sp)

            # 检查是否是纳什均衡
            if self.pure_solver.is_nash_equilibrium(strategy_profile_list, hospitals):
                # 计算收益
                payoffs = self.pure_solver._compute_payoffs(
                    strategy_profile_list, hospitals, game_state
                )
                total_payoff = sum(payoffs.values())

                if total_payoff > best_payoff:
                    best_payoff = total_payoff
                    best_profile = strategy_profile_list

        if best_profile is None:
            return self._no_equilibrium_result(game_state, "pure_approximate")

        from src.models.game_state import EquilibriumResult
        expected_payoffs = self.pure_solver._compute_payoffs(
            best_profile, hospitals, game_state
        )

        result = EquilibriumResult(
            equilibrium_strategies=best_profile,
            expected_payoffs=expected_payoffs,
            equilibrium_type="pure",
            convergence_info={
                "total_profiles_checked": all_profiles_checked,
                "equilibria_count": 1,
                "solver_mode": "pure_approximate",
                "note": "大规模博弈近似求解，采样评估",
            },
        )

        return result

    def _empty_result(self) -> EquilibriumResult:
        """返回空结果."""
        from src.models.game_state import EquilibriumResult
        return EquilibriumResult(
            equilibrium_strategies=[],
            expected_payoffs={},
            equilibrium_type="none",
            convergence_info={"solver_mode": "empty"},
        )

    def _no_equilibrium_result(self, game_state: GameState, mode: str) -> EquilibriumResult:
        """返回无均衡的结果."""
        from src.models.game_state import EquilibriumResult
        # 返回一个近似均衡：各玩家选择基础策略
        strategy_profile_list = []
        expected_payoffs = {}

        for hospital in game_state.hospitals:
            # 选择第一个策略（默认）
            default_strategy = hospital.available_strategies[0] if hospital.available_strategies else None
            if default_strategy:
                from src.models.game_state import StrategyProfile
                sp = StrategyProfile(
                    hospital_id=hospital.id,
                    strategy=default_strategy,
                    payoff=hospital.base_payoff * default_strategy.payoff_modifier,
                )
                strategy_profile_list.append(sp)

        for sp in strategy_profile_list:
            expected_payoffs[sp.hospital_id] = sp.payoff

        return EquilibriumResult(
            equilibrium_strategies=strategy_profile_list,
            expected_payoffs=expected_payoffs,
            equilibrium_type="approximate",
            convergence_info={
                "solver_mode": mode,
                "note": "未找到严格纳什均衡，返回近似解",
            },
        )

    def solve_and_explain(self, game_state: GameState) -> str:
        """求解并生成可读解释.

        Args:
            game_state: 博弈状态

        Returns:
            str: 可读的解释文本
        """
        result = self.solve(game_state)

        lines = []
        lines.append("=" * 60)
        lines.append("纳什均衡求解结果")
        lines.append("=" * 60)
        lines.append(f"求解模式: {result.convergence_info.get('solver_mode', 'unknown')}")
        lines.append(f"均衡类型: {result.equilibrium_type}")
        lines.append(f"参与医院数: {len(game_state.hospitals)}")
        lines.append(f"交易记录数: {len(game_state.transactions)}")
        lines.append("")

        lines.append("均衡策略配置:")
        for sp in result.equilibrium_strategies:
            strategy_name = sp.strategy.name if hasattr(sp.strategy, 'name') else str(sp.strategy)
            lines.append(f"  - {sp.hospital_id}: {strategy_name} (收益: {sp.payoff:.2f})")

        lines.append("")
        lines.append("期望收益（万元）:")
        for hospital_id, payoff in result.expected_payoffs.items():
            lines.append(f"  - {hospital_id}: {payoff:.2f}")

        total = sum(result.expected_payoffs.values())
        lines.append(f"  总计: {total:.2f}")

        if "note" in result.convergence_info:
            lines.append("")
            lines.append(f"备注: {result.convergence_info['note']}")

        lines.append("=" * 60)

        return "\n".join(lines)