"""医联体结算博弈可视化系统 - 命令行入口.

用法:
    python -m src.cli --hospitals 3 --records 100 --scenario gaming --output ./output
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

# 导入核心模块
from src.simulator.hospital_generator import HospitalGenerator
from src.simulator.transaction_generator import TransactionGenerator
from src.simulator.scenario_generator import GameScenarioGenerator
from src.solver.game_solver import GameEquilibriumSolver
from src.visualizer.game_tree import GameTreeVisualizer
from src.visualizer.sankey import SankeyVisualizer
from src.visualizer.report import ReportGenerator


def parse_args():
    """解析命令行参数.

    Returns:
        argparse.Namespace: 解析后的参数
    """
    parser = argparse.ArgumentParser(
        description="医联体结算博弈结构可视化系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python -m src.cli --hospitals 3 --records 100 --scenario gaming --output ./output
    python -m src.cli --hospitals 5 --records 200 --scenario normal --output ./results
        """
    )

    parser.add_argument(
        "--hospitals",
        type=int,
        default=3,
        help="参与博弈的医院数量 (默认: 3)"
    )

    parser.add_argument(
        "--records",
        type=int,
        default=100,
        help="生成的交易记录数量 (默认: 100)"
    )

    parser.add_argument(
        "--scenario",
        type=str,
        choices=["normal", "gaming", "gaming_A", "gaming_B", "mixed"],
        default="gaming",
        help="博弈场景类型 (默认: gaming)"
    )

    parser.add_argument(
        "--output",
        type=str,
        default="./output",
        help="输出目录路径 (默认: ./output)"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="随机种子 (默认: 无, 用于重现)"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="显示详细输出"
    )

    return parser.parse_args()


def validate_args(args):
    """验证命令行参数.

    Args:
        args: 命令行参数对象

    Raises:
        ValueError: 参数验证失败时
    """
    if args.hospitals < 2:
        raise ValueError("医院数量至少为2")

    if args.records < 1:
        raise ValueError("交易记录数量至少为1")

    valid_scenarios = ["normal", "gaming", "gaming_A", "gaming_B", "mixed"]
    if args.scenario not in valid_scenarios:
        raise ValueError(f"场景类型必须是以下之一: {', '.join(valid_scenarios)}")

    # 确保输出目录有效
    output_path = Path(args.output)
    if output_path.exists() and not output_path.is_dir():
        raise ValueError(f"输出路径已存在但不是目录: {args.output}")


def create_output_dirs(output_dir):
    """创建输出目录结构.

    Args:
        output_dir: 根输出目录

    Returns:
        dict: 各子目录路径
    """
    output_path = Path(output_dir)
    dirs = {
        "root": output_path,
        "scenarios": output_path / "scenarios",
        "reports": output_path / "reports",
        "logs": output_path / "logs",
    }

    for dir_path in dirs.values():
        dir_path.mkdir(parents=True, exist_ok=True)

    return dirs


def generate_hospitals(n_hospitals, seed=None):
    """生成医院数据.

    Args:
        n_hospitals: 医院数量
        seed: 随机种子

    Returns:
        list: Hospital 对象列表
    """
    generator = HospitalGenerator(seed=seed)
    hospitals = generator.generate_hospitals(n_hospitals)
    return hospitals


def generate_transactions(hospitals, n_records, scenario, seed=None):
    """生成交易记录.

    Args:
        hospitals: 医院列表
        n_records: 交易记录数量
        scenario: 场景类型
        seed: 随机种子

    Returns:
        list: TransactionRecord 对象列表
    """
    from src.models.strategy import StrategyType

    generator = TransactionGenerator(seed=seed)

    # 生成基础交易（正常结算）
    transactions = generator.generate_transactions(
        hospitals=hospitals,
        n_records=n_records,
        strategy_bias=None  # 不使用预设策略偏差
    )

    # 根据场景注入博弈行为
    if scenario == "normal":
        pass  # 不注入博弈
    elif scenario == "gaming":
        # 适度多记账
        transactions = generator.inject_gaming(transactions, bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER)
    elif scenario == "gaming_A":
        # 激进多记账
        transactions = generator.inject_gaming(transactions, bias_factor=0.25, target_strategy=StrategyType.AGGRESSIVE_OVER)
    elif scenario == "gaming_B":
        # 适度少记账
        transactions = generator.inject_gaming(transactions, bias_factor=-0.15, target_strategy=StrategyType.MODERATE_UNDER)
    elif scenario == "mixed":
        # 混合场景：通过inject_gaming处理
        # 一半用多记账，一半用少记账
        mid = len(transactions) // 2
        tx_over = generator.inject_gaming(transactions[:mid], bias_factor=0.15, target_strategy=StrategyType.MODERATE_OVER)
        tx_under = generator.inject_gaming(transactions[mid:], bias_factor=-0.10, target_strategy=StrategyType.MODERATE_UNDER)
        transactions = tx_over + tx_under

    return transactions


