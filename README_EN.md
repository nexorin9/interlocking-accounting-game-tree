# Interlocking Accounting Game Theory Visualization System

Models internal settlement within medical alliances as a non-cooperative game, uses Nash equilibrium solver to calculate strategic equilibrium points for all parties, and visualizes the game structure across institutions in the "over-billing vs under-delivery" strategy space through Plotly interactive game trees / Sankey diagrams, helping the alliance office understand the root causes of settlement black holes.

## Core Features

- **Game Theory Modeling**: Models medical alliance member hospitals as game participants, supporting strategy spaces such as honest billing, moderately over-billing, aggressively over-billing, moderately under-billing, and aggressively under-billing
- **Nash Equilibrium Solver**: Supports pure-strategy and mixed-strategy equilibrium solving, automatically selecting the optimal solving method
- **Interactive Visualization**: Plotly game trees display decision nodes and payoff annotations; Sankey diagrams show capital flow structure
- **Scenario Comparison**: Generates normal_scenario and gaming_scenario to compare normal settlement vs post-game differences
- **Comprehensive Analysis Report**: Automatically generates HTML analysis reports containing game overview, equilibrium result interpretation, and strategy recommendations

## Technical Architecture

```
interlocking-accounting-game-tree/
├── python/                    # Python game engine
│   └── src/
│       ├── models/            # Data models (Hospital, Strategy, GameState, TransactionRecord)
│       ├── solver/            # Nash equilibrium solver (pure/mixed strategy)
│       ├── simulator/         # Data simulator (hospital generator, transaction generator, scenario generator)
│       └── visualizer/       # Visualization engine (game tree, Sankey, report)
├── src/                       # TypeScript/Node.js CLI
│   ├── cli.ts                 # Main entry point
│   ├── python/                # Python subprocess wrapper
│   ├── formatter/            # Output formatter
│   └── commands/             # Subcommands (generate, view, compare)
└── output/                    # Output directory
    ├── scenarios/            # JSON scenario data
    ├── reports/              # HTML reports
    └── logs/                 # Runtime logs
```

## Installation

### Python Environment

```bash
cd interlocking-accounting-game-tree
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Node.js Environment

```bash
npm install
npm run build  # Compile TypeScript
```

## Usage Examples

### Generate Game Analysis

```bash
# Run directly via Python CLI
python -m python.src.cli --hospitals 3 --records 100 --scenario gaming --output output/

# Or run via Node.js CLI
./dist/index.js generate --hospitals 3 --records 100 --scenario gaming --output output/
```

### View Generated HTML Report

```bash
./dist/index.js view --file output/reports/game_analysis_*.html

# Automatically open the latest report
./dist/index.js view
```

### Compare normal vs gaming scenarios

```bash
./dist/index.js compare --hospitals 3 --records 100
```

### CLI Help

```bash
./dist/index.js --help          # Show help information
./dist/index.js --examples      # Show detailed usage examples
./dist/index.js --version       # Show version number
./dist/index.js generate --help
```

### Detailed Usage Examples

```bash
# 1. Generate game scenario (recommended starter command)
igt generate --hospitals 3 --records 100 --scenario gaming
# Generate a game scenario with 3 hospitals, 100 transaction records, using gaming mode

# 2. Generate normal settlement scenario for comparison
igt generate --hospitals 3 --records 100 --scenario normal
# Generate a normal settlement scenario for comparison with gaming scenario

# 3. Compare normal vs gaming scenario differences
igt compare --hospitals 3 --records 100
# Compare Nash equilibrium differences between the two scenarios

# 4. Open generated report in browser
igt view
igt view --latest
# Open HTML reports under output/reports/

# 5. Specify output directory
igt generate --hospitals 4 --output my_output
# Save output files to my_output/ directory

# 6. Use random seed for reproducible results
igt generate --hospitals 3 --seed 42
# Use fixed seed to ensure reproducible results

# 7. Verbose output mode
igt generate --hospitals 3 --verbose
# Show detailed execution process and progress

# 8. Debug mode
igt -d generate --hospitals 3
# Enable debug output to view internal state
```

### Scenario Type Description

| Scenario Type | Description |
|--------------|-------------|
| `normal` | Normal settlement scenario, all parties bill honestly |
| `gaming` | Game scenario with over-billing/under-billing behaviors |
| `gaming_A` | Aggressive over-billing scenario |
| `gaming_B` | Aggressive under-billing scenario |
| `mixed` | Mixed scenario, different institutions with different strategies |

## Output Description

| Output Type | Path | Description |
|------------|------|-------------|
| Scenario JSON | `output/scenarios/*.json` | Complete game scenario data |
| Game Tree HTML | `output/reports/game_tree_*.html` | Interactive game tree visualization |
| Sankey HTML | `output/reports/sankey_*.html` | Capital flow diagram |
| Comprehensive Report HTML | `output/reports/report_*.html` | Complete analysis report |
| Runtime Logs | `output/logs/*.log` | Debug information |

## Project Disclaimer

This project is for research and educational purposes, helping to understand the game theory structure of medical alliance internal settlements. Practical applications require adjustment based on real data and business scenarios.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
