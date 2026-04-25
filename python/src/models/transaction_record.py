"""医联体内部交易记录数据模型."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Optional


class ServiceType(Enum):
    """服务类型枚举."""
    LAB = "lab"                    # 代做检验
    IMAGING = "imaging"           # 代做影像
    SURGERY = "surgery"           # 手术协作
    PHARMACY = "pharmacy"          # 药品调拨
    BED_SHARING = "bed_sharing"    # 床位共享
    CONSULTATION = "consultation" # 会诊

    @classmethod
    def distribution_weights(cls) -> Dict["ServiceType", float]:
        """获取服务类型分布权重."""
        return {
            cls.LAB: 0.30,
            cls.IMAGING: 0.25,
            cls.SURGERY: 0.20,
            cls.PHARMACY: 0.15,
            cls.BED_SHARING: 0.05,
            cls.CONSULTATION: 0.05,
        }

    @classmethod
    def all_types(cls) -> list:
        """获取所有服务类型列表."""
        return list(cls)


@dataclass
class TransactionRecord:
    """医联体内部交易记录.

    Attributes:
        id: 记录唯一标识
        from_hospital: 发起服务的医院ID（服务提供方）
        to_hospital: 接受服务的医院ID（服务请求方）
        service_type: 服务类型
        quantity: 实际服务量
        recorded_quantity: 记录服务量（用于多记账/少记账博弈）
        internal_price: 内部结算单价（万元）
        actual_amount: 实际结算金额
        recorded_amount: 记录结算金额
        gap: 结算缺口（recorded - actual）
        timestamp: 交易时间
        notes: 备注
    """

    id: str
    from_hospital: str
    to_hospital: str
    service_type: ServiceType
    quantity: float
    recorded_quantity: float
    internal_price: float
    actual_amount: float
    recorded_amount: float
    gap: float
    timestamp: datetime = field(default_factory=datetime.now)
    notes: str = ""

    def __post_init__(self):
        # 如果未提供记录服务量，默认等于实际服务量
        if self.recorded_quantity == 0:
            self.recorded_quantity = self.quantity
        # 计算实际金额和记录金额
        if self.actual_amount == 0:
            self.actual_amount = self.quantity * self.internal_price
        if self.recorded_amount == 0:
            self.recorded_amount = self.recorded_quantity * self.internal_price
        # 计算缺口
        if self.gap == 0:
            self.gap = self.recorded_amount - self.actual_amount

    @property
    def gap_ratio(self) -> float:
        """计算缺口比例."""
        if self.actual_amount == 0:
            return 0.0
        return self.gap / self.actual_amount

    @property
    def is_gaming(self) -> bool:
        """判断是否存在博弈行为（缺口大于阈值）."""
        return abs(self.gap_ratio) > 0.01

    def to_dict(self) -> Dict:
        """序列化为字典."""
        return {
            "id": self.id,
            "from_hospital": self.from_hospital,
            "to_hospital": self.to_hospital,
            "service_type": self.service_type.value,
            "quantity": self.quantity,
            "recorded_quantity": self.recorded_quantity,
            "internal_price": self.internal_price,
            "actual_amount": self.actual_amount,
            "recorded_amount": self.recorded_amount,
            "gap": self.gap,
            "gap_ratio": self.gap_ratio,
            "timestamp": self.timestamp.isoformat(),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "TransactionRecord":
        """从字典反序列化."""
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
        elif timestamp is None:
            timestamp = datetime.now()

        return cls(
            id=data["id"],
            from_hospital=data["from_hospital"],
            to_hospital=data["to_hospital"],
            service_type=ServiceType(data["service_type"]),
            quantity=data["quantity"],
            recorded_quantity=data.get("recorded_quantity", data["quantity"]),
            internal_price=data.get("internal_price", 0.0),
            actual_amount=data.get("actual_amount", 0.0),
            recorded_amount=data.get("recorded_amount", 0.0),
            gap=data.get("gap", 0.0),
            timestamp=timestamp,
            notes=data.get("notes", ""),
        )

    def __repr__(self) -> str:
        return (
            f"TransactionRecord(id={self.id!r}, from={self.from_hospital!r}, "
            f"to={self.to_hospital!r}, type={self.service_type.value!r}, "
            f"qty={self.quantity}, gap={self.gap:.2f})"
        )
