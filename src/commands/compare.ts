/**
 * compare 命令 - 对比 normal 和 gaming 场景的博弈均衡差异
 *
 * 支持功能：
 * - 对比 normal 场景和 gaming 场景的纳什均衡差异
 * - 分析各医院策略变化和收益变化
 * - 输出对比表格和关键发现
 */

import * as path from 'path';
import * as fs from 'fs';
import { Command } from 'commander';
import { PythonRunner } from '../python/runner';
import {
  printComparisonTable,
  EquilibriumResult,
  ComparisonData,
  HospitalStrategy,
} from '../formatter/table';
import { printStageTitle, printStageComplete, clearLine } from '../formatter/progress';
import { printSuccess, printError, printWarning, printInfo, printColoredTitle, colors } from '../formatter/colors';

/**
 * compare 命令选项接口
 */
export interface CompareOptions {
  hospitals: number;
  records: number;
  output: string;
  seed?: number;
  verbose: boolean;
}

/**
 * 对比结果接口
 */
export interface CompareResult {
  success: boolean;
  normal?: ScenarioResult;
  gaming?: ScenarioResult;
  diff?: DiffAnalysis;
  outputDir: string;
  error?: string;
}

/**
 * 场景结果接口
 */
export interface ScenarioResult {
  scenarioType: 'normal' | 'gaming';
  equilibrium?: EquilibriumResult;
  strategyProfile?: HospitalStrategy[];
  expectedPayoffs?: Record<string, number>;
  totalPayoff?: number;
}

/**
 * 差异分析接口
 */
export interface DiffAnalysis {
  strategyChanges: StrategyChange[];
  payoffDiffs: Record<string, number>;
  totalPayoffDiff: number;
  gamingLoss: number;
  keyFindings: string[];
}

/**
 * 策略变化接口
 */
export interface StrategyChange {
  hospitalId: string;
  hospitalName?: string;
  normalStrategy?: string;
  gamingStrategy?: string;
  payoffChange?: number;
}

/**
 * 运行 normal 场景
 * @param options 对比选项
 * @returns normal 场景结果
 */
export async function runNormalScenario(options: CompareOptions): Promise<ScenarioResult> {
  const runner = new PythonRunner();

  const result: ScenarioResult = {
    scenarioType: 'normal',
  };

  try {
    // 构建 Python CLI 参数
    const args: string[] = [
      '--hospitals', options.hospitals.toString(),
      '--records', options.records.toString(),
      '--scenario', 'normal',
      '--output', options.output,
    ];

    if (options.seed !== undefined) {
      args.push('--seed', options.seed.toString());
    }

    if (options.verbose) {
      printStageTitle('运行 Normal 场景');
    }

    const runResult = await runner.run('cli.py', args, 120000);

    if (!runResult.success) {
      printWarning(`Normal 场景执行失败: ${runResult.error}`);
      return result;
    }

    // 解析 JSON 输出
    const jsonOutput = runner.parse_json_output(runResult.stdout);
    if (jsonOutput) {
      result.equilibrium = jsonOutput as EquilibriumResult;
      result.strategyProfile = jsonOutput.equilibrium_strategies || [];
      result.expectedPayoffs = jsonOutput.expected_payoffs || {};
      result.totalPayoff = Object.values(jsonOutput.expected_payoffs as Record<string, number> || {}).reduce((sum: number, p: number) => sum + p, 0);
    }

    if (options.verbose) {
      printSuccess('Normal 场景执行完成');
    }

  } catch (err) {
    printWarning(`Normal 场景异常: ${err instanceof Error ? err.message : '未知错误'}`);
  }

  return result;
}

/**
 * 运行 gaming 场景
 * @param options 对比选项
 * @returns gaming 场景结果
 */
