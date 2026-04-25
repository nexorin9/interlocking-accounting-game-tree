"""医联体结算博弈结构可视化系统 - 端到端演示.

演示完整流程：
1. 生成医院数据
2. 生成交易记录
3. 求解博弈均衡
4. 生成可视化图表
5. 生成分析报告
"""

import os
import sys
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.simulator.hospital_generator import HospitalGenerator
from src.simulator.transaction_generator import TransactionGenerator
from src.simulator.scenario_generator import GameScenarioGenerator
from src.solver.game_solver import GameEquilibriumSolver
from src.visualizer.game_tree import GameTreeVisualizer
from src.visualizer.sankey import SankeyVisualizer
from src.visualizer.report import ReportGenerator
from src.models.game_state import GameState, StrategyProfile
from src.models.strategy import Strategy, StrategyType


def run_demo(n_hospitals: int = 3, n_records: int = 50, scenario: str = "gaming"):
    """运行端到端演示.

    Args:
        n_hospitals: 医院数量
        n_records: 交易记录数量
        scenario: 场景类型 (normal/gaming/gaming_A/gaming_B/mixed)

    Returns:
        dict: 包含各输出文件路径的字典
    """
    print("=" * 60)
    print("医联体结算博弈结构可视化系统 - 端到端演示")
    print("=" * 60)
    print(f"\n配置: {n_hospitals}家医院, {n_records}条记录, 场景={scenario}")

    # 创建输出目录
    output_dir = project_root / "data" / f"demo_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n📁 输出目录: {output_dir}")

    # Step 1: 生成医院数据
    print("\n[Step 1/6] 生成医院数据...")
    hospital_gen = HospitalGenerator(seed=42)
    hospitals = hospital_gen.generate_hospitals(n_hospitals)
    print(f"   ✅ 生成 {len(hospitals)} 家医院:")
    for h in hospitals:
        print(f"      - {h.name} (ID: {h.id}, {h.bed_count}床)")

    # Step 2: 生成交易记录
    print("\n[Step 2/6] 生成交易记录...")
    tx_gen = TransactionGenerator(seed=42)
    transactions = tx_gen.generate_transactions(
        hospitals=hospitals,
        n_records=n_records,
        strategy_bias=None
    )

    # 根据场景注入博弈行为
    if scenario == "normal":
        pass  # 不注入博弈
    elif scenario == "gaming":
        transactions = tx_gen.inject_gaming(transactions, bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER)
    elif scenario == "gaming_A":
        transactions = tx_gen.inject_gaming(transactions, bias_factor=0.25, target_strategy=StrategyType.AGGRESSIVE_OVER)
    elif scenario == "gaming_B":
        transactions = tx_gen.inject_gaming(transactions, bias_factor=-0.15, target_strategy=StrategyType.MODERATE_UNDER)
    elif scenario == "mixed":
        mid = len(transactions) // 2
        tx_over = tx_gen.inject_gaming(transactions[:mid], bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER)
        tx_under = tx_gen.inject_gaming(transactions[mid:], bias_factor=-0.10, target_strategy=StrategyType.MODERATE_UNDER)
        transactions = tx_over + tx_under

    print(f"   ✅ 生成 {len(transactions)} 条交易记录")
    total_amount = sum(tx.recorded_amount for tx in transactions)
    total_gap = sum(tx.gap for tx in transactions)
    print(f"      总金额: {total_amount:.2f} 万元")
    print(f"      总缺口: {total_gap:.2f} 万元")

    # Step 3: 构建博弈状态
    print("\n[Step 3/6] 构建博弈状态...")
    game_id = f"game_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    game_state = GameState(
        id=game_id,
        name=f"{scenario}_scenario",
        hospitals=hospitals,
        transactions=transactions,
        round_number=1
    )

    # 设置策略配置
    profiles = []
    for h in hospitals:
        if scenario == "normal":
            strategy_type = StrategyType.TRUTHFUL
        elif scenario in ("gaming", "gaming_A"):
            strategy_type = StrategyType.MODERATE_OVER
        elif scenario == "gaming_B":
            strategy_type = StrategyType.MODERATE_UNDER
        else:  # mixed
            strategy_type = StrategyType.MODERATE_OVER

        strategy = Strategy.from_type(strategy_type, h.id)
        profile = StrategyProfile(
            hospital_id=h.id,
            strategy=strategy,
            payoff=h.base_payoff
        )
        profiles.append(profile)

    game_state.set_strategy_profile(profiles)
    print(f"   ✅ 博弈状态构建完成 (ID: {game_id})")

    # Step 4: 求解博弈均衡
    print("\n[Step 4/6] 求解博弈均衡...")
    solver = GameEquilibriumSolver()
    equilibrium_result = solver.solve(game_state)
    print(f"   ✅ 均衡求解完成")
    print(f"      均衡类型: {equilibrium_result.equilibrium_type}")
    print(f"      求解模式: {equilibrium_result.convergence_info.get('solver_mode', 'unknown')}")
    print(f"      均衡策略:")
    for sp in equilibrium_result.equilibrium_strategies:
        hospital = next((h for h in hospitals if h.id == sp.hospital_id), None)
        hospital_name = hospital.name if hospital else sp.hospital_id
        print(f"        - {hospital_name}: {sp.strategy.name}")

    # Step 5: 生成可视化图表
    print("\n[Step 5/6] 生成可视化图表...")

    # 博弈树
    tree_viz = GameTreeVisualizer()
    game_tree_fig = tree_viz.build_game_tree(game_state, equilibrium_result)
    tree_path = output_dir / "game_tree.html"
    tree_viz.export_html(game_tree_fig, str(tree_path))
    print(f"   ✅ 博弈树 → {tree_path}")

    # Sankey 图
    sankey_viz = SankeyVisualizer()
    sankey_fig = sankey_viz.build_sankey(game_state)
    sankey_path = output_dir / "sankey.html"
    sankey_viz.export_html(sankey_fig, str(sankey_path))
    print(f"   ✅ Sankey图 → {sankey_path}")

    # Step 6: 生成综合报告
    print("\n[Step 6/6] 生成综合分析报告...")
    report_gen = ReportGenerator(title=f"医联体结算博弈分析报告 - {scenario}")
    report_html = report_gen.generate_report(
        game_state=game_state,
        equilibrium_result=equilibrium_result,
        sankey_fig=sankey_fig,
        game_tree_fig=game_tree_fig
    )
    report_path = output_dir / "analysis_report.html"
    report_gen.export_html(report_html, str(report_path))
    print(f"   ✅ 分析报告 → {report_path}")

    # 保存场景数据 (JSON)
    scenario_gen = GameScenarioGenerator()
    scenario_path = output_dir / f"{game_id}.json"
    scenario_gen.save_scenario(game_state, str(scenario_path))
    print(f"   ✅ 场景数据 → {scenario_path}")

    # 输出汇总
    print("\n" + "=" * 60)
    print("端到端演示完成!")
    print("=" * 60)
    print(f"\n📊 博弈概况:")
    print(f"   参与医院: {len(hospitals)} 家")
    print(f"   交易记录: {len(transactions)} 条")
    print(f"   总交易金额: {total_amount:.2f} 万元")
    print(f"   总资金缺口: {total_gap:.2f} 万元")

    print(f"\n⚖️ 均衡结果:")
    print(f"   均衡类型: {equilibrium_result.equilibrium_type}")
    for sp in equilibrium_result.equilibrium_strategies:
        hospital = next((h for h in hospitals if h.id == sp.hospital_id), None)
        hospital_name = hospital.name if hospital else sp.hospital_id
        payoff = equilibrium_result.expected_payoffs.get(sp.hospital_id, sp.payoff)
        print(f"   - {hospital_name}: {sp.strategy.name} (收益: {payoff:.2f}万)")

    print(f"\n📁 输出文件:")
    print(f"   - 博弈树: {tree_path}")
    print(f"   - Sankey图: {sankey_path}")
    print(f"   - 分析报告: {report_path}")
    print(f"   - 场景数据: {scenario_path}")

    return {
        "output_dir": output_dir,
        "tree_path": tree_path,
        "sankey_path": sankey_path,
        "report_path": report_path,
        "scenario_path": scenario_path,
        "game_state": game_state,
        "equilibrium_result": equilibrium_result,
    }