def solve_game(hospitals, transactions):
    """求解博弈均衡.

    Args:
        hospitals: 医院列表
        transactions: 交易记录列表

    Returns:
        EquilibriumResult: 均衡结果
    """
    # 构建博弈状态
    from src.models.game_state import GameState, StrategyProfile
    from src.models.strategy import Strategy, StrategyType

    game_state = GameState(
        id=f"game_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        name="medical_alliance_game",
        hospitals=hospitals,
        transactions=transactions,
        round_number=1
    )

    # 设置策略配置
    profiles = []
    for h in hospitals:
        # 根据场景选择策略
        if "gaming" in game_state.name.lower():
            if "A" in game_state.name:
                strategy_type = StrategyType.AGGRESSIVE_OVER
            elif "B" in game_state.name:
                strategy_type = StrategyType.MODERATE_UNDER
            else:
                strategy_type = StrategyType.MODERATE_OVER
        elif "mixed" in game_state.name.lower():
            strategy_type = StrategyType.MODERATE_OVER
        else:
            strategy_type = StrategyType.TRUTHFUL

        strategy = Strategy.from_type(strategy_type, h.id)
        profile = StrategyProfile(
            hospital_id=h.id,
            strategy=strategy,
            payoff=h.base_payoff
        )
        profiles.append(profile)

    game_state.set_strategy_profile(profiles)

    # 求解均衡
    solver = GameEquilibriumSolver()
    result = solver.solve(game_state)

    return game_state, result


def generate_visualizations(game_state, equilibrium_result, output_dirs):
    """生成可视化图表.

    Args:
        game_state: 博弈状态
        equilibrium_result: 均衡结果
        output_dirs: 输出目录字典

    Returns:
        tuple: (game_tree_fig, sankey_fig)
    """
    # 博弈树可视化
    tree_viz = GameTreeVisualizer()
    game_tree_fig = tree_viz.build_game_tree(game_state, equilibrium_result)
    tree_path = output_dirs["reports"] / "game_tree.html"
    tree_viz.export_html(game_tree_fig, str(tree_path))

    # Sankey 资金流向图
    sankey_viz = SankeyVisualizer()
    sankey_fig = sankey_viz.build_sankey(game_state)
    sankey_path = output_dirs["reports"] / "sankey.html"
    sankey_viz.export_html(sankey_fig, str(sankey_path))

    return game_tree_fig, sankey_fig


def generate_report(game_state, equilibrium_result, game_tree_fig, sankey_fig, output_dirs):
    """生成综合分析报告.

    Args:
        game_state: 博弈状态
        equilibrium_result: 均衡结果
        game_tree_fig: 博弈树图表
        sankey_fig: Sankey 图表
        output_dirs: 输出目录字典

    Returns:
        str: 报告文件路径
    """
    report_gen = ReportGenerator(title=f"医联体结算博弈分析报告 - {game_state.name}")
    report_html = report_gen.generate_report(
        game_state=game_state,
        equilibrium_result=equilibrium_result,
        sankey_fig=sankey_fig,
        game_tree_fig=game_tree_fig
    )

    report_path = output_dirs["reports"] / "analysis_report.html"
    report_gen.export_html(report_html, str(report_path))

    return report_path


