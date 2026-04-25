"""端到端集成测试.

测试完整流程：
1. 生成医院数据
2. 生成交易记录
3. 求解博弈均衡
4. 生成可视化图表
5. 生成分析报告
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from src.simulator.hospital_generator import HospitalGenerator
from src.simulator.transaction_generator import TransactionGenerator
from src.simulator.scenario_generator import GameScenarioGenerator
from src.solver.game_solver import GameEquilibriumSolver
from src.visualizer.game_tree import GameTreeVisualizer
from src.visualizer.sankey import SankeyVisualizer
from src.visualizer.report import ReportGenerator
from src.models.game_state import GameState, StrategyProfile
from src.models.strategy import Strategy, StrategyType


class TestEndToEnd:
    """端到端流程测试."""

    @pytest.fixture
    def temp_output_dir(self):
        """创建临时输出目录."""
        temp_dir = tempfile.mkdtemp(prefix="e2e_test_")
        yield Path(temp_dir)
        # 清理
        if Path(temp_dir).exists():
            shutil.rmtree(temp_dir)

    def test_complete_flow_gaming_scenario(self, temp_output_dir):
        """测试完整流程 - gaming场景."""
        n_hospitals = 3
        n_records = 30

        # Step 1: 生成医院数据
        hospital_gen = HospitalGenerator(seed=42)
        hospitals = hospital_gen.generate_hospitals(n_hospitals)
        assert len(hospitals) == n_hospitals
        assert all(h.id.startswith("H") for h in hospitals)

        # Step 2: 生成交易记录
        tx_gen = TransactionGenerator(seed=42)
        transactions = tx_gen.generate_transactions(
            hospitals=hospitals,
            n_records=n_records,
            strategy_bias=None
        )
        transactions = tx_gen.inject_gaming(
            transactions, bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER
        )
        assert len(transactions) == n_records
        assert all(tx.gap != 0 for tx in transactions if tx.is_gaming)

        # Step 3: 构建博弈状态
        game_state = GameState(
            id="e2e_test_game",
            name="gaming_scenario",
            hospitals=hospitals,
            transactions=transactions,
            round_number=1
        )

        # 设置策略配置
        profiles = []
        for h in hospitals:
            strategy = Strategy.from_type(StrategyType.MODERATE_OVER, h.id)
            profile = StrategyProfile(
                hospital_id=h.id,
                strategy=strategy,
                payoff=h.base_payoff
            )
            profiles.append(profile)
        game_state.set_strategy_profile(profiles)
        assert len(game_state.strategy_profile) == n_hospitals

        # Step 4: 求解博弈均衡
        solver = GameEquilibriumSolver()
        equilibrium_result = solver.solve(game_state)
        assert equilibrium_result is not None
        assert equilibrium_result.equilibrium_type in ["pure", "mixed", "approximate"]
        assert len(equilibrium_result.equilibrium_strategies) == n_hospitals

        # Step 5: 生成可视化图表
        tree_viz = GameTreeVisualizer()
        game_tree_fig = tree_viz.build_game_tree(game_state, equilibrium_result)
        assert game_tree_fig is not None

        sankey_viz = SankeyVisualizer()
        sankey_fig = sankey_viz.build_sankey(game_state)
        assert sankey_fig is not None

        # Step 6: 生成报告
        report_gen = ReportGenerator(title="E2E测试报告")
        report_html = report_gen.generate_report(
            game_state=game_state,
            equilibrium_result=equilibrium_result,
            sankey_fig=sankey_fig,
            game_tree_fig=game_tree_fig
        )
        assert report_html is not None
        assert "<html" in report_html.lower()

        # Step 7: 导出文件
        tree_path = temp_output_dir / "game_tree.html"
        sankey_path = temp_output_dir / "sankey.html"
        report_path = temp_output_dir / "analysis_report.html"
        scenario_path = temp_output_dir / "scenario.json"

        tree_viz.export_html(game_tree_fig, str(tree_path))
        sankey_viz.export_html(sankey_fig, str(sankey_path))
        report_gen.export_html(report_html, str(report_path))

        scenario_gen = GameScenarioGenerator()
        scenario_gen.save_scenario(game_state, str(scenario_path))

        # 验证文件存在
        assert tree_path.exists(), f"博弈树HTML未生成: {tree_path}"
        assert sankey_path.exists(), f"Sankey图HTML未生成: {sankey_path}"
        assert report_path.exists(), f"分析报告HTML未生成: {report_path}"
        assert scenario_path.exists(), f"场景JSON未生成: {scenario_path}"

        # 验证HTML内容
        tree_content = tree_path.read_text(encoding="utf-8")
        assert len(tree_content) > 1000, "博弈树HTML内容过小"
        assert "<html" in tree_content.lower(), "博弈树不是有效HTML"

        sankey_content = sankey_path.read_text(encoding="utf-8")
        assert len(sankey_content) > 1000, "Sankey图HTML内容过小"
        assert "<html" in sankey_content.lower(), "Sankey图不是有效HTML"

        report_content = report_path.read_text(encoding="utf-8")
        assert len(report_content) > 500, "分析报告HTML内容过小"
        assert "<html" in report_content.lower(), "分析报告不是有效HTML"

        # 验证JSON内容
        import json
        scenario_data = json.loads(scenario_path.read_text(encoding="utf-8"))
        assert scenario_data["id"] == "e2e_test_game"
        assert len(scenario_data["hospitals"]) == n_hospitals
        assert len(scenario_data["transactions"]) == n_records

    def test_complete_flow_normal_scenario(self, temp_output_dir):
        """测试完整流程 - normal场景."""
        n_hospitals = 3
        n_records = 20

        # 生成数据
        hospital_gen = HospitalGenerator(seed=123)
        hospitals = hospital_gen.generate_hospitals(n_hospitals)

        tx_gen = TransactionGenerator(seed=123)
        transactions = tx_gen.generate_transactions(
            hospitals=hospitals,
            n_records=n_records,
            strategy_bias=None
        )
        # normal场景不注入博弈

        # 构建博弈状态
        game_state = GameState(
            id="e2e_normal_test",
            name="normal_scenario",
            hospitals=hospitals,
            transactions=transactions,
            round_number=1
        )

        profiles = []
        for h in hospitals:
            strategy = Strategy.from_type(StrategyType.TRUTHFUL, h.id)
            profile = StrategyProfile(
                hospital_id=h.id,
                strategy=strategy,
                payoff=h.base_payoff
            )
            profiles.append(profile)
        game_state.set_strategy_profile(profiles)

        # 求解
        solver = GameEquilibriumSolver()
        equilibrium_result = solver.solve(game_state)
        assert equilibrium_result is not None

        # 生成可视化
        tree_viz = GameTreeVisualizer()
        sankey_viz = SankeyVisualizer()

        game_tree_fig = tree_viz.build_game_tree(game_state, equilibrium_result)
        sankey_fig = sankey_viz.build_sankey(game_state)

        assert game_tree_fig is not None
        assert sankey_fig is not None

        # 导出文件
        tree_path = temp_output_dir / "normal_game_tree.html"
        sankey_path = temp_output_dir / "normal_sankey.html"

        tree_viz.export_html(game_tree_fig, str(tree_path))
        sankey_viz.export_html(sankey_fig, str(sankey_path))

        assert tree_path.exists()
        assert sankey_path.exists()

        # normal场景的缺口应该较小
        total_gap = abs(game_state.get_total_gap())
        total_amount = sum(tx.actual_amount for tx in game_state.transactions)
        gap_ratio = total_gap / total_amount if total_amount > 0 else 0
        assert gap_ratio < 0.05, "normal场景应该有较小的结算缺口"

    def test_complete_flow_mixed_scenario(self, temp_output_dir):
        """测试完整流程 - mixed场景."""
        n_hospitals = 3
        n_records = 40

        hospital_gen = HospitalGenerator(seed=999)
        hospitals = hospital_gen.generate_hospitals(n_hospitals)

        tx_gen = TransactionGenerator(seed=999)
        transactions = tx_gen.generate_transactions(
            hospitals=hospitals,
            n_records=n_records,
            strategy_bias=None
        )

        # mixed场景：部分多记账，部分少记账
        mid = len(transactions) // 2
        tx_over = tx_gen.inject_gaming(
            transactions[:mid], bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER
        )
        tx_under = tx_gen.inject_gaming(
            transactions[mid:], bias_factor=-0.10, target_strategy=StrategyType.MODERATE_UNDER
        )
        transactions = tx_over + tx_under

        game_state = GameState(
            id="e2e_mixed_test",
            name="mixed_scenario",
            hospitals=hospitals,
            transactions=transactions,
            round_number=1
        )

        profiles = []
        for h in hospitals:
            strategy = Strategy.from_type(StrategyType.MODERATE_OVER, h.id)
            profile = StrategyProfile(
                hospital_id=h.id,
                strategy=strategy,
                payoff=h.base_payoff
            )
            profiles.append(profile)
        game_state.set_strategy_profile(profiles)

        solver = GameEquilibriumSolver()
        equilibrium_result = solver.solve(game_state)

        assert equilibrium_result is not None
        assert equilibrium_result.equilibrium_type in ["pure", "mixed", "approximate"]

    def test_scenario_serialization_roundtrip(self, temp_output_dir):
        """测试场景数据序列化与反序列化."""
        # 使用 GameScenarioGenerator.generate_scenario 创建正确的 GameScenario 对象
        scenario_gen = GameScenarioGenerator(seed=555)
        scenario = scenario_gen.generate_scenario(
            n_hospitals=2,
            n_records=10,
            scenario_type="gaming_A"
        )

        # 保存
        scenario_path = temp_output_dir / "roundtrip.json"
        scenario_gen.save_scenario(scenario, str(scenario_path))

        # 加载
        loaded_scenario = scenario_gen.load_scenario(str(scenario_path))

        assert loaded_scenario.scenario_id == scenario.scenario_id
        assert loaded_scenario.scenario_type == scenario.scenario_type
        assert len(loaded_scenario.game_state.hospitals) == len(scenario.game_state.hospitals)
        assert len(loaded_scenario.game_state.transactions) == len(scenario.game_state.transactions)

    def test_cli_integration(self, temp_output_dir):
        """测试CLI模块集成."""
        # 测试CLI模块可以正确初始化
        from src.cli import create_output_dirs, validate_args, parse_args
        from argparse import Namespace

        # 测试输出目录创建
        dirs = create_output_dirs(temp_output_dir)
        assert dirs["root"] == temp_output_dir
        assert dirs["scenarios"].exists()
        assert dirs["reports"].exists()
        assert dirs["logs"].exists()

        # 测试参数验证
        valid_args = Namespace(
            hospitals=3,
            records=100,
            scenario="gaming",
            output=str(temp_output_dir),
            seed=None,
            verbose=False
        )
        validate_args(valid_args)  # 不应抛出异常

        # 测试无效参数
        invalid_args = Namespace(
            hospitals=1,  # 太少
            records=100,
            scenario="gaming",
            output=str(temp_output_dir),
            seed=None,
            verbose=False
        )
        with pytest.raises(ValueError):
            validate_args(invalid_args)


class TestVisualizationOutputs:
    """可视化输出测试."""

    def test_game_tree_contains_equilibrium_info(self):
        """验证博弈树包含均衡信息."""
        hospital_gen = HospitalGenerator(seed=777)
        hospitals = hospital_gen.generate_hospitals(2)

        tx_gen = TransactionGenerator(seed=777)
        transactions = tx_gen.generate_transactions(
            hospitals=hospitals,
            n_records=10,
            strategy_bias=None
        )

        game_state = GameState(
            id="viz_test",
            name="test",
            hospitals=hospitals,
            transactions=transactions,
            round_number=1
        )

        profiles = []
        for h in hospitals:
            strategy = Strategy.from_type(StrategyType.TRUTHFUL, h.id)
            profile = StrategyProfile(
                hospital_id=h.id,
                strategy=strategy,
                payoff=h.base_payoff
            )
            profiles.append(profile)
        game_state.set_strategy_profile(profiles)

        solver = GameEquilibriumSolver()
        equilibrium_result = solver.solve(game_state)

        tree_viz = GameTreeVisualizer()
        fig = tree_viz.build_game_tree(game_state, equilibrium_result)

        # 验证图表数据
        assert len(fig.data) > 0
        # 验证布局
        assert fig.layout.title.text is not None

    def test_sankey_contains_hospital_nodes(self):
        """验证Sankey图包含医院节点."""
        hospital_gen = HospitalGenerator(seed=888)
        hospitals = hospital_gen.generate_hospitals(3)

        tx_gen = TransactionGenerator(seed=888)
        transactions = tx_gen.generate_transactions(
            hospitals=hospitals,
            n_records=15,
            strategy_bias=None
        )

        game_state = GameState(
            id="sankey_test",
            name="test",
            hospitals=hospitals,
            transactions=transactions,
            round_number=1
        )

        sankey_viz = SankeyVisualizer()
        fig = sankey_viz.build_sankey(game_state)

        # 验证Sankey数据
        assert len(fig.data) > 0
        sankey_data = fig.data[0]
        assert hasattr(sankey_data, 'node')
        assert hasattr(sankey_data, 'link')
        # 验证节点标签数量与医院数量一致
        assert len(sankey_data.node.label) == len(hospitals)


class TestEquilibriumSolving:
    """均衡求解测试."""

    def test_all_scenarios_produce_equilibrium(self):
        """验证所有场景类型都能产生均衡结果."""
        scenarios = ["normal", "gaming", "mixed"]
        n_hospitals = 3
        n_records = 20

        for scenario in scenarios:
            hospital_gen = HospitalGenerator(seed=111)
            hospitals = hospital_gen.generate_hospitals(n_hospitals)

            tx_gen = TransactionGenerator(seed=111)
            transactions = tx_gen.generate_transactions(
                hospitals=hospitals,
                n_records=n_records,
                strategy_bias=None
            )

            if scenario == "gaming":
                transactions = tx_gen.inject_gaming(
                    transactions, bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER
                )
            elif scenario == "mixed":
                mid = len(transactions) // 2
                tx_over = tx_gen.inject_gaming(
                    transactions[:mid], bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER
                )
                tx_under = tx_gen.inject_gaming(
                    transactions[mid:], bias_factor=-0.10, target_strategy=StrategyType.MODERATE_UNDER
                )
                transactions = tx_over + tx_under

            game_state = GameState(
                id=f"test_{scenario}",
                name=f"{scenario}_scenario",
                hospitals=hospitals,
                transactions=transactions,
                round_number=1
            )

            profiles = []
            for h in hospitals:
                strategy_type = StrategyType.TRUTHFUL if scenario == "normal" else StrategyType.MODERATE_OVER
                strategy = Strategy.from_type(strategy_type, h.id)
                profile = StrategyProfile(
                    hospital_id=h.id,
                    strategy=strategy,
                    payoff=h.base_payoff
                )
                profiles.append(profile)
            game_state.set_strategy_profile(profiles)

            solver = GameEquilibriumSolver()
            result = solver.solve(game_state)

            assert result is not None, f"场景 {scenario} 未产生结果"
            assert result.equilibrium_type in ["pure", "mixed", "approximate"]
            assert len(result.equilibrium_strategies) == n_hospitals


if __name__ == "__main__":
    pytest.main([__file__, "-v"])