def verify_outputs(result: dict):
    """验证输出文件.

    Args:
        result: run_demo 返回的结果字典

    Raises:
        AssertionError: 验证失败时
    """
    print("\n" + "=" * 60)
    print("验证输出文件...")
    print("=" * 60)

    files_to_check = [
        ("博弈树HTML", result["tree_path"]),
        ("Sankey图HTML", result["sankey_path"]),
        ("分析报告HTML", result["report_path"]),
        ("场景JSON", result["scenario_path"]),
    ]

    all_passed = True
    for name, path in files_to_check:
        if path.exists():
            size = path.stat().st_size
            print(f"   ✅ {name}: {path} ({size} bytes)")
        else:
            print(f"   ❌ {name}: {path} (不存在!)")
            all_passed = False

    if not all_passed:
        raise AssertionError("部分输出文件验证失败")

    # 验证HTML文件可读取且包含有效内容
    print("\n验证HTML文件内容...")
    for name, path in [("博弈树", result["tree_path"]), ("Sankey图", result["sankey_path"]), ("报告", result["report_path"])]:
        content = path.read_text(encoding="utf-8")
        assert len(content) > 100, f"{name} 文件过小"
        assert "<html" in content.lower(), f"{name} 不是有效的HTML"
        print(f"   ✅ {name}: 有效HTML ({len(content)} bytes)")

    print("\n所有验证通过!")


if __name__ == "__main__":
    # 运行演示
    result = run_demo(n_hospitals=3, n_records=50, scenario="gaming")

    # 验证输出
    verify_outputs(result)