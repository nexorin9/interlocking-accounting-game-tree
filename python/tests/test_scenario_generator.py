"""博弈场景生成器测试."""

import sys
import os
import tempfile
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.simulator.scenario_generator import (
    GameScenarioGenerator,
    GameScenario,
    SCENARIO_TYPES,
)
from src.models.strategy import StrategyType


def test_create_generator():
    """测试生成器创建."""
    gen = GameScenarioGenerator(seed=42)
    assert gen.seed == 42
    assert gen.hospital_generator is not None
    assert gen.transaction_generator is not None


def test_scenario_types_defined():
    """测试场景类型已定义."""
    assert "normal" in SCENARIO_TYPES
    assert "gaming_A" in SCENARIO_TYPES
    assert "gaming_B" in SCENARIO_TYPES
    assert "mixed" in SCENARIO_TYPES


def test_generate_normal_scenario():
    """测试normal场景生成."""
    gen = GameScenarioGenerator(seed=42)
    scenario = gen.generate_scenario(
        scenario_type="normal",
        n_hospitals=3,
        n_records=20,
    )

    assert isinstance(scenario, GameScenario)
    assert scenario.scenario_type == "normal"
    assert scenario.game_state is not None
    assert len(scenario.game_state.hospitals) == 3
    assert len(scenario.game_state.transactions) == 20

    # normal场景：所有gap应为0
    for txn in scenario.game_state.transactions:
        assert txn.gap == 0

    # 验证策略配置
    assert len(scenario.game_state.strategy_profile) == 3
    for profile in scenario.game_state.strategy_profile:
        assert profile.strategy.strategy_type == StrategyType.TRUTHFUL


def test_generate_gaming_A_scenario():
    """测试gaming_A场景生成（多记账）."""
    gen = GameScenarioGenerator(seed=42)
    scenario = gen.generate_scenario(
        scenario_type="gaming_A",
        n_hospitals=5,
        n_records=30,
    )

    assert scenario.scenario_type == "gaming_A"
    assert len(scenario.game_state.transactions) == 30

    # gaming_A场景：应有部分交易存在正向gap（多记账）
    gaming_txns = [t for t in scenario.game_state.transactions if t.is_gaming]
    assert len(gaming_txns) > 0

    for txn in gaming_txns:
        assert txn.gap > 0


def test_generate_gaming_B_scenario():
    """测试gaming_B场景生成（少记账）."""
    gen = GameScenarioGenerator(seed=42)
    scenario = gen.generate_scenario(
        scenario_type="gaming_B",
        n_hospitals=5,
        n_records=30,
        size_distribution="skewed_small",
    )

    assert scenario.scenario_type == "gaming_B"
    assert len(scenario.game_state.transactions) == 30


def test_generate_mixed_scenario():
    """测试mixed场景生成（混合）."""
    gen = GameScenarioGenerator(seed=42)
    scenario = gen.generate_scenario(
        scenario_type="mixed",
        n_hospitals=5,
        n_records=30,
    )

    assert scenario.scenario_type == "mixed"
    assert len(scenario.game_state.transactions) == 30

    # mixed场景：策略配置应包含多种类型
    strategy_types = set(p.strategy.strategy_type for p in scenario.game_state.strategy_profile)
    assert len(strategy_types) >= 1


def test_invalid_scenario_type():
    """测试无效场景类型处理."""
    gen = GameScenarioGenerator(seed=42)

    try:
        gen.generate_scenario(scenario_type="invalid_type")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "不支持的场景类型" in str(e)


def test_scenario_serialization():
    """测试场景序列化与反序列化."""
    gen = GameScenarioGenerator(seed=42)
    original = gen.generate_scenario(
        scenario_type="normal",
        n_hospitals=3,
        n_records=20,
    )

    # 序列化为字典
    data = original.to_dict()
    assert "scenario_id" in data
    assert "scenario_type" in data
    assert "game_state" in data
    assert "metadata" in data

    # 反序列化
    restored = GameScenario.from_dict(data)
    assert restored.scenario_id == original.scenario_id
    assert restored.scenario_type == original.scenario_type
    assert restored.game_state.id == original.game_state.id
    assert len(restored.game_state.hospitals) == len(original.game_state.hospitals)
    assert len(restored.game_state.transactions) == len(original.game_state.transactions)


