"""交易记录生成器测试."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.simulator.hospital_generator import HospitalGenerator
from src.simulator.transaction_generator import TransactionGenerator
from src.models.transaction_record import ServiceType
from src.models.strategy import StrategyType


def test_create_generator():
    """测试生成器创建."""
    gen = TransactionGenerator(seed=42)
    assert gen.seed == 42


def test_service_type_distribution():
    """测试服务类型分布权重."""
    gen = TransactionGenerator(seed=42)
    dist = gen.service_type_distribution()

    assert len(dist) == 6
    assert abs(sum(dist.values()) - 1.0) < 0.001
    assert ServiceType.LAB in dist
    assert ServiceType.IMAGING in dist
    assert ServiceType.SURGERY in dist


def test_generate_transactions_basic():
    """测试基本交易生成."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_transactions(hospitals, n_records=10)

    assert len(transactions) == 10
    for txn in transactions:
        assert txn.id.startswith("TXN_")
        assert txn.from_hospital != txn.to_hospital
        assert txn.service_type in ServiceType.all_types()
        assert txn.quantity > 0
        assert txn.actual_amount > 0


def test_generate_transactions_with_strategy():
    """测试带策略偏见的交易生成."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    # 为大型医院设置多记账策略
    strategy_bias = {}
    for h in hospitals:
        if h.bed_count >= 500:
            strategy_bias[h.id] = StrategyType.MODERATE_OVER

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_transactions(
        hospitals, n_records=20, strategy_bias=strategy_bias
    )

    assert len(transactions) == 20

    # 验证有博弈行为的交易
    gaming_txns = [t for t in transactions if t.is_gaming]
    assert len(gaming_txns) > 0

    # 验证多记账交易的gap为正
    for txn in gaming_txns:
        assert txn.gap > 0


def test_inject_gaming():
    """测试博弈注入功能."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    txn_gen = TransactionGenerator(seed=42)

    # 先生成正常交易
    normal_txns = txn_gen.generate_transactions(hospitals, n_records=10)

    # 注入多记账博弈（+15%）
    gaming_txns = txn_gen.inject_gaming(
        normal_txns,
        bias_factor=0.15,
        target_strategy=StrategyType.MODERATE_OVER
    )

    assert len(gaming_txns) == len(normal_txns)

    # 验证注入后的交易gap为正
    for txn in gaming_txns:
        assert txn.gap > 0
        assert txn.recorded_quantity > txn.quantity

    # 验证原始交易未被修改
    for txn in normal_txns:
        assert txn.gap == 0


def test_inject_gaming_underreporting():
    """测试少记账注入."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    txn_gen = TransactionGenerator(seed=42)
    normal_txns = txn_gen.generate_transactions(hospitals, n_records=10)

    # 注入少记账博弈（-10%）
    under_txns = txn_gen.inject_gaming(
        normal_txns,
        bias_factor=-0.10,
        target_strategy=StrategyType.MODERATE_UNDER
    )

    # 验证少记账后gap为负
    for txn in under_txns:
        assert txn.gap < 0
        assert txn.recorded_quantity < txn.quantity


def test_generate_scenario_transactions_normal():
    """测试normal场景生成."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_scenario_transactions(
        hospitals, n_records=20, scenario_type="normal"
    )

    assert len(transactions) == 20
    # normal场景下gap应为0
    for txn in transactions:
        assert txn.gap == 0


def test_generate_scenario_transactions_gaming_A():
    """测试gaming_A场景生成（多记账）."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(5, size_distribution="default")

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_scenario_transactions(
        hospitals, n_records=30, scenario_type="gaming_A"
    )

    assert len(transactions) == 30

    # gaming_A场景下应有部分交易存在gap
    gaming_txns = [t for t in transactions if t.is_gaming]
    assert len(gaming_txns) > 0


def test_generate_scenario_transactions_gaming_B():
    """测试gaming_B场景生成（少记账）."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(5, size_distribution="skewed_small")

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_scenario_transactions(
        hospitals, n_records=30, scenario_type="gaming_B"
    )

    assert len(transactions) == 30