export async function runGamingScenario(options: CompareOptions): Promise<ScenarioResult> {
  const runner = new PythonRunner();

  const result: ScenarioResult = {
    scenarioType: 'gaming',
  };

  try {
    // 构建 Python CLI 参数
    const args: string[] = [
      '--hospitals', options.hospitals.toString(),
      '--records', options.records.toString(),
      '--scenario', 'gaming',
      '--output', options.output,
    ];

    if (options.seed !== undefined) {
      args.push('--seed', options.seed.toString());
    }

    if (options.verbose) {
      printStageTitle('运行 Gaming 场景');
    }

    const runResult = await runner.run('cli.py', args, 120000);

    if (!runResult.success) {
      printWarning(`Gaming 场景执行失败: ${runResult.error}`);
      return result;
    }

    // 解析 JSON 输出
    const jsonOutput = runner.parse_json_output(runResult.stdout);
    if (jsonOutput) {
      result.equilibrium = jsonOutput as EquilibriumResult;
      result.strategyProfile = jsonOutput.equilibrium_strategies || [];
      result.expectedPayoffs = jsonOutput.expected_payoffs || {};
      result.totalPayoff = Object.values(jsonOutput.expected_payoffs as Record<string, number> || {}).reduce((sum: number, p: number) => sum + p, 0);
    }

    if (options.verbose) {
      printSuccess('Gaming 场景执行完成');
    }

  } catch (err) {
    printWarning(`Gaming 场景异常: ${err instanceof Error ? err.message : '未知错误'}`);
  }

  return result;
}

/**
 * 差异分析
 * @param normalResult normal 场景结果
 * @param gamingResult gaming 场景结果
 * @returns 差异分析结果
 */
export function diffAnalysis(normalResult?: ScenarioResult, gamingResult?: ScenarioResult): DiffAnalysis | undefined {
  if (!normalResult || !gamingResult) {
    return undefined;
  }

  const result: DiffAnalysis = {
    strategyChanges: [],
    payoffDiffs: {},
    totalPayoffDiff: 0,
    gamingLoss: 0,
    keyFindings: [],
  };

  // 计算收益差异
  if (normalResult.expectedPayoffs && gamingResult.expectedPayoffs) {
    const allHospitals = new Set([
      ...Object.keys(normalResult.expectedPayoffs),
      ...Object.keys(gamingResult.expectedPayoffs),
    ]);

    allHospitals.forEach((hospitalId) => {
      const normalPayoff = normalResult.expectedPayoffs?.[hospitalId] || 0;
      const gamingPayoff = gamingResult.expectedPayoffs?.[hospitalId] || 0;
      const diff = gamingPayoff - normalPayoff;
      result.payoffDiffs[hospitalId] = diff;
    });
  }

  // 计算总收益差异
  const normalTotal = normalResult.totalPayoff || 0;
  const gamingTotal = gamingResult.totalPayoff || 0;
  result.totalPayoffDiff = gamingTotal - normalTotal;
  result.gamingLoss = Math.abs(result.totalPayoffDiff);

  // 分析策略变化
  if (normalResult.strategyProfile && gamingResult.strategyProfile) {
    const normalStrategies = new Map(
      normalResult.strategyProfile.map((s) => [s.hospital_id, s])
    );
    const gamingStrategies = new Map(
      gamingResult.strategyProfile.map((s) => [s.hospital_id, s])
    );

    const allHospitalIds = new Set([
      ...normalStrategies.keys(),
      ...gamingStrategies.keys(),
    ]);

    allHospitalIds.forEach((hospitalId) => {
      const normalStrategy = normalStrategies.get(hospitalId);
      const gamingStrategy = gamingStrategies.get(hospitalId);

      const normalName = normalStrategy?.strategy?.name || 'N/A';
      const gamingName = gamingStrategy?.strategy?.name || 'N/A';

      if (normalName !== gamingName) {
        result.strategyChanges.push({
          hospitalId,
          hospitalName: normalStrategy?.hospital_name || normalStrategy?.hospital_id || hospitalId,
          normalStrategy: normalName,
          gamingStrategy: gamingName,
          payoffChange: result.payoffDiffs[hospitalId],
        });
      }
    });
  }

  // 生成关键发现
  if (result.totalPayoffDiff < -0.01) {
    result.keyFindings.push(
      `Gaming 场景下总收益下降 ${Math.abs(result.totalPayoffDiff).toFixed(2)} 万，结算黑洞显著`
    );
  } else if (result.totalPayoffDiff > 0.01) {
    result.keyFindings.push(
      `Gaming 场景下总收益上升 ${result.totalPayoffDiff.toFixed(2)} 万，存在异常激励`
    );
  }

  if (result.strategyChanges.length > 0) {
    result.keyFindings.push(
      `${result.strategyChanges.length} 家医院的策略在 gaming 场景下发生变化`
    );
  }

  const mostAffected = Object.entries(result.payoffDiffs)
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
  if (mostAffected && Math.abs(mostAffected[1]) > 0.1) {
    result.keyFindings.push(
      `${mostAffected[0]} 收益变化最大，达 ${mostAffected[1].toFixed(2)} 万`
    );
  }

  if (result.keyFindings.length === 0) {
    result.keyFindings.push('两种场景下博弈结果差异不显著');
  }

  return result;
}