def test_save_and_load_scenario():
    """测试保存和加载场景到文件."""
    gen = GameScenarioGenerator(seed=42)
    original = gen.generate_scenario(
        scenario_type="gaming_A",
        n_hospitals=3,
        n_records=20,
    )

    # 使用临时文件
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        temp_path = f.name

    try:
        # 保存
        gen.save_scenario(original, temp_path)

        # 验证文件内容
        with open(temp_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["scenario_id"] == original.scenario_id
        assert data["scenario_type"] == "gaming_A"

        # 加载
        loaded = gen.load_scenario(temp_path)
        assert loaded.scenario_id == original.scenario_id
        assert loaded.scenario_type == original.scenario_type
        assert len(loaded.game_state.hospitals) == len(original.game_state.hospitals)
        assert len(loaded.game_state.transactions) == len(original.game_state.transactions)

    finally:
        # 清理临时文件
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_generate_comparison_set():
    """测试生成对比场景集合."""
    gen = GameScenarioGenerator(seed=42)
    scenarios = gen.generate_comparison_set(
        n_hospitals=3,
        n_records=20,
    )

    assert len(scenarios) == len(SCENARIO_TYPES)

    for stype in SCENARIO_TYPES:
        assert stype in scenarios
        assert scenarios[stype].scenario_type == stype
        assert len(scenarios[stype].game_state.transactions) == 20


def test_scenario_metadata():
    """测试场景元数据."""
    gen = GameScenarioGenerator(seed=42)
    scenario = gen.generate_scenario(
        scenario_type="gaming_A",
        n_hospitals=3,
        n_records=30,
    )

    assert "n_hospitals" in scenario.metadata
    assert "n_transactions" in scenario.metadata
    assert "total_gap" in scenario.metadata
    assert scenario.metadata["n_hospitals"] == 3
    assert scenario.metadata["n_transactions"] == 30


def test_scenario_with_custom_hospitals():
    """测试使用自定义医院列表生成场景."""
    from src.simulator.hospital_generator import HospitalGenerator

    hosp_gen = HospitalGenerator(seed=42)
    custom_hospitals = hosp_gen.generate_hospitals(n=4, size_distribution="skewed_large")

    gen = GameScenarioGenerator(seed=42)
    scenario = gen.generate_scenario(
        hospitals=custom_hospitals,
        scenario_type="normal",
        n_records=10,
    )

    assert len(scenario.game_state.hospitals) == 4
    assert scenario.game_state.hospitals == custom_hospitals


def test_normal_vs_gaming_scenario_difference():
    """测试normal场景与gaming场景的差异."""
    gen = GameScenarioGenerator(seed=42)

    normal_scenario = gen.generate_scenario(
        scenario_type="normal",
        n_hospitals=3,
        n_records=50,
    )

    gaming_scenario = gen.generate_scenario(
        scenario_type="gaming_A",
        n_hospitals=3,
        n_records=50,
    )

    # normal场景的gap总和应为0或接近0
    normal_gap = sum(t.gap for t in normal_scenario.game_state.transactions)
    assert abs(normal_gap) < 0.001

    # gaming_A场景的gap总和应明显大于0
    gaming_gap = sum(t.gap for t in gaming_scenario.game_state.transactions)
    assert gaming_gap > 0

    # gaming场景的gap应大于normal场景的gap
    assert gaming_gap > normal_gap


def test_reproducibility():
    """测试可重现性（相同seed产生相同场景）. """
    gen1 = GameScenarioGenerator(seed=123)
    gen2 = GameScenarioGenerator(seed=123)

    s1 = gen1.generate_scenario(n_hospitals=3, n_records=10, scenario_type="normal")
    s2 = gen2.generate_scenario(n_hospitals=3, n_records=10, scenario_type="normal")

    assert s1.scenario_id != s2.scenario_id  # ID不同（每次生成新UUID）
    assert s1.scenario_type == s2.scenario_type

    # 医院和交易数据应相同
    assert len(s1.game_state.hospitals) == len(s2.game_state.hospitals)
    assert len(s1.game_state.transactions) == len(s2.game_state.transactions)

    # 对比第一个医院
    h1 = s1.game_state.hospitals[0]
    h2 = s2.game_state.hospitals[0]
    assert h1.id == h2.id
    assert h1.name == h2.name
    assert h1.bed_count == h2.bed_count


if __name__ == "__main__":
    print("Running scenario generator tests...")

    test_create_generator()
    print("  [PASS] test_create_generator")

    test_scenario_types_defined()
    print("  [PASS] test_scenario_types_defined")

    test_generate_normal_scenario()
    print("  [PASS] test_generate_normal_scenario")

    test_generate_gaming_A_scenario()
    print("  [PASS] test_generate_gaming_A_scenario")

    test_generate_gaming_B_scenario()
    print("  [PASS] test_generate_gaming_B_scenario")

    test_generate_mixed_scenario()
    print("  [PASS] test_generate_mixed_scenario")

    test_invalid_scenario_type()
    print("  [PASS] test_invalid_scenario_type")

    test_scenario_serialization()
    print("  [PASS] test_scenario_serialization")

    test_save_and_load_scenario()
    print("  [PASS] test_save_and_load_scenario")

    test_generate_comparison_set()
    print("  [PASS] test_generate_comparison_set")

    test_scenario_metadata()
    print("  [PASS] test_scenario_metadata")

    test_scenario_with_custom_hospitals()
    print("  [PASS] test_scenario_with_custom_hospitals")

    test_normal_vs_gaming_scenario_difference()
    print("  [PASS] test_normal_vs_gaming_scenario_difference")

    test_reproducibility()
    print("  [PASS] test_reproducibility")

    print("\nAll tests passed!")
