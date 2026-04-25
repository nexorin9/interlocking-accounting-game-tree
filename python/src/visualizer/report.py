"""综合分析报告生成.

生成综合分析报告 HTML，包含：
- 博弈概览
- 均衡结果解读
- 各医院策略推荐
- 结算黑洞风险评估
"""

from typing import Optional

import plotly.graph_objects as go

from src.models.game_state import GameState, EquilibriumResult


class ReportGenerator:
    """医联体博弈综合分析报告生成器.

    生成包含以下内容的 HTML 报告：
    - 博弈概览（参与者、交易量、场景类型）
    - 均衡结果解读（纳什均衡类型、期望收益）
    - 各医院策略推荐（基于博弈分析）
    - 结算黑洞风险评估（资金缺口分析）

    Attributes:
        title: 报告标题
    """

    def __init__(self, title: str = "医联体结算博弈分析报告"):
        """初始化报告生成器.

        Args:
            title: 报告标题
        """
        self.title = title

    def generate_report(
        self,
        game_state: GameState,
        equilibrium_result: EquilibriumResult,
        sankey_fig: Optional[go.Figure] = None,
        game_tree_fig: Optional[go.Figure] = None,
    ) -> str:
        """生成综合分析报告 HTML.

        Args:
            game_state: 博弈状态
            equilibrium_result: 均衡结果
            sankey_fig: Sankey 图（可选）
            game_tree_fig: 博弈树图（可选）

        Returns:
            str: HTML 报告内容
        """
        # 收集数据
        n_hospitals = len(game_state.hospitals)
        n_transactions = len(game_state.transactions)
        total_gap = sum(tx.gap for tx in game_state.transactions)
        gap_ratio = game_state.get_gap_ratio()

        # 计算结算黑洞
        gaming_transactions = [tx for tx in game_state.transactions if tx.is_gaming]
        gaming_ratio = len(gaming_transactions) / n_transactions if n_transactions > 0 else 0

        # 构建 HTML
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: "Microsoft YaHei", "PingFang SC", sans-serif; background: #f5f6fa; color: #2c3e50; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #3498db, #2ecc71); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header p {{ font-size: 14px; opacity: 0.9; }}
        .card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .card h2 {{ color: #3498db; font-size: 18px; margin-bottom: 15px; border-left: 4px solid #3498db; padding-left: 10px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }}
        .stat {{ background: #f8f9fa; padding: 15px; border-radius: 8px; text-align: center; }}
        .stat-value {{ font-size: 28px; font-weight: bold; color: #3498db; }}
        .stat-label {{ font-size: 12px; color: #7f8c8d; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ecf0f1; }}
        th {{ background: #3498db; color: white; }}
        tr:hover {{ background: #f8f9fa; }}
        .risk-high {{ color: #e74c3c; font-weight: bold; }}
        .risk-medium {{ color: #f39c12; font-weight: bold; }}
        .risk-low {{ color: #2ecc71; font-weight: bold; }}
        .visualization {{ margin: 20px 0; }}
        .footer {{ text-align: center; color: #7f8c8d; font-size: 12px; padding: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{self.title}</h1>
            <p>生成时间: {equilibrium_result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <div class="card">
            <h2>📊 博弈概览</h2>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{n_hospitals}</div>
                    <div class="stat-label">参与医院</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{n_transactions}</div>
                    <div class="stat-label">交易记录数</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{total_gap:.2f}</div>
                    <div class="stat-label">总资金缺口(万)</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{gap_ratio*100:.1f}%</div>
                    <div class="stat-label">缺口比例</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{gaming_ratio*100:.1f}%</div>
                    <div class="stat-label">博弈交易占比</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{equilibrium_result.equilibrium_type}</div>
                    <div class="stat-label">均衡类型</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>⚖️ 纳什均衡结果</h2>
            <table>
                <tr>
                    <th>医院</th>
                    <th>均衡策略</th>
                    <th>期望收益(万)</th>
                </tr>
"""

        # 添加各医院均衡结果
        for sp in equilibrium_result.equilibrium_strategies:
            strategy_name = sp.strategy.name if hasattr(sp.strategy, 'name') else str(sp.strategy)
            payoff = equilibrium_result.expected_payoffs.get(sp.hospital_id, sp.payoff)
            html += f"""                <tr>
                    <td>{sp.hospital_id}</td>
                    <td>{strategy_name}</td>
                    <td>{payoff:.2f}</td>
                </tr>
"""

        html += """            </table>
            <p style="margin-top: 15px; color: #7f8c8d;">
                求解模式: """ + equilibrium_result.convergence_info.get("solver_mode", "unknown") + """
            </p>
        </div>

        <div class="card">
            <h2>🏥 各医院策略解读</h2>
            <table>
                <tr>
                    <th>医院名称</th>
                    <th>床位规模</th>
                    <th>策略建议</th>
                    <th>风险等级</th>
                </tr>
"""

        # 添加医院策略建议
        for hospital in game_state.hospitals:
            sp = equilibrium_result.get_payoffs().get(hospital.id) if hasattr(equilibrium_result, 'get_payoffs') else None
            strategy_profile = game_state.get_strategy_profile(hospital.id)
            strategy_name = strategy_profile.strategy.name if strategy_profile and hasattr(strategy_profile.strategy, 'name') else "实记账"

            # 风险评估
            if "多记账" in strategy_name or "激进" in strategy_name:
                risk_class = "risk-high"
                risk_text = "高风险"
            elif "少记账" in strategy_name or "保守" in strategy_name:
                risk_class = "risk-medium"
                risk_text = "中等风险"
            else:
                risk_class = "risk-low"
                risk_text = "低风险"

            html += f"""                <tr>
                    <td>{hospital.name}</td>
                    <td>{hospital.bed_count}床</td>
                    <td>{strategy_name}</td>
                    <td class="{risk_class}">{risk_text}</td>
                </tr>
"""

        html += """            </table>
        </div>

        <div class="card">
            <h2>⚠️ 结算黑洞风险评估</h2>
"""

        # 风险评估内容
        if gap_ratio > 0.1:
            risk_level = "high"
            risk_message = "资金缺口严重，建议立即介入审计"
        elif gap_ratio > 0.05:
            risk_level = "medium"
            risk_message = "资金缺口较大，建议加强监控"
        else:
            risk_level = "low"
            risk_message = "资金缺口可控，维持现状监控"

        risk_class = f"risk-{risk_level}"

        html += f"""            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{gap_ratio*100:.2f}%</div>
                    <div class="stat-label">缺口比例</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{len(gaming_transactions)}</div>
                    <div class="stat-label">博弈交易数</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{total_gap:.2f}</div>
                    <div class="stat-label">缺口金额(万)</div>
                </div>
            </div>
            <p style="margin-top: 15px; padding: 15px; background: #f8f9fa; border-radius: 8px;">
                总体风险评估: <span class="{risk_class}">{risk_message}</span>
            </p>
        </div>
"""

        # 添加可视化
        if game_tree_fig:
            html += """
        <div class="card">
            <h2>🌳 博弈树可视化</h2>
            <div class="visualization">
"""
            html += game_tree_fig.to_html(full_html=False, include_plotlyjs=False)
            html += """            </div>
        </div>
"""

        if sankey_fig:
            html += """
        <div class="card">
            <h2>💰 资金流向 Sankey 图</h2>
            <div class="visualization">
"""
            html += sankey_fig.to_html(full_html=False, include_plotlyjs=False)
            html += """            </div>
        </div>
"""

        html += """        <div class="footer">
            <p>本报告由医联体结算博弈结构可视化系统自动生成</p>
        </div>
    </div>
</body>
</html>"""

        return html

    def render_template(self, data: dict) -> str:
        """使用模板渲染报告.

        Args:
            data: 报告数据字典

        Returns:
            str: HTML 报告内容
        """
        game_state = data.get("game_state")
        equilibrium_result = data.get("equilibrium_result")
        sankey_fig = data.get("sankey_fig")
        game_tree_fig = data.get("game_tree_fig")

        return self.generate_report(game_state, equilibrium_result, sankey_fig, game_tree_fig)

    def export_html(self, report: str, filepath: str) -> None:
        """导出报告到文件.

        Args:
            report: HTML 报告内容
            filepath: 输出文件路径
        """
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)


if __name__ == "__main__":
    # 简单测试
    generator = ReportGenerator()
    print("ReportGenerator 初始化成功")