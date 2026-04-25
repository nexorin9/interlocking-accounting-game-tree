"""Sankey资金流向图可视化.

使用 Plotly Sankey 图展示各医院之间的资金流向
（正常结算 vs 博弈后差异），直观展示结算黑洞的流向结构。
"""

from typing import Dict, List, Optional, Tuple

import plotly.graph_objects as go

from src.models.game_state import GameState
from src.models.transaction_record import TransactionRecord


class SankeyVisualizer:
    """医联体结算 Sankey 图可视化器.

    使用 Plotly Sankey 图展示：
    - 各医院之间的资金流向
    - 正常结算 vs 博弈后差异
    - 结算黑洞的流向结构

    Attributes:
        normal_color: 正常流向颜色
        gaming_color: 博弈差异颜色
    """

    # 颜色配置
    NORMAL_COLOR = "#3498db"  # 蓝色 - 正常结算
    GAMING_COLOR = "#e74c3c"  # 红色 - 博弈差异（多记账）
    UNDER_COLOR = "#f39c12"  # 橙色 - 少记账差异
    NODE_COLORS = [
        "#3498db",  # 蓝色
        "#2ecc71",  # 绿色
        "#9b59b6",  # 紫色
        "#e74c3c",  # 红色
        "#f39c12",  # 橙色
        "#1abc9c",  # 青色
    ]

    def __init__(self):
        """初始化可视化器."""
        pass

    def build_sankey(
        self,
        game_state: GameState,
        comparison_state: Optional[GameState] = None,
    ) -> go.Figure:
        """构建 Sankey 图.

        Args:
            game_state: 博弈状态
            comparison_state: 对比用的正常场景状态（可选）

        Returns:
            plotly.Figure: Sankey 图
        """
        # 提取节点（医院）
        hospitals = game_state.hospitals
        node_labels = [h.name for h in hospitals]
        node_indices = {h.id: i for i, h in enumerate(hospitals)}

        # 收集边数据（from -> to 的资金流）
        src, target, value, color = [], [], [], []

        for tx in game_state.transactions:
            if tx.from_hospital in node_indices and tx.to_hospital in node_indices:
                src.append(node_indices[tx.from_hospital])
                target.append(node_indices[tx.to_hospital])
                value.append(tx.recorded_amount)
                color.append(self.NORMAL_COLOR)

        # 构建 Sankey 图
        link = dict(
            source=src,
            target=target,
            value=value,
            color=f"rgba(52, 152, 219, 0.5)",
        )

        node = dict(
            label=node_labels,
            color=self.NODE_COLORS[:len(hospitals)],
            pad=15,
            thickness=20,
            line=dict(color="white", width=2),
        )

        data = go.Sankey(
            node=node,
            link=link,
            arrangement="snap",
        )

        fig = go.Figure(data=[data])

        # 添加布局
        total_amount = sum(tx.recorded_amount for tx in game_state.transactions)
        fig.update_layout(
            title=dict(
                text=f"医联体结算资金流向图<br><sub>总流量: {total_amount:.2f} 万元</sub>",
                font=dict(size=18, color="#2c3e50"),
                x=0.5,
            ),
            font=dict(size=12, color="#2c3e50"),
            paper_bgcolor="white",
            plot_bgcolor="#f8f9fa",
            height=500,
            margin=dict(l=20, r=20, t=80, b=20),
        )

        return fig

    def add_gaming_overlay(
        self,
        fig: go.Figure,
        normal_state: GameState,
        gaming_state: GameState,
    ) -> go.Figure:
        """在正常流上叠加博弈差异.

        通过在 tooltip 中显示差异信息来展示博弈差异。

        Args:
            fig: 已有 Sankey 图表
            normal_state: 正常场景状态
            gaming_state: 博弈场景状态

        Returns:
            go.Figure: 更新后的图表
        """
        # 计算差异
        normal_totals = {}
        gaming_totals = {}

        for tx in normal_state.transactions:
            key = (tx.from_hospital, tx.to_hospital)
            normal_totals[key] = normal_totals.get(key, 0) + tx.recorded_amount

        for tx in gaming_state.transactions:
            key = (tx.from_hospital, tx.to_hospital)
            gaming_totals[key] = gaming_totals.get(key, 0) + tx.recorded_amount

        # 计算差异百分比
        all_keys = set(normal_totals.keys()) | set(gaming_totals.keys())
        diff_info = []
        for key in all_keys:
            normal = normal_totals.get(key, 0)
            gaming = gaming_totals.get(key, 0)
            diff = gaming - normal
            if abs(diff) > 0.01:
                from_name = key[0][:8] if key[0] else "未知"
                to_name = key[1][:8] if key[1] else "未知"
                diff_pct = (diff / normal * 100) if normal > 0 else 0
                sign = "+" if diff > 0 else ""
                diff_info.append(f"{from_name}→{to_name}: {sign}{diff:.2f}万 ({sign}{diff_pct:.1f}%)")

        if diff_info:
            diff_text = "<br>".join(diff_info)
            fig.add_annotation(
                text=f"<b>博弈差异:</b><br>{diff_text}",
                x=0.02,
                y=0.98,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=10, color="#e74c3c"),
                bgcolor="rgba(255,255,255,0.8)",
                bordercolor="#e74c3c",
                borderwidth=1,
                borderpad=4,
            )

        return fig

    def export_html(self, fig: go.Figure, filepath: str) -> None:
        """导出为 HTML 文件.

        Args:
            fig: Plotly 图表
            filepath: 输出文件路径
        """
        fig.write_html(
            filepath,
            include_plotlyjs=True,
            full_html=True,
        )

    def create_minimal_sankey(self) -> go.Figure:
        """创建最小 Sankey 图示例（用于测试）.

        Returns:
            go.Figure: 最小 Sankey 图
        """
        # 简单3节点示例
        node = dict(
            label=["医院A", "医院B", "医院C"],
            color=["#3498db", "#2ecc71", "#9b59b6"],
            pad=15,
            thickness=20,
        )

        link = dict(
            source=[0, 0, 1],  # A -> B, A -> C, B -> C
            target=[1, 2, 2],
            value=[50, 30, 20],
            color="rgba(52, 152, 219, 0.5)",
        )

        data = go.Sankey(node=node, link=link)
        fig = go.Figure(data=[data])

        fig.update_layout(
            title=dict(text="最小Sankey示例", x=0.5),
            font=dict(size=12),
            height=400,
            margin=dict(l=20, r=20, t=40, b=20),
        )

        return fig


if __name__ == "__main__":
    # 测试：生成最小 Sankey 图
    visualizer = SankeyVisualizer()
    fig = visualizer.create_minimal_sankey()
    fig.show()