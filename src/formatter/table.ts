/**
 * 博弈结果表格格式化
 * 医联体结算博弈结构可视化系统
 *
 * 格式化输出博弈均衡结果、对比表格等
 */

import colors, { printColoredTitle, printLabeledValue, separator } from './colors';

/**
 * 医院策略信息
 */
export interface HospitalStrategy {
  hospital_id: string;
  hospital_name?: string;
  strategy: {
    name: string;
    payoff_modifier?: number;
  };
  expected_payoff?: number;
  best_response?: boolean;
}

/**
 * 均衡结果数据
 */
export interface EquilibriumResult {
  equilibrium_type: string;
  equilibrium_strategies: HospitalStrategy[];
  expected_payoffs?: Record<string, number>;
  convergence_info?: {
    iterations: number;
    converged: boolean;
  };
}

/**
 * 对比数据
 */
export interface ComparisonData {
  scenario_name: string;
  equilibrium_type: string;
  strategies: HospitalStrategy[];
  expected_payoffs: Record<string, number>;
  gaming_loss?: number;
}

/**
 * 表格列定义
 */
interface TableColumn {
  header: string;
  width: number;
  align?: 'left' | 'center' | 'right';
}

/**
 * 格式化表格单元格
 */
function formatCell(value: string, width: number, align: 'left' | 'center' | 'right' = 'left'): string {
  const str = String(value);
  const padding = width - str.length;

  if (padding <= 0) {
    return str.substring(0, width);
  }

  switch (align) {
    case 'center':
      return ' '.repeat(Math.floor(padding / 2)) + str + ' '.repeat(Math.ceil(padding / 2));
    case 'right':
      return ' '.repeat(padding) + str;
    default:
      return str + ' '.repeat(padding);
  }
}

/**
 * 打印均衡结果摘要
 */
export function printEquilibriumSummary(result: EquilibriumResult): void {
  printColoredTitle('博弈均衡结果摘要');

  // 均衡类型
  printLabeledValue('均衡类型', result.equilibrium_type, colors.highlight);
  console.log();

  // 策略列表
  console.log(colors.header('  医院策略配置:'));
  console.log(separator());

  // 表头
  const columns: TableColumn[] = [
    { header: '医院ID', width: 12, align: 'left' },
    { header: '医院名称', width: 16, align: 'left' },
    { header: '策略', width: 20, align: 'left' },
    { header: '预期收益(万)', width: 14, align: 'right' },
  ];

  // 打印表头
  const headerRow = columns.map((col) => formatCell(col.header, col.width, 'center')).join(' │ ');
  console.log(colors.muted(`  ${headerRow}`));
  console.log(separator());

  // 打印数据行
  result.equilibrium_strategies.forEach((sp, idx) => {
    const row = [
      formatCell(sp.hospital_id, columns[0].width),
      formatCell(sp.hospital_name || sp.hospital_id, columns[1].width),
      formatCell(sp.strategy?.name || 'N/A', columns[2].width),
      formatCell(sp.expected_payoff?.toFixed(2) || '-', columns[3].width, 'right'),
    ].join(' │ ');

    // 均衡节点用高亮
    if (sp.best_response) {
      console.log(colors.success(`  ${row}`));
    } else {
      console.log(`  ${row}`);
    }
  });

  console.log(separator());
  console.log();

  // 预期总收益
  if (result.expected_payoffs) {
    console.log(colors.header('  各医院预期收益:'));
    Object.entries(result.expected_payoffs).forEach(([hospital, payoff]) => {
      printLabeledValue(hospital, `${payoff.toFixed(2)} 万`, colors.success);
    });
    console.log();

    // 计算总收益
    const totalPayoff = Object.values(result.expected_payoffs).reduce((sum, p) => sum + p, 0);
    printLabeledValue('预期总收益', `${totalPayoff.toFixed(2)} 万`, colors.highlight);
    console.log();
  }

  // 收敛信息
  if (result.convergence_info) {
    const convInfo = result.convergence_info;
    const status = convInfo.converged ? colors.success('已收敛') : colors.warning('未收敛');
    printLabeledValue('迭代次数', convInfo.iterations.toString(), colors.info);
    printLabeledValue('收敛状态', status, convInfo.converged ? colors.success : colors.warning);
    console.log();
  }
}

/**
 * 打印对比表格
 */
