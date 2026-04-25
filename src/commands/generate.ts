/**
 * generate 命令 - 生成博弈场景并可视化
 *
 * 支持功能：
 * - 生成医联体结算博弈场景数据
 * - 调用 Python 引擎求解纳什均衡
 * - 生成交互式可视化 HTML 报告
 */

import * as path from 'path';
import * as fs from 'fs';
import { Command } from 'commander';
import { PythonRunner } from '../python/runner';
import { printEquilibriumSummary, printFilePaths, EquilibriumResult } from '../formatter/table';
import { printStageTitle, printStageComplete, printGenerationProgress, clearLine } from '../formatter/progress';
import { printSuccess, printError, printWarning, printInfo, printColoredTitle } from '../formatter/colors';

/**
 * generate 命令选项接口
 */
export interface GenerateOptions {
  hospitals: number;
  records: number;
  scenario: 'normal' | 'gaming' | 'gaming_A' | 'gaming_B' | 'mixed';
  output: string;
  seed?: number;
  verbose: boolean;
}

/**
 * 生成结果接口
 */
export interface GenerationResult {
  success: boolean;
  equilibrium?: EquilibriumResult;
  outputDir: string;
  files?: {
    gameTree?: string;
    sankey?: string;
    report?: string;
    json?: string;
  };
  error?: string;
}

/**
 * 验证输出目录
 * @param dir 目录路径
 * @returns 是否有效
 */
export function validateOutputDir(dir: string): { valid: boolean; error?: string } {
  try {
    const resolved = path.resolve(dir);

    // 检查父目录是否存在
    const parentDir = path.dirname(resolved);
    if (!fs.existsSync(parentDir)) {
      return { valid: false, error: `父目录不存在: ${parentDir}` };
    }

    // 如果目录已存在，检查是否是目录
    if (fs.existsSync(resolved)) {
      if (!fs.statSync(resolved).isDirectory()) {
        return { valid: false, error: `路径已存在但不是目录: ${resolved}` };
      }
      return { valid: true };
    }

    return { valid: true };
  } catch (err) {
    return {
      valid: false,
      error: err instanceof Error ? err.message : '未知错误'
    };
  }
}

/**
 * 运行生成管道
 * @param options 生成选项
 * @returns 生成结果
 */
export async function runGeneratePipeline(options: GenerateOptions): Promise<GenerationResult> {
  const runner = new PythonRunner();
  const result: GenerationResult = {
    success: false,
    outputDir: path.resolve(options.output),
  };

  // 验证输出目录
  const validation = validateOutputDir(options.output);
  if (!validation.valid) {
    result.error = validation.error;
    return result;
  }

  try {
    // 检查 Python 环境
    if (options.verbose) {
      printStageTitle('环境检查');
    }
    const envCheck = await runner.check_python_environment();
    if (!envCheck.available) {
      result.error = `Python 环境不可用: ${envCheck.error}`;
      return result;
    }
    if (options.verbose) {
      printSuccess(`Python 环境: ${envCheck.version}`);
      printStageComplete('环境检查');
    }

    // 构建 Python CLI 参数
    const args: string[] = [
      '--hospitals', options.hospitals.toString(),
      '--records', options.records.toString(),
      '--scenario', options.scenario,
      '--output', options.output,
    ];

    if (options.seed !== undefined) {
      args.push('--seed', options.seed.toString());
    }

    if (options.verbose) {
      args.push('--verbose');
    }

    // 执行 Python 脚本
    if (options.verbose) {
      printStageTitle('生成博弈场景');
      printGenerationProgress('生成', 10, '正在生成医院数据...');
    }

    const runResult = await runner.run('cli.py', args, 120000);

    if (!runResult.success) {
      result.error = runResult.error || `Python 脚本执行失败 (code: ${runResult.returnCode})`;
      if (runResult.stderr) {
        result.error += `\n${runResult.stderr}`;
      }
      return result;
    }

    if (options.verbose) {
      printGenerationProgress('生成', 50, '正在求解均衡...');
    }

    // 解析 JSON 输出
    const jsonOutput = runner.parse_json_output(runResult.stdout);
    if (jsonOutput) {
      result.equilibrium = jsonOutput as EquilibriumResult;
    }

    if (options.verbose) {
      printGenerationProgress('生成', 80, '正在生成可视化...');
    }

    // 确定输出文件路径
    const reportsDir = path.join(options.output, 'reports');
    const scenariosDir = path.join(options.output, 'scenarios');

    result.files = {
      report: path.join(reportsDir, 'analysis_report.html'),
      gameTree: path.join(reportsDir, 'game_tree.html'),
      sankey: path.join(reportsDir, 'sankey.html'),
    };

    // 查找 JSON 文件
    if (fs.existsSync(scenariosDir)) {
      const jsonFiles = fs.readdirSync(scenariosDir)
        .filter(f => f.endsWith('.json'))
        .sort()
        .reverse();
      if (jsonFiles.length > 0) {
        result.files.json = path.join(scenariosDir, jsonFiles[0]);
      }
    }

    result.success = true;

    if (options.verbose) {
      clearLine();
      printStageComplete('生成博弈场景');
    }

  } catch (err) {
    result.error = err instanceof Error ? err.message : '未知错误';
  }

  return result;
}