/**
 * 打印差异分析结果
 * @param diff 差异分析结果
 */
export function printDiffAnalysis(diff: DiffAnalysis): void {
  printColoredTitle('差异分析结果');

  // 打印关键发现
  if (diff.keyFindings.length > 0) {
    console.log(colors.header('  关键发现:'));
    diff.keyFindings.forEach((finding, idx) => {
      console.log(colors.warning(`  ${idx + 1}. ${finding}`));
    });
    console.log();
  }

  // 打印策略变化
  if (diff.strategyChanges.length > 0) {
    console.log(colors.header('  策略变化:'));
    diff.strategyChanges.forEach((change) => {
      const changeStr = change.payoffChange !== undefined
        ? `${change.payoffChange >= 0 ? '+' : ''}${change.payoffChange.toFixed(2)} 万`
        : '';
      console.log(
        `  - ${change.hospitalName || change.hospitalId}: ` +
        `${colors.muted(change.normalStrategy || 'N/A')} → ${colors.highlight(change.gamingStrategy || 'N/A')}` +
        (changeStr ? ` (${changeStr})` : '')
      );
    });
    console.log();
  }

  // 打印收益差异汇总
  console.log(colors.header('  收益差异汇总:'));
  Object.entries(diff.payoffDiffs).forEach(([hospital, diffAmt]) => {
    const sign = diffAmt >= 0 ? '+' : '';
    const color = diffAmt >= 0 ? colors.success : colors.warning;
    console.log(`  - ${hospital}: ${color(`${sign}${diffAmt.toFixed(2)} 万`)}`);
  });
  console.log();

  // 打印总收益差异
  const totalColor = diff.totalPayoffDiff >= 0 ? colors.success : colors.warning;
  const totalSign = diff.totalPayoffDiff >= 0 ? '+' : '';
  console.log(colors.muted('  ─'.repeat(25)));
  console.log(`  ${colors.muted('总收益差异:')} ${totalColor(`${totalSign}${diff.totalPayoffDiff.toFixed(2)} 万`)}`);
  if (diff.gamingLoss > 0.01) {
    console.log(`  ${colors.muted('结算黑洞:')} ${colors.warning(`${diff.gamingLoss.toFixed(2)} 万`)}`);
  }
  console.log();
}

/**
 * 打印对比表格
 * @param normalResult normal 场景结果
 * @param gamingResult gaming 场景结果
 */
export function printComparisonResults(normalResult: ScenarioResult, gamingResult: ScenarioResult): void {
  const comparisons: ComparisonData[] = [];

  if (normalResult.equilibrium) {
    comparisons.push({
      scenario_name: 'Normal（正常结算）',
      equilibrium_type: normalResult.equilibrium?.equilibrium_type || 'unknown',
      strategies: normalResult.strategyProfile || [],
      expected_payoffs: normalResult.expectedPayoffs || {},
      gaming_loss: 0,
    });
  }

  if (gamingResult.equilibrium) {
    comparisons.push({
      scenario_name: 'Gaming（博弈场景）',
      equilibrium_type: gamingResult.equilibrium?.equilibrium_type || 'unknown',
      strategies: gamingResult.strategyProfile || [],
      expected_payoffs: gamingResult.expectedPayoffs || {},
      gaming_loss: Math.abs(normalResult.totalPayoff && gamingResult.totalPayoff
        ? gamingResult.totalPayoff - normalResult.totalPayoff : 0),
    });
  }

  if (comparisons.length > 0) {
    printComparisonTable(comparisons);
  }
}

