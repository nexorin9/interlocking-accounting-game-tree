"""博弈树可视化引擎.

使用 Plotly 绘制交互式博弈树，展示每个决策节点
（参与者+策略选择）、收益标注和均衡节点高亮。
"""

from typing import List, Optional

import plotly.graph_objects as go

from src.models.game_state import GameState, EquilibriumResult, StrategyProfile


class GameTreeVisualizer:
    """医联体博弈树可视化器.

    使用 Plotly 绘制交互式博弈树，展示：
    - 每个决策节点（医院 + 策略选择）
    - 收益标注
    - 均衡节点高亮
    - 支持导出为独立 HTML 文件

    Attributes:
        node_color_normal: 普通节点颜色
        node_color_equilibrium: 均衡节点颜色
        edge_color: 边颜色
    """

    # 颜色配置
    NODE_COLOR_NORMAL = "#3498db"  # 蓝色 - 普通节点
    NODE_COLOR_EQUILIBRIUM = "#e74c3c"  # 红色 - 均衡节点
    NODE_COLOR_HOSPITAL = "#2ecc71"  # 绿色 - 医院节点
    EDGE_COLOR = "#7f8c8d"  # 灰色 - 普通边
    EDGE_COLOR_EQUILIBRIUM = "#e74c3c"  # 红色 - 均衡路径
    TEXT_COLOR = "#2c3e50"  # 深灰色 - 文字

    def __init__(self):
        """初始化可视化器."""
        self.node_counter = 0

    def build_game_tree(
        self,
        game_state: GameState,
        equilibrium_result: Optional[EquilibriumResult] = None,
        max_depth: int = 3,
    ) -> go.Figure:
        """构建博弈树可视化.

        Args:
            game_state: 博弈状态
            equilibrium_result: 均衡结果（用于高亮均衡节点）
            max_depth: 最大展示深度

        Returns:
            plotly.Figure: 博弈树图表
        """
        self.node_counter = 0

        # 创建图形
        fig = go.Figure()

        # 构建节点和边数据
        nodes_x, nodes_y, node_texts, node_colors, node_sizes = [], [], [], [], []
        edge_x, edge_y, edge_colors, edge_widths = [], [], [], []

        # 根节点 - 博弈起始点
        root_x, root_y = 0.5, 1.0
        nodes_x.append(root_x)
        nodes_y.append(root_y)
        nodes_texts = [f"🤝 博弈起点<br>{game_state.name}<br>{len(game_state.hospitals)}家医院"]
        node_colors.append(self.NODE_COLOR_HOSPITAL)
        node_sizes.append(30)

        # 为每个医院创建策略层
        current_level_nodes = [(root_x, root_y, 0)]
        next_level_nodes = []

        for depth, hospital in enumerate(game_state.hospitals[:max_depth]):
            node_idx = 0
            level_spacing = 0.8 / (depth + 1)

            for parent_x, parent_y, parent_idx in current_level_nodes:
                strategies = hospital.available_strategies[:4]  # 最多展示4个策略

                for i, strategy in enumerate(strategies):
                    # 计算子节点位置
                    sibling_offset = (i - len(strategies) / 2) * 0.15
                    child_x = parent_x + sibling_offset
                    child_y = parent_y - 0.25

                    # 添加节点
                    nodes_x.append(child_x)
                    nodes_y.append(child_y)

                    # 判断是否是均衡策略
                    is_equilibrium = self._is_equilibrium_node(
                        hospital.id, strategy, equilibrium_result
                    )

                    if is_equilibrium:
                        color = self.NODE_COLOR_EQUILIBRIUM
                        marker_size = 35
                        label = f"★ {hospital.name[:6]}<br>{strategy.name}"
                    else:
                        color = self.NODE_COLOR_NORMAL
                        marker_size = 25
                        label = f"{hospital.name[:6]}<br>{strategy.name}"

                    nodes_texts.append(label)
                    node_colors.append(color)
                    node_sizes.append(marker_size)

                    # 添加边
                    edge_x.extend([parent_x, child_x, None])
                    edge_y.extend([parent_y, child_y, None])
                    edge_colors.append(
                        self.EDGE_COLOR_EQUILIBRIUM if is_equilibrium else self.EDGE_COLOR
                    )
                    edge_widths.append(3 if is_equilibrium else 1)

                    next_level_nodes.append((child_x, child_y, self.node_counter))
                    node_idx += 1
                    self.node_counter += 1

            current_level_nodes = next_level_nodes
            next_level_nodes = []

        # 添加根节点到第一层医院的边
        first_hospital = game_state.hospitals[0] if game_state.hospitals else None
        if first_hospital:
            for i, strategy in enumerate(first_hospital.available_strategies[:4]):
                sibling_offset = (i - 2) * 0.15
                child_x = 0.5 + sibling_offset
                child_y = 0.75

                edge_x.extend([0.5, child_x, None])
                edge_y.extend([1.0, child_y, None])
                edge_colors.append(self.EDGE_COLOR)
                edge_widths.append(1)

                nodes_x.append(child_x)
                nodes_y.append(child_y)
                nodes_texts.append(f"{first_hospital.name[:6]}<br>{strategy.name}")
                node_colors.append(self.NODE_COLOR_NORMAL)
                node_sizes.append(25)

        # 绘制边
        fig.add_trace(
            go.Scatter(
                x=edge_x,
                y=edge_y,
                mode="lines",
                line=dict(color="#7f8c8d", width=1.5),
                hoverinfo="none",
                showlegend=False,
            )
        )

        # 绘制节点
        fig.add_trace(
            go.Scatter(
                x=nodes_x,
                y=nodes_y,
                mode="markers+text",
                marker=dict(
                    size=node_sizes,
                    color=node_colors,
                    line=dict(color="white", width=2),
                ),
                text=nodes_texts,
                textposition="middle center",
                textfont=dict(size=9, color=self.TEXT_COLOR),
                hoverinfo="text",
                showlegend=False,
            )
        )

        # 添加布局
        fig.update_layout(
            title=dict(
                text="医联体结算博弈树",
                font=dict(size=20, color=self.TEXT_COLOR),
                x=0.5,
            ),
            showlegend=False,
            hovermode="closest",
            paper_bgcolor="white",
            plot_bgcolor="#f8f9fa",
            xaxis=dict(
                showgrid=False,
                showticklabels=False,
                zeroline=False,
                range=[0, 1],
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor="#e0e0e0",
                showticklabels=False,
                zeroline=False,
                range=[0, 1.2],
            ),
            margin=dict(l=20, r=20, t=60, b=20),
            height=600,
        )

        # 添加图例说明
        fig.add_annotation(
            text="● 蓝色=普通节点  ● 红色=均衡节点  ★=最优策略",
            x=0.5,
            y=-0.05,
            showarrow=False,
            xref="paper",
            yref="paper",
            font=dict(size=10, color="#7f8c8d"),
        )

        return fig

    def _is_equilibrium_node(
        self,
        hospital_id: str,
        strategy,
        equilibrium_result: Optional[EquilibriumResult],
    ) -> bool:
        """判断节点是否是均衡策略.

        Args:
            hospital_id: 医院ID
            strategy: 策略对象
            equilibrium_result: 均衡结果

        Returns:
            bool: 是否为均衡节点
        """
        if equilibrium_result is None:
            return False

        for sp in equilibrium_result.equilibrium_strategies:
            if sp.hospital_id == hospital_id:
                # 比较策略ID或名称
                if hasattr(strategy, 'id') and hasattr(sp.strategy, 'id'):
                    return strategy.id == sp.strategy.id
                if hasattr(strategy, 'name') and hasattr(sp.strategy, 'name'):
                    return strategy.name == sp.strategy.name
                return str(strategy) == str(sp.strategy)

        return False

    def highlight_equilibrium_nodes(
        self,
        fig: go.Figure,
        equilibrium_result: EquilibriumResult,
    ) -> go.Figure:
        """高亮均衡节点.

        Args:
            fig: 已有图表
            equilibrium_result: 均衡结果

        Returns:
            go.Figure: 更新后的图表
        """
        # 已在 build_game_tree 中处理，这里保留接口兼容性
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
            animation_opts=None,
        )

    def create_minimal_tree(self) -> go.Figure:
        """创建最小博弈树示例（用于测试）.

        Returns:
            go.Figure: 最小博弈树图表
        """
        fig = go.Figure()

        # 根节点
        fig.add_trace(
            go.Scatter(
                x=[0.5],
                y=[1.0],
                mode="markers+text",
                marker=dict(size=30, color=self.NODE_COLOR_HOSPITAL),
                text=["🤝 博弈起点"],
                textposition="bottom center",
                showlegend=False,
            )
        )

        # 医院A的策略
        fig.add_trace(
            go.Scatter(
                x=[0.3, 0.5, 0.7],
                y=[0.6, 0.6, 0.6],
                mode="markers+text",
                marker=dict(size=20, color=self.NODE_COLOR_NORMAL),
                text=["策略1", "策略2", "策略3"],
                textposition="top center",
                showlegend=False,
            )
        )

        # 边
        fig.add_trace(
            go.Scatter(
                x=[0.5, 0.3, None, 0.5, 0.5, None, 0.5, 0.7],
                y=[0.95, 0.65, None, 0.95, 0.65, None, 0.95, 0.65],
                mode="lines",
                line=dict(color=self.EDGE_COLOR, width=1.5),
                showlegend=False,
            )
        )

        fig.update_layout(
            title=dict(text="最小博弈树示例", x=0.5),
            showlegend=False,
            xaxis=dict(showgrid=False, showticklabels=False, range=[0, 1]),
            yaxis=dict(showgrid=False, showticklabels=False, range=[0, 1.2]),
            height=400,
            margin=dict(l=20, r=20, t=40, b=20),
        )

        return fig


if __name__ == "__main__":
    # 测试：生成最小博弈树
    visualizer = GameTreeVisualizer()
    fig = visualizer.create_minimal_tree()
    fig.show()