def save_scenario(game_state, output_dirs):
    """保存场景数据.

    Args:
        game_state: 博弈状态
        output_dirs: 输出目录字典

    Returns:
        str: 场景文件路径
    """
    scenario_gen = GameScenarioGenerator()
    scenario_path = output_dirs["scenarios"] / f"{game_state.id}.json"
    scenario_gen.save_scenario(game_state, str(scenario_path))

    return scenario_path


def print_summary(hospitals, transactions, equilibrium_result, output_dirs, verbose=False):
    """打印结果摘要.

    Args:
        hospitals: 医院列表
        transactions: 交易记录列表
        equilibrium_result: 均衡结果
        output_dirs: 输出目录字典
        verbose: 是否显示详细信息
    """
    print("\n" + "=" * 60)
    print("医联体结算博弈分析完成")
    print("=" * 60)

    print(f"\n📊 博弈概况:")
    print(f"   参与医院: {len(hospitals)} 家")
    print(f"   交易记录: {len(transactions)} 条")
    total_amount = sum(tx.recorded_amount for tx in transactions)
    print(f"   总交易金额: {total_amount:.2f} 万元")

    print(f"\n⚖️ 均衡结果:")
    print(f"   均衡类型: {equilibrium_result.equilibrium_type}")
    for sp in equilibrium_result.equilibrium_strategies:
        hospital = next((h for h in hospitals if h.id == sp.hospital_id), None)
        hospital_name = hospital.name if hospital else sp.hospital_id
        print(f"   - {hospital_name}: {sp.strategy.label} (收益: {sp.payoff:.2f})")

    print(f"\n📁 输出文件:")
    print(f"   - 博弈树: {output_dirs['reports'] / 'game_tree.html'}")
    print(f"   - Sankey图: {output_dirs['reports'] / 'sankey.html'}")
    print(f"   - 分析报告: {output_dirs['reports'] / 'analysis_report.html'}")
    scenario_file = f"{hospital.id}.json" if hospitals else "game.json"
    print(f"   - 场景数据: {output_dirs['scenarios'] / scenario_file}")

    if verbose:
        print(f"\n📋 均衡详情:")
        for hospital_id, payoff in equilibrium_result.expected_payoffs.items():
            hospital = next((h for h in hospitals if h.id == hospital_id), None)
            hospital_name = hospital.name if hospital else hospital_id
            print(f"   {hospital_name}: 期望收益 {payoff:.2f} 万元")


def main():
    """主函数 -  orchestrate 全流程."""
    # 解析参数
    args = parse_args()

    # 验证参数
    try:
        validate_args(args)
    except ValueError as e:
        print(f"参数错误: {e}", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"开始生成博弈场景...")
        print(f"  医院数量: {args.hospitals}")
        print(f"  交易记录: {args.records}")
        print(f"  场景类型: {args.scenario}")
        print(f"  输出目录: {args.output}")

    # 创建输出目录
    output_dirs = create_output_dirs(args.output)

    # 生成医院数据
    if args.verbose:
        print("\n[1/6] 生成医院数据...")
    hospitals = generate_hospitals(args.hospitals, seed=args.seed)

    # 生成交易记录
    if args.verbose:
        print("[2/6] 生成交易记录...")
    transactions = generate_transactions(
        hospitals,
        args.records,
        args.scenario,
        seed=args.seed
    )

    # 求解博弈
    if args.verbose:
        print("[3/6] 求解博弈均衡...")
    game_state, equilibrium_result = solve_game(hospitals, transactions)

    # 生成可视化
    if args.verbose:
        print("[4/6] 生成可视化图表...")
    game_tree_fig, sankey_fig = generate_visualizations(
        game_state, equilibrium_result, output_dirs
    )

    # 生成报告
    if args.verbose:
        print("[5/6] 生成分析报告...")
    report_path = generate_report(
        game_state, equilibrium_result,
        game_tree_fig, sankey_fig, output_dirs
    )

    # 保存场景
    if args.verbose:
        print("[6/6] 保存场景数据...")
    scenario_path = save_scenario(game_state, output_dirs)

    # 打印摘要
    print_summary(hospitals, transactions, equilibrium_result, output_dirs, verbose=args.verbose)

    if args.verbose:
        print(f"\n✅ 所有输出已保存到: {args.output}")


if __name__ == "__main__":
    main()