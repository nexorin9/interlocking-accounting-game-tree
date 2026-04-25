"""医联体成员医院基础数据生成器."""

import random
import math
from typing import Dict, List, Tuple

from src.models.hospital import Hospital


class HospitalGenerator:
    """医联体成员医院数据生成器.

    使用确定性+随机方式生成具有真实感的中文医院数据。
    支持指定医院数量和规模分布。
    """

    # 医院名称前缀（用于生成真实感名称）
    NAME_PREFIXES = [
        "第一", "第二", "第三", "第四", "第五",
        "人民", "中心", "中医", "妇幼", "康复",
        "工人", "铁路", "部队", "企业",
    ]

    NAME_SUFFIXES = [
        "人民医院", "中心医院", "中医医院", "妇幼保健院",
        "康复医院", "附属医院", "总医院", "医学院附属医院",
    ]

    # 专科配置选项
    SPECIALTIES = [
        "内科", "外科", "妇产科", "儿科", "骨科",
        "神经内科", "神经外科", "心血管内科", "心血管外科",
        "消化内科", "消化外科", "呼吸内科", "胸外科",
        "泌尿外科", "肾内科", "血液科", "内分泌科",
        "肿瘤科", "眼科", "耳鼻喉科", "口腔科",
        "皮肤科", "感染科", "急诊科", "重症医学科",
        "麻醉科", "放射科", "超声科", "检验科",
        "病理科", "药剂科", "中医科", "针灸科",
        "推拿科", "康复医学科", "老年医学科", "全科医学科",
    ]

    def __init__(self, seed: int = 42):
        """初始化生成器.

        Args:
            seed: 随机种子，用于可重现的测试数据
        """
        self.seed = seed
        self.rng = random.Random(seed)

    def generate_hospitals(
        self,
        n: int,
        size_distribution: str = "default"
    ) -> List[Hospital]:
        """生成医联体成员医院列表.

        Args:
            n: 医院数量
            size_distribution: 规模分布策略
                - "default": 正态分布，主体为中型医院
                - "skewed_large": 偏斜于大型医院（医联体头部效应）
                - "skewed_small": 偏斜于小型医院（基层为主）
                - "uniform": 均匀分布

        Returns:
            Hospital 列表
        """
        distributions = {
            "default": self._default_distribution(n),
            "skewed_large": self._skewed_large_distribution(n),
            "skewed_small": self._skewed_small_distribution(n),
            "uniform": self._uniform_distribution(n),
        }

        beds_list = distributions.get(size_distribution, distributions["default"])

        hospitals = []
        for i, bed_count in enumerate(beds_list):
            hospital = self._create_hospital(i + 1, bed_count)
            hospitals.append(hospital)

        return hospitals

    def _default_distribution(self, n: int) -> List[int]:
        """默认正态分布（主体为中型医院，200-800床）."""
        beds = []
        for _ in range(n):
            # 使用 Box-Muller 变换生成正态分布随机数
            u1 = self.rng.random()
            u2 = self.rng.random()
            z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
            # 均值500，标准差200，范围200-1200
            bed_count = int(500 + z * 200)
            bed_count = max(100, min(1200, bed_count))
            # 四舍五入到最近的50
            bed_count = round(bed_count / 50) * 50
            beds.append(bed_count)
        return beds

    def _skewed_large(self, n: int) -> List[int]:
        """偏斜于大型医院（医联体头部效应）."""
        beds = []
        for i in range(n):
            # 前20%医院偏大，后80%正常分布
            if i < n * 0.2:
                bed_count = self.rng.randint(800, 1500)
            else:
                bed_count = self.rng.randint(200, 800)
            beds.append(bed_count)
        return beds

    def _skewed_small_distribution(self, n: int) -> List[int]:
        """偏斜于小型医院（基层为主）."""
        beds = []
        for i in range(n):
            # 前30%医院偏小（社区卫生中心）
            if i < n * 0.3:
                bed_count = self.rng.randint(50, 200)
            else:
                bed_count = self.rng.randint(200, 600)
            beds.append(bed_count)
        return beds

    def _uniform_distribution(self, n: int) -> List[int]:
        """均匀分布（各种规模都有）."""
        beds = []
        for i in range(n):
            # 将n个医院按规模均匀分配
            tier = i * 5 // n  # 0-4五个层次
            min_beds = [50, 150, 300, 600, 1000][tier]
            max_beds = [150, 300, 600, 1000, 1500][tier]
            bed_count = self.rng.randint(min_beds, max_beds)
            beds.append(bed_count)
        return beds

    def _skewed_large_distribution(self, n: int) -> List[int]:
        """偏斜于大型医院（医联体头部效应）."""
        beds = []
        for i in range(n):
            # 前20%医院偏大，后80%正常分布
            if i < n * 0.2:
                bed_count = self.rng.randint(800, 1500)
            else:
                bed_count = self.rng.randint(200, 800)
            beds.append(bed_count)
        return beds

    def _create_hospital(self, index: int, bed_count: int) -> Hospital:
        """创建单个医院对象.

        Args:
            index: 医院序号（用于生成唯一ID）
            bed_count: 床位数

        Returns:
            Hospital 对象
        """
        name = self.generate_chinese_hospital_name(bed_count)
        # 根据床位数估算基准收益（万元）
        base_payoff = self._estimate_base_payoff(bed_count)
        # 根据床位数确定专科配置数量
        n_specialties = self._estimate_specialty_count(bed_count)
        specialties = self._select_specialties(n_specialties)

        hospital_id = f"H{index:03d}"

        return Hospital(
            id=hospital_id,
            name=name,
            base_payoff=base_payoff,
            bed_count=bed_count,
            specialties=specialties,
        )

    def generate_chinese_hospital_name(self, bed_count: int = None) -> str:
        """生成真实感中文医院名称.

        Args:
            bed_count: 可选，床位数（影响医院规模名称匹配）

        Returns:
            中文医院名称，如「第一人民医院」「中心医院」等
        """
        # 根据床位数决定名称风格
        if bed_count is None:
            bed_count = self.rng.randint(100, 800)

        if bed_count >= 800:
            # 大型医院倾向用"人民"、"中心"、"附属"等
            suffix_options = [
                "人民医院", "中心医院", "附属医院", "总医院", "医学院附属医院"
            ]
            prefix_options = ["第一", "第二", "第三", "人民", ""]
        elif bed_count >= 300:
            # 中型医院
            suffix_options = [
                "人民医院", "中心医院", "中医医院", "妇幼保健院"
            ]
            prefix_options = ["第一", "第二", "第三", "第四", ""]
        else:
            # 小型医院/基层
            suffix_options = [
                "社区卫生服务中心", "乡镇卫生院", "中医诊所", "专科医院"
            ]
            prefix_options = [""]

        prefix = self.rng.choice(prefix_options) if prefix_options else ""
        suffix = self.rng.choice(suffix_options)

        return f"{prefix}{suffix}"

    def _estimate_base_payoff(self, bed_count: int) -> float:
        """根据床位数估算基准收益（万元）.

        采用简化估算：年均每床位结算约 2-5 万元
        """
        # 基础：每床位年均结算约 3 万元
        base = bed_count * 3.0
        # 添加随机波动 ±20%
        factor = self.rng.uniform(0.8, 1.2)
        return round(base * factor, 2)

    def _estimate_specialty_count(self, bed_count: int) -> int:
        """根据床位数估算专科配置数量."""
        if bed_count >= 1000:
            return self.rng.randint(25, 35)
        elif bed_count >= 500:
            return self.rng.randint(15, 25)
        elif bed_count >= 200:
            return self.rng.randint(8, 15)
        else:
            return self.rng.randint(4, 10)

    def _select_specialties(self, count: int) -> List[str]:
        """随机选择指定数量的专科."""
        return self.rng.sample(self.SPECIALTIES, min(count, len(self.SPECIALTIES)))

    def generate_hospital_network(
        self,
        n_hospitals: int = 5,
        size_distribution: str = "default"
    ) -> Dict:
        """生成完整医院网络数据（包含关联关系）.

        Args:
            n_hospitals: 医院数量
            size_distribution: 规模分布

        Returns:
            包含医院列表和元数据的字典
        """
        hospitals = self.generate_hospitals(n_hospitals, size_distribution)

        return {
            "network_id": f"NET_{self.rng.randint(1000, 9999)}",
            "hospital_count": len(hospitals),
            "total_beds": sum(h.bed_count for h in hospitals),
            "hospitals": hospitals,
        }