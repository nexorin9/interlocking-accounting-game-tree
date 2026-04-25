"""医院数据生成器测试."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.simulator.hospital_generator import HospitalGenerator


def test_create_generator():
    """测试生成器创建."""
    gen = HospitalGenerator(seed=42)
    assert gen.seed == 42


def test_generate_hospitals_default():
    """测试默认分布生成."""
    gen = HospitalGenerator(seed=42)
    hospitals = gen.generate_hospitals(3, "default")

    assert len(hospitals) == 3
    for h in hospitals:
        assert h.id.startswith("H")
        assert h.name
        assert h.bed_count >= 100
        assert h.base_payoff > 0
        assert len(h.specialties) > 0


def test_generate_chinese_hospital_name():
    """测试中文医院名称生成."""
    gen = HospitalGenerator(seed=42)

    name = gen.generate_chinese_hospital_name(bed_count=800)
    assert len(name) >= 2

    # 不同规模应有不同风格
    name_large = gen.generate_chinese_hospital_name(bed_count=1200)
    name_small = gen.generate_chinese_hospital_name(bed_count=100)
    assert name_large != name_small


def test_size_distributions():
    """测试不同规模分布."""
    gen = HospitalGenerator(seed=42)

    for dist in ["default", "skewed_large", "skewed_small", "uniform"]:
        hospitals = gen.generate_hospitals(5, dist)
        assert len(hospitals) == 5
        for h in hospitals:
            assert h.bed_count > 0
            assert h.base_payoff > 0


def test_hospital_network():
    """测试医院网络生成."""
    gen = HospitalGenerator(seed=42)
    network = gen.generate_hospital_network(n_hospitals=4, size_distribution="default")

    assert "network_id" in network
    assert "hospital_count" in network
    assert network["hospital_count"] == 4
    assert len(network["hospitals"]) == 4
    assert network["total_beds"] > 0


def test_reproducibility():
    """测试可重现性（相同seed产生相同数据）."""
    gen1 = HospitalGenerator(seed=123)
    gen2 = HospitalGenerator(seed=123)

    hospitals1 = gen1.generate_hospitals(3)
    hospitals2 = gen2.generate_hospitals(3)

    assert len(hospitals1) == len(hospitals2)
    for h1, h2 in zip(hospitals1, hospitals2):
        assert h1.id == h2.id
        assert h1.name == h2.name
        assert h1.bed_count == h2.bed_count


if __name__ == "__main__":
    print("Running hospital generator tests...")

    test_create_generator()
    print("  [PASS] test_create_generator")

    test_generate_hospitals_default()
    print("  [PASS] test_generate_hospitals_default")

    test_generate_chinese_hospital_name()
    print("  [PASS] test_generate_chinese_hospital_name")

    test_size_distributions()
    print("  [PASS] test_size_distributions")

    test_hospital_network()
    print("  [PASS] test_hospital_network")

    test_reproducibility()
    print("  [PASS] test_reproducibility")

    print("\nAll tests passed!")