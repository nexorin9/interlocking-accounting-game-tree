"""可视化模块测试."""

import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.visualizer.game_tree import GameTreeVisualizer
from src.visualizer.sankey import SankeyVisualizer
from src.visualizer.report import ReportGenerator


def test_game_tree_visualizer():
    """测试博弈树可视化器."""
    print("测试 GameTreeVisualizer...")
    viz = GameTreeVisualizer()
    fig = viz.create_minimal_tree()
    assert fig is not None, "博弈树创建失败"
    assert len(fig.data) > 0, "博弈树无数据"
    print("  ✓ 最小博弈树创建成功")

    # 测试导出
    test_html = "test_game_tree.html"
    viz.export_html(fig, test_html)
    assert os.path.exists(test_html), "博弈树 HTML 导出失败"
    os.remove(test_html)
    print("  ✓ 博弈树导出成功")


def test_sankey_visualizer():
    """测试 Sankey 可视化器."""
    print("测试 SankeyVisualizer...")
    viz = SankeyVisualizer()
    fig = viz.create_minimal_sankey()
    assert fig is not None, "Sankey 图创建失败"
    assert len(fig.data) > 0, "Sankey 图无数据"
    print("  ✓ 最小 Sankey 图创建成功")

    # 测试导出
    test_html = "test_sankey.html"
    viz.export_html(fig, test_html)
    assert os.path.exists(test_html), "Sankey HTML 导出失败"
    os.remove(test_html)
    print("  ✓ Sankey 导出成功")


def test_report_generator():
    """测试报告生成器."""
    print("测试 ReportGenerator...")
    gen = ReportGenerator(title="测试报告")
    assert gen is not None, "报告生成器创建失败"
    assert gen.title == "测试报告", "标题设置失败"
    print("  ✓ 报告生成器初始化成功")


def test_visualizer_imports():
    """测试可视化模块导入."""
    print("测试可视化模块导入...")
    from src.visualizer import GameTreeVisualizer, SankeyVisualizer, ReportGenerator
    assert GameTreeVisualizer is not None, "导入失败"
    assert SankeyVisualizer is not None, "导入失败"
    assert ReportGenerator is not None, "导入失败"
    print("  ✓ 所有可视化模块导入成功")


if __name__ == "__main__":
    print("=" * 50)
    print("可视化模块测试")
    print("=" * 50)

    test_visualizer_imports()
    test_game_tree_visualizer()
    test_sankey_visualizer()
    test_report_generator()

    print("=" * 50)
    print("所有测试通过!")
    print("=" * 50)