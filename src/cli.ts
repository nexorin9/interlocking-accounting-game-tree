#!/usr/bin/env node

/**
 * TypeScript CLI 主入口
 * 医联体结算博弈结构可视化系统 - TypeScript/Node.js CLI
 *
 * 支持命令：
 * - igt generate: 生成博弈场景并可视化
 * - igt view: 在浏览器中打开HTML报告
 * - igt compare: 对比normal和gaming场景差异
 * - igt simulate: 模拟博弈运行
 */

import { Command } from 'commander';
import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';

/**
 * CLI 参数定义
 */
export interface CLIArgs {
  hospitals: number;
  records: number;
  scenario: string;
  output: string;
}

/**
 * 运行结果
 */
export interface RunResult {
  success: boolean;
  stdout: string;
  stderr: string;
  returnCode: number;
}

/**
 * 解析命令行参数
 */
export function parseArgs(argv?: string[]): CLIArgs {
  const program = new Command();

  program
    .name('igt')
    .description('医联体结算博弈结构可视化系统\n医联体内部结算建模为非合作博弈，用纳什均衡求解器计算各方的策略均衡点')
    .version('1.0.0')
    .option('-H, --hospitals <number>', '医院数量', '3')
    .option('-R, --records <number>', '交易记录数量', '50')
    .option('-S, --scenario <type>', '场景类型 (normal/gaming/gaming_A/gaming_B/mixed)', 'gaming')
    .option('-O, --output <dir>', '输出目录', 'output');

  program.parse(argv || process.argv);

  const options = program.opts();

  return {
    hospitals: parseInt(options.hospitals, 10),
    records: parseInt(options.records, 10),
    scenario: options.scenario,
    output: options.output,
  };
}

/**
 * 验证参数合法性
 */
export function validateArgs(args: CLIArgs): void {
  if (isNaN(args.hospitals) || args.hospitals < 2 || args.hospitals > 10) {
    throw new Error('医院数量必须在2-10之间');
  }
  if (isNaN(args.records) || args.records < 1 || args.records > 1000) {
    throw new Error('交易记录数量必须在1-1000之间');
  }
  const validScenarios = ['normal', 'gaming', 'gaming_A', 'gaming_B', 'mixed'];
  if (!validScenarios.includes(args.scenario)) {
    throw new Error(`场景类型必须是: ${validScenarios.join('/')}`);
  }
  if (!args.output || args.output.trim() === '') {
    throw new Error('输出目录不能为空');
  }
}

/**
 * 调用Python子进程执行脚本
 */
export async function invokePython(script: string, args: string[]): Promise<RunResult> {
  return new Promise((resolve) => {
    const pythonScript = path.join(__dirname, '..', 'python', 'src', script);

    // 检查Python脚本是否存在
    if (!fs.existsSync(pythonScript)) {
      resolve({
        success: false,
        stdout: '',
        stderr: `Python脚本不存在: ${pythonScript}`,
        returnCode: 1,
      });
      return;
    }

    const child = spawn('python', [pythonScript, ...args], {
      cwd: path.join(__dirname, '..'),
      shell: true,
    });

    let stdout = '';
    let stderr = '';

    child.stdout?.on('data', (data) => {
      stdout += data.toString();
    });

    child.stderr?.on('data', (data) => {
      stderr += data.toString();
    });

    child.on('close', (code) => {
      resolve({
        success: code === 0,
        stdout,
        stderr,
        returnCode: code || 0,
      });
    });

    child.on('error', (err) => {
      resolve({
        success: false,
        stdout,
        stderr: err.message,
        returnCode: 1,
      });
    });
  });
}

/**
 * 格式化输出结果到终端
 */
export function displayResult(result: RunResult): void {
  if (result.stdout) {
    console.log(result.stdout);
  }
  if (!result.success && result.stderr) {
    console.error('错误:', result.stderr);
  }
}

/**
 * 格式化博弈结果摘要
 */
export function formatEquilibriumSummary(data: any): string {
  const lines: string[] = [];

  lines.push('='.repeat(60));
  lines.push('博弈均衡结果摘要');
  lines.push('='.repeat(60));

  if (data.equilibrium_type) {
    lines.push(`均衡类型: ${data.equilibrium_type}`);
  }

  if (data.equilibrium_strategies && Array.isArray(data.equilibrium_strategies)) {
    lines.push('\n均衡策略:');
    data.equilibrium_strategies.forEach((sp: any, idx: number) => {
      lines.push(`  ${idx + 1}. ${sp.hospital_id}: ${sp.strategy?.name || 'N/A'}`);
    });
  }

  if (data.expected_payoffs) {
    lines.push('\n预期收益:');
    Object.entries(data.expected_payoffs).forEach(([hospital, payoff]) => {
      lines.push(`  - ${hospital}: ${payoff}万`);
    });
  }

  lines.push('='.repeat(60));

  return lines.join('\n');
}

/**
 * 主函数
 */
export async function main(): Promise<void> {
  try {
    const args = parseArgs();
    validateArgs(args);

    // 调用Python CLI
    const pythonArgs = [
      '--hospitals', args.hospitals.toString(),
      '--records', args.records.toString(),
      '--scenario', args.scenario,
      '--output', args.output,
    ];

    console.log('正在调用Python核心模块...');
    console.log(`参数: ${pythonArgs.join(' ')}\n`);

    const result = await invokePython('cli.py', pythonArgs);
    displayResult(result);

    if (!result.success) {
      process.exit(result.returnCode);
    }
  } catch (error) {
    if (error instanceof Error) {
      console.error('参数错误:', error.message);
    }
    process.exit(1);
  }
}

// 如果是主模块，则执行主函数
if (require.main === module) {
  main();
}