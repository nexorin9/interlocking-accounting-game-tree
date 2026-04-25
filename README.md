# 医联体结算博弈结构可视化系统

将医联体内部结算建模为非合作博弈，用纳什均衡求解器计算各方的策略均衡点，通过 Plotly 交互式博弈树/Sankey 图可视化展示各机构在「多记账 vs 少付出」策略空间中的博弈结构，帮助联盟办理解结算黑洞根源。

## 核心功能

- **博弈建模**：将医联体成员医院建模为博弈参与者，支持实记账、适度多记账、激进多记账、适度少记账、激进少记账等策略空间
- **纳什均衡求解**：支持纯策略均衡和混合策略均衡求解，自动选择最优求解方法
- **交互式可视化**：Plotly 博弈树展示决策节点与收益标注，Sankey 图展示资金流向结构
- **场景对比**：生成 normal_scenario 和 gaming_scenario，对比正常结算与博弈后差异
- **综合分析报告**：自动生成 HTML 分析报告，包含博弈概览、均衡结果解读、策略推荐

## 技术架构

```
interlocking-accounting-game-tree/
├── python/                    # Python 博弈引擎
│   └── src/
│       ├── models/            # 数据模型（Hospital、Strategy、GameState、TransactionRecord）
│       ├── solver/            # Nash 均衡求解器（纯策略/混合策略）
│       ├── simulator/         # 数据模拟器（医院生成器、交易生成器、场景生成器）
│       └── visualizer/        # 可视化引擎（博弈树、Sankey、报告）
├── src/                       # TypeScript/Node.js CLI
│   ├── cli.ts                 # 主入口
│   ├── python/                # Python 子进程封装
│   ├── formatter/             # 输出格式化
│   └── commands/              # 子命令（generate、view、compare）
└── output/                    # 输出目录
    ├── scenarios/             # JSON 场景数据
    ├── reports/               # HTML 报告
    └── logs/                  # 运行日志
```

## 安装步骤

### Python 环境

```bash
cd interlocking-accounting-game-tree
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Node.js 环境

```bash
npm install
npm run build  # 编译 TypeScript
```

## 使用示例

### 生成博弈分析

```bash
# 通过 Python CLI 直接运行
python -m python.src.cli --hospitals 3 --records 100 --scenario gaming --output output/

# 或通过 Node.js CLI 运行
./dist/index.js generate --hospitals 3 --records 100 --scenario gaming --output output/
```

### 查看生成的 HTML 报告

```bash
./dist/index.js view --file output/reports/game_analysis_*.html

# 自动打开最新报告
./dist/index.js view
```

### 对比 normal vs gaming 场景

```bash
./dist/index.js compare --hospitals 3 --records 100
```

### CLI 帮助信息

```bash
./dist/index.js --help          # 显示帮助信息
./dist/index.js --examples     # 显示详细使用示例
./dist/index.js --version      # 显示版本号
./dist/index.js generate --help
```

### 详细使用示例

```bash
# 1. 生成博弈场景（推荐入门命令）
igt generate --hospitals 3 --records 100 --scenario gaming
# 生成 3 家医院、100 条交易记录的博弈场景，使用 gaming 模式

# 2. 生成正常结算场景对比
igt generate --hospitals 3 --records 100 --scenario normal
# 生成正常结算场景，用于与 gaming 场景对比

# 3. 对比 normal vs gaming 场景差异
igt compare --hospitals 3 --records 100
# 对比两种场景下的纳什均衡差异

# 4. 在浏览器中打开生成的报告
igt view
igt view --latest
# 打开 output/reports/ 下的 HTML 报告

# 5. 指定输出目录
igt generate --hospitals 4 --output my_output
# 将输出文件保存到 my_output/ 目录

# 6. 使用随机种子重现结果
igt generate --hospitals 3 --seed 42
# 使用固定种子确保结果可重现

# 7. 详细输出模式
igt generate --hospitals 3 --verbose
# 显示详细的执行过程和进度

# 8. 调试模式
igt -d generate --hospitals 3
# 启用调试输出，查看内部状态
```

### 场景类型说明

| 场景类型 | 说明 |
|---------|------|
| `normal` | 正常结算场景，各方诚实记账 |
| `gaming` | 博弈场景，存在多记账/少记账行为 |
| `gaming_A` | 激进多记账场景 |
| `gaming_B` | 激进少记账场景 |
| `mixed` | 混合场景，不同机构不同策略 |

## 输出说明

| 输出类型 | 路径 | 说明 |
|---------|------|------|
| 场景 JSON | `output/scenarios/*.json` | 博弈场景完整数据 |
| 博弈树 HTML | `output/reports/game_tree_*.html` | 交互式博弈树可视化 |
| Sankey HTML | `output/reports/sankey_*.html` | 资金流向图 |
| 综合报告 HTML | `output/reports/report_*.html` | 完整分析报告 |
| 运行日志 | `output/logs/*.log` | 调试信息 |

## 项目说明

本项目用于研究和教育目的，帮助理解医联体内部结算的博弈结构。实际应用中需结合真实数据和业务场景进行调整。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