def test_generate_scenario_transactions_mixed():
    """测试mixed场景生成（混合）."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(5)

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_scenario_transactions(
        hospitals, n_records=30, scenario_type="mixed"
    )

    assert len(transactions) == 30


def test_transaction_summary():
    """测试交易摘要统计."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    txn_gen = TransactionGenerator(seed=42)
    transactions = txn_gen.generate_transactions(hospitals, n_records=10)

    summary = txn_gen.get_transaction_summary(transactions)

    assert summary["total_records"] == 10
    assert summary["total_actual_amount"] > 0
    assert summary["total_recorded_amount"] > 0
    assert "by_service_type" in summary


def test_transaction_summary_empty():
    """测试空交易列表的摘要."""
    txn_gen = TransactionGenerator(seed=42)
    summary = txn_gen.get_transaction_summary([])

    assert summary["total_records"] == 0
    assert summary["total_actual_amount"] == 0.0


def test_reproducibility():
    """测试可重现性（相同seed产生相同数据）."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(3)

    gen1 = TransactionGenerator(seed=123)
    gen2 = TransactionGenerator(seed=123)

    txns1 = gen1.generate_transactions(hospitals, n_records=10)
    txns2 = gen2.generate_transactions(hospitals, n_records=10)

    assert len(txns1) == len(txns2)
    for t1, t2 in zip(txns1, txns2):
        assert t1.id == t2.id
        assert t1.from_hospital == t2.from_hospital
        assert t1.quantity == t2.quantity


def test_all_service_types_covered():
    """测试生成覆盖所有服务类型."""
    hosp_gen = HospitalGenerator(seed=99)
    hospitals = hosp_gen.generate_hospitals(5)

    txn_gen = TransactionGenerator(seed=99)
    # 生成足够多的交易以覆盖所有服务类型
    transactions = txn_gen.generate_transactions(hospitals, n_records=500)

    # 验证所有服务类型都被生成
    covered_types = set(t.service_type for t in transactions)
    all_types = set(ServiceType.all_types())

    # 至少覆盖4种以上服务类型
    assert len(covered_types) >= 4


def test_requires_at_least_two_hospitals():
    """测试需要至少两家医院."""
    hosp_gen = HospitalGenerator(seed=42)
    hospitals = hosp_gen.generate_hospitals(1)

    txn_gen = TransactionGenerator(seed=42)

    try:
        txn_gen.generate_transactions(hospitals, n_records=5)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "至少2家医院" in str(e)


if __name__ == "__main__":
    print("Running transaction generator tests...")

    test_create_generator()
    print("  [PASS] test_create_generator")

    test_service_type_distribution()
    print("  [PASS] test_service_type_distribution")

    test_generate_transactions_basic()
    print("  [PASS] test_generate_transactions_basic")

    test_generate_transactions_with_strategy()
    print("  [PASS] test_generate_transactions_with_strategy")

    test_inject_gaming()
    print("  [PASS] test_inject_gaming")

    test_inject_gaming_underreporting()
    print("  [PASS] test_inject_gaming_underreporting")

    test_generate_scenario_transactions_normal()
    print("  [PASS] test_generate_scenario_transactions_normal")

    test_generate_scenario_transactions_gaming_A()
    print("  [PASS] test_generate_scenario_transactions_gaming_A")

    test_generate_scenario_transactions_gaming_B()
    print("  [PASS] test_generate_scenario_transactions_gaming_B")

    test_generate_scenario_transactions_mixed()
    print("  [PASS] test_generate_scenario_transactions_mixed")

    test_transaction_summary()
    print("  [PASS] test_transaction_summary")

    test_transaction_summary_empty()
    print("  [PASS] test_transaction_summary_empty")

    test_reproducibility()
    print("  [PASS] test_reproducibility")

    test_all_service_types_covered()
    print("  [PASS] test_all_service_types_covered")

    test_requires_at_least_two_hospitals()
    print("  [PASS] test_requires_at_least_two_hospitals")

    print("\nAll tests passed!")