/**
 * 打印生成结果
 * @param result 生成结果
 * @param verbose 是否显示详细信息
 */
export function printGenerationResult(result: GenerationResult, verbose: boolean = false): void {
  if (!result.success) {
    printError('生成失败');
    if (result.error) {
      console.error(result.error);
    }
    return;
  }

  printColoredTitle('医联体结算博弈生成完成');

  // 打印均衡结果
  if (result.equilibrium) {
    printEquilibriumSummary(result.equilibrium);
  }

  // 打印文件路径
  if (result.files) {
    printFilePaths(result.files);
  }

  printSuccess('生成完成！');
  printInfo('使用 igt view 可在浏览器中打开 HTML 报告');
}

/**
 * 创建 generate 命令
 * @returns Commander 命令对象
 */
export function createGenerateCommand(): Command {
  const generateCmd = new Command('generate');

  generateCmd
    .description('生成医联体结算博弈场景并求解纳什均衡')
    .option('-h, --hospitals <number>', '参与博弈的医院数量', '3')
    .option('-r, --records <number>', '生成的交易记录数量', '100')
    .option('-s, --scenario <type>', '博弈场景类型 (normal/gaming/gaming_A/gaming_B/mixed)', 'gaming')
    .option('-o, --output <dir>', '输出目录路径', 'output')
    .option('--seed <number>', '随机种子 (用于重现)')
    .option('-v, --verbose', '显示详细输出')
    .action(async (options) => {
      // 解析数字选项
      const generateOptions: GenerateOptions = {
        hospitals: parseInt(options.hospitals, 10),
        records: parseInt(options.records, 10),
        scenario: options.scenario as GenerateOptions['scenario'],
        output: options.output,
        seed: options.seed ? parseInt(options.seed, 10) : undefined,
        verbose: options.verbose || false,
      };

      // 参数验证
      if (isNaN(generateOptions.hospitals) || generateOptions.hospitals < 2) {
        printError('医院数量至少为2');
        process.exit(1);
      }

      if (isNaN(generateOptions.records) || generateOptions.records < 1) {
        printError('交易记录数量至少为1');
        process.exit(1);
      }

      const validScenarios = ['normal', 'gaming', 'gaming_A', 'gaming_B', 'mixed'];
      if (!validScenarios.includes(generateOptions.scenario)) {
        printError(`场景类型必须是以下之一: ${validScenarios.join(', ')}`);
        process.exit(1);
      }

      // 执行生成
      try {
        const result = await runGeneratePipeline(generateOptions);
        printGenerationResult(result, generateOptions.verbose);

        if (!result.success) {
          process.exit(1);
        }
      } catch (err) {
        printError('生成过程中发生错误');
        if (err instanceof Error) {
          console.error(err.message);
        }
        process.exit(1);
      }
    });

  return generateCmd;
}

export default createGenerateCommand;