/**
 * 运行对比管道
 * @param options 对比选项
 * @returns 对比结果
 */
export async function runComparePipeline(options: CompareOptions): Promise<CompareResult> {
  const result: CompareResult = {
    success: false,
    outputDir: path.resolve(options.output),
  };

  try {
    // 检查 Python 环境
    if (options.verbose) {
      printStageTitle('环境检查');
    }
    const runner = new PythonRunner();
    const envCheck = await runner.check_python_environment();
    if (!envCheck.available) {
      result.error = `Python 环境不可用: ${envCheck.error}`;
      return result;
    }
    if (options.verbose) {
      printSuccess(`Python 环境: ${envCheck.version}`);
      printStageComplete('环境检查');
    }

    // 运行 normal 场景
    if (options.verbose) {
      printStageTitle('对比分析');
    }
    const normalResult = await runNormalScenario(options);
    result.normal = normalResult;

    // 运行 gaming 场景
    const gamingResult = await runGamingScenario(options);
    result.gaming = gamingResult;

    // 计算差异
    const diff = diffAnalysis(normalResult, gamingResult);
    result.diff = diff;

    if (options.verbose) {
      printStageComplete('对比分析');
    }

    result.success = true;

  } catch (err) {
    result.error = err instanceof Error ? err.message : '未知错误';
  }

  return result;
}

/**
 * 打印对比结果
 * @param result 对比结果
 * @param verbose 是否显示详细信息
 */
export function printCompareResult(result: CompareResult, verbose: boolean = false): void {
  if (!result.success) {
    printError('对比分析失败');
    if (result.error) {
      console.error(result.error);
    }
    return;
  }

  if (!result.normal || !result.gaming) {
    printWarning('部分场景执行失败，无法完成对比');
    return;
  }

  printColoredTitle('医联体结算博弈场景对比');

  // 打印对比表格
  printComparisonResults(result.normal, result.gaming);

  // 打印差异分析
  if (result.diff) {
    printDiffAnalysis(result.diff);
  }

  printSuccess('对比分析完成！');
  printInfo('使用 igt view 可在浏览器中打开 HTML 报告');
}

/**
 * 创建 compare 命令
 * @returns Commander 命令对象
 */
export function createCompareCommand(): Command {
  const compareCmd = new Command('compare');

  compareCmd
    .description('对比 normal 和 gaming 场景的纳什均衡差异')
    .option('-h, --hospitals <number>', '参与博弈的医院数量', '3')
    .option('-r, --records <number>', '生成的交易记录数量', '100')
    .option('-o, --output <dir>', '输出目录路径', 'output')
    .option('--seed <number>', '随机种子 (用于重现)')
    .option('-v, --verbose', '显示详细输出')
    .action(async (options) => {
      // 解析数字选项
      const compareOptions: CompareOptions = {
        hospitals: parseInt(options.hospitals, 10),
        records: parseInt(options.records, 10),
        output: options.output,
        seed: options.seed ? parseInt(options.seed, 10) : undefined,
        verbose: options.verbose || false,
      };

      // 参数验证
      if (isNaN(compareOptions.hospitals) || compareOptions.hospitals < 2) {
        printError('医院数量至少为2');
        process.exit(1);
      }

      if (isNaN(compareOptions.records) || compareOptions.records < 1) {
        printError('交易记录数量至少为1');
        process.exit(1);
      }

      // 执行对比
      try {
        const result = await runComparePipeline(compareOptions);
        printCompareResult(result, compareOptions.verbose);

        if (!result.success) {
          process.exit(1);
        }
      } catch (err) {
        printError('对比过程中发生错误');
        if (err instanceof Error) {
          console.error(err.message);
        }
        process.exit(1);
      }
    });

  return compareCmd;
}

export default createCompareCommand;