"""CLI 模块测试."""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.cli import (
    parse_args,
    validate_args,
    create_output_dirs,
    generate_hospitals,
    generate_transactions,
)


def test_parse_args_defaults():
    """测试默认参数解析."""
    with patch.object(sys, 'argv', ["prog", "--hospitals", "3"]):
        args = parse_args()
        assert args.hospitals == 3
        assert args.records == 100
        assert args.scenario == "gaming"
        assert args.output == "./output"


def test_parse_args_custom():
    """测试自定义参数解析."""
    with patch.object(sys, 'argv', [
        "prog",
        "--hospitals", "5",
        "--records", "200",
        "--scenario", "normal",
        "--output", "./custom_output",
        "--seed", "42",
        "--verbose"
    ]):
        args = parse_args()
        assert args.hospitals == 5
        assert args.records == 200
        assert args.scenario == "normal"
        assert args.output == "./custom_output"
        assert args.seed == 42
        assert args.verbose is True


def test_parse_args_invalid_scenario():
    """测试无效场景参数."""
    with patch.object(sys, 'argv', ["prog", "--scenario", "invalid"]):
        try:
            args = parse_args()
            # argparse 会在解析时失败
            assert False, "应该抛出异常"
        except SystemExit:
            # argparse 在遇到无效 choice 时会调用 sys.exit
            pass


def test_validate_args_valid():
    """测试有效参数验证."""
    with patch.object(sys, 'argv', ["prog", "--hospitals", "3", "--records", "50"]):
        args = parse_args()
        # 不应抛出异常
        validate_args(args)


def test_validate_args_too_few_hospitals():
    """测试医院数量过少验证."""
    with patch.object(sys, 'argv', ["prog", "--hospitals", "1"]):
        args = parse_args()
        try:
            validate_args(args)
            assert False, "应该抛出 ValueError"
        except ValueError as e:
            assert "至少为2" in str(e)


def test_validate_args_no_records():
    """测试交易记录为0验证."""
    with patch.object(sys, 'argv', ["prog", "--hospitals", "3", "--records", "0"]):
        args = parse_args()
        try:
            validate_args(args)
            assert False, "应该抛出 ValueError"
        except ValueError as e:
            assert "至少为1" in str(e)


def test_create_output_dirs():
    """测试输出目录创建."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_root = Path(tmpdir) / "test_output"
        dirs = create_output_dirs(str(output_root))

        assert dirs["root"].exists()
        assert dirs["scenarios"].exists()
        assert dirs["reports"].exists()
        assert dirs["logs"].exists()


def test_create_output_dirs_existing():
    """测试输出目录已存在情况."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_root = Path(tmpdir) / "existing_output"
        output_root.mkdir()  # 已存在

        # 不应抛出异常
        dirs = create_output_dirs(str(output_root))
        assert dirs["root"].exists()


def test_generate_hospitals():
    """测试医院数据生成."""
    hospitals = generate_hospitals(3, seed=42)
    assert len(hospitals) == 3
    assert all(h.id is not None for h in hospitals)
    assert all(h.name is not None for h in hospitals)


def test_generate_hospitals_deterministic():
    """测试医院生成确定性（相同seed产生相同数据）. """
    hospitals1 = generate_hospitals(3, seed=123)
    hospitals2 = generate_hospitals(3, seed=123)
    assert len(hospitals1) == len(hospitals2)
    assert all(h1.id == h2.id for h1, h2 in zip(hospitals1, hospitals2))


def test_generate_transactions():
    """测试交易记录生成."""
    hospitals = generate_hospitals(3, seed=42)
    transactions = generate_transactions(hospitals, 50, "normal", seed=42)

    assert len(transactions) > 0
    assert all(tx.from_hospital is not None for tx in transactions)
    assert all(tx.to_hospital is not None for tx in transactions)


def test_generate_transactions_with_gaming_bias():
    """测试博弈偏差交易生成."""
    hospitals = generate_hospitals(3, seed=42)

    # 正常场景
    normal_tx = generate_transactions(hospitals, 50, "normal", seed=42)
    normal_total = sum(tx.recorded_amount for tx in normal_tx)
    normal_has_gaming = any(tx.is_gaming for tx in normal_tx)

    # 博弈场景
    gaming_tx = generate_transactions(hospitals, 50, "gaming", seed=42)
    gaming_total = sum(tx.recorded_amount for tx in gaming_tx)
    gaming_has_gaming = any(tx.is_gaming for tx in gaming_tx)

    # 博弈场景应该有博弈标记
    assert gaming_has_gaming, "博弈场景应该有 is_gaming 标记"
    assert not normal_has_gaming, "正常场景不应该有 is_gaming 标记"


if __name__ == "__main__":
    print("=" * 50)
    print("CLI 模块测试")
    print("=" * 50)

    # 运行测试
    tests = [
        test_parse_args_defaults,
        test_parse_args_custom,
        test_parse_args_invalid_scenario,
        test_validate_args_valid,
        test_validate_args_too_few_hospitals,
        test_validate_args_no_records,
        test_create_output_dirs,
        test_create_output_dirs_existing,
        test_generate_hospitals,
        test_generate_hospitals_deterministic,
        test_generate_transactions,
        test_generate_transactions_with_gaming_bias,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            print(f"  ✓ {test.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {test.__name__}: {e}")
            failed += 1

    print("=" * 50)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("=" * 50)