export function printComparisonTable(comparisons: ComparisonData[]): void {
  if (comparisons.length === 0) {
    console.log(colors.warning('没有可对比的数据'));
    return;
  }

  printColoredTitle('场景对比分析');

  comparisons.forEach((comp, idx) => {
    console.log(colors.header(`\n📊 场景 ${idx + 1}: ${comp.scenario_name}`));
    console.log(separator());

    printLabeledValue('均衡类型', comp.equilibrium_type, colors.highlight);

    // 表格头
    const columns: TableColumn[] = [
      { header: '医院', width: 14, align: 'left' },
      { header: '策略', width: 20, align: 'left' },
      { header: '收益(万)', width: 12, align: 'right' },
    ];

    const headerRow = columns.map((col) => formatCell(col.header, col.width, 'center')).join(' │ ');
    console.log(colors.muted(`  ${headerRow}`));
    console.log(separator());

    // 数据行
    comp.strategies.forEach((sp) => {
      const row = [
        formatCell(sp.hospital_name || sp.hospital_id, columns[0].width),
        formatCell(sp.strategy?.name || 'N/A', columns[1].width),
        formatCell(sp.expected_payoff?.toFixed(2) || '-', columns[2].width, 'right'),
      ].join(' │ ');
      console.log(`  ${row}`);
    });

    console.log(separator());

    // 总收益
    const totalPayoff = Object.values(comp.expected_payoffs).reduce((sum, p) => sum + p, 0);
    printLabeledValue('总收益', `${totalPayoff.toFixed(2)} 万`, colors.highlight);

    // 博弈损失（如果有）
    if (comp.gaming_loss !== undefined) {
      const lossColor = comp.gaming_loss > 0 ? colors.warning : colors.success;
      printLabeledValue('结算黑洞', `${comp.gaming_loss.toFixed(2)} 万`, lossColor);
    }
  });

  console.log();

  // 如果有多个场景，输出对比总结
  if (comparisons.length >= 2) {
    printComparisonSummary(comparisons);
  }
}

/**
 * 打印对比总结
 */
function printComparisonSummary(comparisons: ComparisonData[]): void {
  console.log(colors.header('\n📈 对比总结:'));
  console.log(separator());

  const scenarios = comparisons.map((c) => c.scenario_name);
  const totalPayoffs = comparisons.map((c) =>
    Object.values(c.expected_payoffs).reduce((sum, p) => sum + p, 0)
  );

  const maxPayoff = Math.max(...totalPayoffs);
  const minPayoff = Math.min(...totalPayoffs);
  const payoffDiff = maxPayoff - minPayoff;

  scenarios.forEach((name, idx) => {
    const isMax = totalPayoffs[idx] === maxPayoff;
    const isMin = totalPayoffs[idx] === minPayoff;
    const label = isMax ? '(最高)' : isMin ? '(最低)' : '';
    const color = isMax ? colors.success : isMin ? colors.warning : colors.primary;

    printLabeledValue(name, `${totalPayoffs[idx].toFixed(2)} 万 ${label}`, color);
  });

  console.log();
  printLabeledValue('收益差距', `${payoffDiff.toFixed(2)} 万`, colors.highlight);

  if (payoffDiff > 0) {
    const worstScenario = scenarios[totalPayoffs.indexOf(minPayoff)];
    const bestScenario = scenarios[totalPayoffs.indexOf(maxPayoff)];
    console.log(colors.warning(`\n⚠ ${worstScenario} 相比 ${bestScenario} 收益低 ${payoffDiff.toFixed(2)} 万`));
  }
}

/**
 * 打印简洁的博弈结果（适合日志）
 */
export function printCompactSummary(result: EquilibriumResult): void {
  const strategyNames = result.equilibrium_strategies
    .map((sp) => sp.strategy?.name || '?')
    .join(', ');

  console.log(colors.muted(`[均衡] ${result.equilibrium_type} | ${strategyNames}`));
}

/**
 * 打印文件路径信息
 */
export function printFilePaths(paths: {
  gameTree?: string;
  sankey?: string;
  report?: string;
  json?: string;
}): void {
  printColoredTitle('生成文件');

  if (paths.gameTree) {
    printLabeledValue('博弈树', paths.gameTree, colors.info);
  }
  if (paths.sankey) {
    printLabeledValue('资金流向图', paths.sankey, colors.info);
  }
  if (paths.report) {
    printLabeledValue('分析报告', paths.report, colors.info);
  }
  if (paths.json) {
    printLabeledValue('JSON数据', paths.json, colors.info);
  }

  console.log();
  console.log(colors.muted('  使用 igt view 可在浏览器中打开HTML报告'));
}

export default {
  printEquilibriumSummary,
  printComparisonTable,
  printCompactSummary,
  printFilePaths,
};
