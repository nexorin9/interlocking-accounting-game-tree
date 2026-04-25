"""Hospital 和 Strategy 数据类单元测试."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from datetime import datetime
from models.hospital import Hospital
from models.payoff_function import PayoffFunction
from models.strategy import Strategy, StrategyType, PREDEFINED_STRATEGIES, get_all_strategy_types
from models.transaction_record import TransactionRecord, ServiceType
from models.game_state import GameState, StrategyProfile, EquilibriumResult


class TestStrategyType:
    """StrategyType 枚举测试."""

    def test_all_strategy_types_have_values(self):
        """验证所有策略类型都有值."""
        for st in StrategyType:
            assert st.value is not None
            assert len(st.value) > 0

    def test_all_strategy_types_have_labels(self):
        """验证所有策略类型都有中文标签."""
        for st in StrategyType:
            label = st.label
            assert label is not None
            assert len(label) > 0
            assert "记账" in label

    def test_payoff_modifiers(self):
        """验证收益修正系数符合预期."""
        # 多记账 > 1.0
        assert StrategyType.MODERATE_OVER.payoff_modifier > 1.0
        assert StrategyType.AGGRESSIVE_OVER.payoff_modifier > StrategyType.MODERATE_OVER.payoff_modifier
        # 实记账 = 1.0
        assert StrategyType.TRUTHFUL.payoff_modifier == 1.0
        # 少记账 < 1.0
        assert StrategyType.MODERATE_UNDER.payoff_modifier < 1.0
        assert StrategyType.AGGRESSIVE_UNDER.payoff_modifier < StrategyType.MODERATE_UNDER.payoff_modifier

    def test_get_all_strategy_types(self):
        """验证获取所有策略类型."""
        all_types = get_all_strategy_types()
        assert len(all_types) == 5
        assert StrategyType.TRUTHFUL in all_types


class TestStrategy:
    """Strategy 数据类测试."""

    def test_create_strategy_from_type(self):
        """验证从策略类型创建策略对象."""
        strategy = Strategy.from_type(StrategyType.TRUTHFUL, "hospital_001")
        assert strategy.id == "hospital_001_truthful"
        assert strategy.name == "实记账"
        assert strategy.payoff_modifier == 1.0
        assert strategy.label == "实记账"

    def test_strategy_to_dict(self):
        """验证策略序列化为字典."""
        strategy = Strategy.from_type(StrategyType.MODERATE_OVER, "hospital_001")
        d = strategy.to_dict()
        assert d["id"] == "hospital_001_moderate_over"
        assert d["name"] == "适度多记账"
        assert d["strategy_type"] == "moderate_over"
        assert d["payoff_modifier"] == 1.15
        assert "适度高报" in d["description"]

    def test_predefined_strategies(self):
        """验证预定义策略集."""
        assert len(PREDEFINED_STRATEGIES) == 5
        assert "truthful" in PREDEFINED_STRATEGIES
        assert "moderate_over" in PREDEFINED_STRATEGIES


class TestHospital:
    """Hospital 数据类测试."""

    def test_create_hospital_with_defaults(self):
        """验证创建医院（默认策略）."""
        hospital = Hospital(
            id="hospital_001",
            name="第一人民医院",
            base_payoff=500.0,
        )
        assert hospital.id == "hospital_001"
        assert hospital.name == "第一人民医院"
        assert hospital.base_payoff == 500.0
        assert len(hospital.available_strategies) == 5
        assert hospital.current_strategy is None

    def test_create_hospital_with_specialties(self):
        """验证创建医院（含专科配置）."""
        hospital = Hospital(
            id="hospital_002",
            name="中心医院",
            base_payoff=800.0,
            bed_count=1000,
            specialties=["心内科", "骨科", "神经外科"],
        )
        assert len(hospital.specialties) == 3
        assert "心内科" in hospital.specialties
        assert hospital.bed_count == 1000

    def test_set_strategy(self):
        """验证设置医院策略."""
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.AGGRESSIVE_OVER)
        assert hospital.current_strategy is not None
        assert hospital.current_strategy.strategy_type == StrategyType.AGGRESSIVE_OVER
        assert hospital.get_payoff_modifier() == 1.35

    def test_set_strategy_by_id(self):
        """验证通过ID设置策略."""
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.MODERATE_UNDER)
        hospital.set_strategy_by_id("h001_moderate_under")
        assert hospital.current_strategy.strategy_type == StrategyType.MODERATE_UNDER

    def test_set_invalid_strategy_raises(self):
        """验证设置无效策略ID抛出异常."""
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        with pytest.raises(ValueError, match="Unknown strategy id"):
            hospital.set_strategy_by_id("h001_invalid_strategy")

    def test_historical_payoffs(self):
        """验证历史收益记录."""
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.add_historical_payoff(110.0)
        hospital.add_historical_payoff(95.0)
        hospital.add_historical_payoff(105.0)
        assert len(hospital.historical_payoffs) == 3
        assert hospital.average_payoff == 103.33333333333333

    def test_to_dict(self):
        """验证医院序列化为字典."""
        hospital = Hospital(
            id="h001",
            name="测试医院",
            base_payoff=200.0,
            bed_count=300,
            specialties=["内科"],
        )
        hospital.set_strategy(StrategyType.TRUTHFUL)
        d = hospital.to_dict()
        assert d["id"] == "h001"
        assert d["name"] == "测试医院"
        assert d["base_payoff"] == 200.0
        assert d["bed_count"] == 300
        assert d["payoff_modifier"] == 1.0
        assert d["current_strategy"] is not None
        assert len(d["available_strategies"]) == 5

    def test_from_dict(self):
        """验证从字典反序列化."""
        data = {
            "id": "h002",
            "name": "反序列化医院",
            "base_payoff": 300.0,
            "bed_count": 500,
            "specialties": ["外科"],
            "available_strategies": [],
            "current_strategy": None,
            "historical_payoffs": [280.0, 320.0],
        }
        hospital = Hospital.from_dict(data)
        assert hospital.id == "h002"
        assert hospital.name == "反序列化医院"
        assert hospital.base_payoff == 300.0
        assert hospital.bed_count == 500
        # 默认策略仍有5个
        assert len(hospital.available_strategies) == 5

    def test_repr(self):
        """验证 __repr__."""
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        r = repr(hospital)
        assert "h001" in r
        assert "测试医院" in r
        assert "100" in r


class TestPayoffFunction:
    """PayoffFunction 收益函数测试."""

    def test_create_payoff_function(self):
        """验证创建收益函数."""
        pf = PayoffFunction(base_internal_price=100.0)
        assert pf.base_internal_price == 100.0

    def test_compute_payoff_no_strategy(self):
        """验证无策略时的收益计算."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        records = [
            {"quantity": 10, "recorded_quantity": 10, "internal_price": 10.0},
        ]
        payoff = pf.compute_payoff(hospital, records)
        assert payoff == 100.0  # 10 * 10

    def test_compute_payoff_truthful_strategy(self):
        """验证实记账策略."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.TRUTHFUL)
        records = [
            {"quantity": 10, "recorded_quantity": 10, "internal_price": 10.0},
        ]
        payoff = pf.compute_payoff(hospital, records)
        assert payoff == 100.0  # 10 * 10 * 1.0

    def test_compute_payoff_moderate_over_strategy(self):
        """验证适度多记账策略."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.MODERATE_OVER)
        # 多记账：记录量大于实际量
        records = [
            {"quantity": 10, "recorded_quantity": 12, "internal_price": 10.0},
        ]
        payoff = pf.compute_payoff(hospital, records)
        # 12 * 10 * 1.15 = 138
        assert abs(payoff - 138.0) < 0.01

    def test_compute_payoff_aggressive_over_strategy(self):
        """验证激进多记账策略."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.AGGRESSIVE_OVER)
        records = [
            {"quantity": 10, "recorded_quantity": 15, "internal_price": 10.0},
        ]
        payoff = pf.compute_payoff(hospital, records)
        # 15 * 10 * 1.35 = 202.5
        assert abs(payoff - 202.5) < 0.01

    def test_compute_payoff_moderate_under_strategy(self):
        """验证适度少记账策略."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.MODERATE_UNDER)
        records = [
            {"quantity": 10, "recorded_quantity": 8, "internal_price": 10.0},
        ]
        payoff = pf.compute_payoff(hospital, records)
        # 8 * 10 * 0.9 = 72
        assert abs(payoff - 72.0) < 0.01

    def test_compute_payoff_aggressive_under_strategy(self):
        """验证激进少记账策略."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.AGGRESSIVE_UNDER)
        records = [
            {"quantity": 10, "recorded_quantity": 6, "internal_price": 10.0},
        ]
        payoff = pf.compute_payoff(hospital, records)
        # 6 * 10 * 0.75 = 45
        assert abs(payoff - 45.0) < 0.01

    def test_compute_payoff_from_strategy(self):
        """验证直接根据策略类型计算收益."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        payoff = pf.compute_payoff_from_strategy(
            hospital, 10.0, StrategyType.MODERATE_OVER
        )
        # 10 * 10 * 1.15 = 115
        assert abs(payoff - 115.0) < 0.01

    def test_inject_strategy_bias_positive(self):
        """验证注入正向偏差（多记账）."""
        pf = PayoffFunction()
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        pf.inject_strategy_bias(hospital, 0.2)
        assert hospital.current_strategy.strategy_type == StrategyType.AGGRESSIVE_OVER

    def test_inject_strategy_bias_moderate_positive(self):
        """验证注入中等正向偏差."""
        pf = PayoffFunction()
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        pf.inject_strategy_bias(hospital, 0.1)
        assert hospital.current_strategy.strategy_type == StrategyType.MODERATE_OVER

    def test_inject_strategy_bias_zero(self):
        """验证注入零偏差（实记账）."""
        pf = PayoffFunction()
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        pf.inject_strategy_bias(hospital, 0.0)
        assert hospital.current_strategy.strategy_type == StrategyType.TRUTHFUL

    def test_inject_strategy_bias_negative(self):
        """验证注入负向偏差（少记账）."""
        pf = PayoffFunction()
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        pf.inject_strategy_bias(hospital, -0.15)
        assert hospital.current_strategy.strategy_type == StrategyType.MODERATE_UNDER

    def test_inject_strategy_bias_aggressive_negative(self):
        """验证注入强负向偏差."""
        pf = PayoffFunction()
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        pf.inject_strategy_bias(hospital, -0.3)
        assert hospital.current_strategy.strategy_type == StrategyType.AGGRESSIVE_UNDER

    def test_calculate_settlement_gap(self):
        """验证结算缺口计算."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        gap_info = pf.calculate_settlement_gap(hospital, 10, 12, 10.0)
        assert gap_info["actual_payoff"] == 100.0
        assert gap_info["recorded_payoff"] == 120.0
        assert gap_info["gap"] == 20.0
        assert gap_info["gap_ratio"] == 0.2

    def test_get_payoff_matrix(self):
        """验证收益矩阵计算."""
        pf = PayoffFunction(base_internal_price=10.0)
        hospitals = [
            Hospital(id="h001", name="医院1", base_payoff=100.0),
            Hospital(id="h002", name="医院2", base_payoff=200.0),
        ]
        # 每个医院5种策略，每种策略服务量100
        service_matrix = [[100.0] * 5, [100.0] * 5]
        payoff_matrix = pf.get_payoff_matrix(hospitals, service_matrix)
        assert len(payoff_matrix) == 2
        assert len(payoff_matrix[0]) == 5

    def test_to_dict_from_dict(self):
        """验证序列化和反序列化."""
        pf = PayoffFunction(base_internal_price=50.0)
        d = pf.to_dict()
        assert d["base_internal_price"] == 50.0
        pf2 = PayoffFunction.from_dict(d)
        assert pf2.base_internal_price == 50.0


class TestServiceType:
    """ServiceType 枚举测试."""

    def test_all_service_types(self):
        """验证所有服务类型."""
        assert len(ServiceType.all_types()) == 6
        assert ServiceType.LAB in ServiceType.all_types()
        assert ServiceType.IMAGING in ServiceType.all_types()
        assert ServiceType.SURGERY in ServiceType.all_types()

    def test_distribution_weights(self):
        """验证服务类型分布权重."""
        weights = ServiceType.distribution_weights()
        assert len(weights) == 6
        assert abs(sum(weights.values()) - 1.0) < 0.001


class TestTransactionRecord:
    """TransactionRecord 交易记录测试."""

    def test_create_transaction_record(self):
        """验证创建交易记录."""
        record = TransactionRecord(
            id="tx001",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.LAB,
            quantity=10.0,
            recorded_quantity=12.0,
            internal_price=100.0,
            actual_amount=0,
            recorded_amount=0,
            gap=0,
        )
        assert record.from_hospital == "h001"
        assert record.to_hospital == "h002"
        assert record.service_type == ServiceType.LAB
        assert record.quantity == 10.0
        assert record.recorded_quantity == 12.0
        # 自动计算的金额
        assert record.actual_amount == 1000.0  # 10 * 100
        assert record.recorded_amount == 1200.0  # 12 * 100
        assert record.gap == 200.0

    def test_gap_ratio(self):
        """验证缺口比例计算."""
        record = TransactionRecord(
            id="tx001",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.LAB,
            quantity=10.0,
            recorded_quantity=12.0,
            internal_price=100.0,
            actual_amount=1000.0,
            recorded_amount=1200.0,
            gap=200.0,
        )
        assert abs(record.gap_ratio - 0.2) < 0.001

    def test_is_gaming(self):
        """验证博弈行为检测."""
        # 正常交易
        normal = TransactionRecord(
            id="tx001",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.LAB,
            quantity=10.0,
            recorded_quantity=10.0,
            internal_price=100.0,
            actual_amount=1000.0,
            recorded_amount=1000.0,
            gap=0.0,
        )
        assert not normal.is_gaming

        # 存在博弈（缺口>1%）
        gaming = TransactionRecord(
            id="tx002",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.LAB,
            quantity=10.0,
            recorded_quantity=12.0,
            internal_price=100.0,
            actual_amount=1000.0,
            recorded_amount=1200.0,
            gap=200.0,
        )
        assert gaming.is_gaming

    def test_transaction_to_dict(self):
        """验证交易记录序列化."""
        record = TransactionRecord(
            id="tx001",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.IMAGING,
            quantity=5.0,
            recorded_quantity=5.0,
            internal_price=200.0,
            actual_amount=1000.0,
            recorded_amount=1000.0,
            gap=0.0,
        )
        d = record.to_dict()
        assert d["id"] == "tx001"
        assert d["service_type"] == "imaging"
        assert d["quantity"] == 5.0
        assert "timestamp" in d

    def test_transaction_from_dict(self):
        """验证交易记录反序列化."""
        data = {
            "id": "tx002",
            "from_hospital": "h002",
            "to_hospital": "h003",
            "service_type": "surgery",
            "quantity": 3.0,
            "recorded_quantity": 3.0,
            "internal_price": 500.0,
            "actual_amount": 1500.0,
            "recorded_amount": 1500.0,
            "gap": 0.0,
            "timestamp": "2024-01-15T10:30:00",
            "notes": "手术协作",
        }
        record = TransactionRecord.from_dict(data)
        assert record.id == "tx002"
        assert record.service_type == ServiceType.SURGERY
        assert record.quantity == 3.0

    def test_transaction_repr(self):
        """验证 __repr__."""
        record = TransactionRecord(
            id="tx001",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.LAB,
            quantity=10.0,
            recorded_quantity=10.0,
            internal_price=100.0,
            actual_amount=1000.0,
            recorded_amount=1000.0,
            gap=0.0,
        )
        r = repr(record)
        assert "tx001" in r
        assert "h001" in r


class TestGameState:
    """GameState 博弈状态测试."""

    def test_create_game_state(self):
        """验证创建博弈状态."""
        state = GameState(
            id="game001",
            name="normal_scenario",
        )
        assert state.id == "game001"
        assert state.name == "normal_scenario"
        assert len(state.hospitals) == 0
        assert len(state.transactions) == 0
        assert state.round_number == 1

    def test_add_hospital(self):
        """验证添加医院."""
        state = GameState(id="game001", name="test")
        hospital = Hospital(id="h001", name="第一医院", base_payoff=500.0)
        state.add_hospital(hospital)
        assert len(state.hospitals) == 1
        assert state.get_hospital_by_id("h001") == hospital

    def test_add_transaction(self):
        """验证添加交易记录."""
        state = GameState(id="game001", name="test")
        record = TransactionRecord(
            id="tx001",
            from_hospital="h001",
            to_hospital="h002",
            service_type=ServiceType.LAB,
            quantity=10.0,
            recorded_quantity=10.0,
            internal_price=100.0,
            actual_amount=1000.0,
            recorded_amount=1000.0,
            gap=0.0,
        )
        state.add_transaction(record)
        assert len(state.transactions) == 1

    def test_set_strategy_profile(self):
        """验证设置策略配置."""
        state = GameState(id="game001", name="test")
        hospital = Hospital(id="h001", name="第一医院", base_payoff=500.0)
        hospital.set_strategy(StrategyType.TRUTHFUL)
        state.add_hospital(hospital)

        profile = StrategyProfile(
            hospital_id="h001",
            strategy=hospital.current_strategy,
            payoff=1000.0,
        )
        state.set_strategy_profile([profile])

        assert len(state.strategy_profile) == 1
        assert state.get_strategy_profile("h001").payoff == 1000.0

    def test_get_payoffs(self):
        """验证获取各医院收益."""
        state = GameState(id="game001", name="test")
        sp1 = StrategyProfile(hospital_id="h001", strategy=Strategy.from_type(StrategyType.TRUTHFUL, "h001"), payoff=1000.0)
        sp2 = StrategyProfile(hospital_id="h002", strategy=Strategy.from_type(StrategyType.MODERATE_OVER, "h002"), payoff=1150.0)
        state.set_strategy_profile([sp1, sp2])

        payoffs = state.get_payoffs()
        assert payoffs["h001"] == 1000.0
        assert payoffs["h002"] == 1150.0

    def test_get_total_gap(self):
        """验证计算总缺口."""
        state = GameState(id="game001", name="test")
        state.add_transaction(TransactionRecord(
            id="tx001", from_hospital="h001", to_hospital="h002",
            service_type=ServiceType.LAB, quantity=10.0, recorded_quantity=12.0,
            internal_price=100.0, actual_amount=1000.0, recorded_amount=1200.0, gap=200.0,
        ))
        state.add_transaction(TransactionRecord(
            id="tx002", from_hospital="h002", to_hospital="h003",
            service_type=ServiceType.IMAGING, quantity=5.0, recorded_quantity=6.0,
            internal_price=200.0, actual_amount=1000.0, recorded_amount=1200.0, gap=200.0,
        ))
        assert abs(state.get_total_gap() - 400.0) < 0.001

    def test_game_state_to_dict(self):
        """验证博弈状态序列化."""
        state = GameState(id="game001", name="test")
        hospital = Hospital(id="h001", name="第一医院", base_payoff=500.0)
        state.add_hospital(hospital)
        d = state.to_dict()
        assert d["id"] == "game001"
        assert len(d["hospitals"]) == 1

    def test_game_state_from_dict(self):
        """验证博弈状态反序列化."""
        data = {
            "id": "game002",
            "name": "loaded_game",
            "hospitals": [],
            "transactions": [],
            "strategy_profile": [],
            "round_number": 2,
            "notes": "测试备注",
        }
        state = GameState.from_dict(data)
        assert state.id == "game002"
        assert state.round_number == 2

    def test_repr(self):
        """验证 __repr__."""
        state = GameState(id="game001", name="test")
        r = repr(state)
        assert "game001" in r
        assert "test" in r


class TestStrategyProfile:
    """StrategyProfile 策略配置测试."""

    def test_create_strategy_profile(self):
        """验证创建策略配置."""
        hospital = Hospital(id="h001", name="测试医院", base_payoff=100.0)
        hospital.set_strategy(StrategyType.TRUTHFUL)
        profile = StrategyProfile(
            hospital_id="h001",
            strategy=hospital.current_strategy,
            payoff=500.0,
        )
        assert profile.hospital_id == "h001"
        assert profile.payoff == 500.0

    def test_strategy_profile_to_dict(self):
        """验证策略配置序列化."""
        profile = StrategyProfile(
            hospital_id="h001",
            strategy=Strategy.from_type(StrategyType.MODERATE_OVER, "h001"),
            payoff=600.0,
        )
        d = profile.to_dict()
        assert d["hospital_id"] == "h001"
        assert d["payoff"] == 600.0
        assert d["strategy"]["strategy_type"] == "moderate_over"


class TestEquilibriumResult:
    """EquilibriumResult 均衡结果测试."""

    def test_create_equilibrium_result(self):
        """验证创建均衡结果."""
        profiles = [
            StrategyProfile(
                hospital_id="h001",
                strategy=Strategy.from_type(StrategyType.TRUTHFUL, "h001"),
                payoff=500.0,
            )
        ]
        result = EquilibriumResult(
            equilibrium_strategies=profiles,
            expected_payoffs={"h001": 500.0},
            equilibrium_type="pure",
        )
        assert result.equilibrium_type == "pure"
        assert len(result.equilibrium_strategies) == 1

    def test_equilibrium_result_to_dict(self):
        """验证均衡结果序列化."""
        profiles = [
            StrategyProfile(
                hospital_id="h001",
                strategy=Strategy.from_type(StrategyType.TRUTHFUL, "h001"),
                payoff=500.0,
            )
        ]
        result = EquilibriumResult(
            equilibrium_strategies=profiles,
            expected_payoffs={"h001": 500.0},
        )
        d = result.to_dict()
        assert "equilibrium_strategies" in d
        assert "expected_payoffs" in d


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
