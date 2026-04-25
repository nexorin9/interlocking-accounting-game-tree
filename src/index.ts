/**
 * 主程序入口 - 医联体结算博弈结构可视化系统
 *
 * 整合所有子命令，提供统一的 CLI 界面
 *
 * 支持命令：
 * - igt generate: 生成博弈场景并可视化
 * - igt view: 在浏览器中打开HTML报告
 * - igt compare: 对比normal和gaming场景差异
 * - igt simulate: 模拟博弈运行
 */

import { Command } from 'commander';
import { createGenerateCommand } from './commands/generate';
import { createViewCommand } from './commands/view';
import { createCompareCommand } from './commands/compare';
import { printError, printWarning, printColoredTitle, colors } from './formatter/colors';

/**
 * 全局错误处理函数
 * @param error 错误对象
 */
export function errorHandler(error: Error): void {
  printError('执行出错');

  // 根据错误类型提供友好的错误信息
  if (error.message.includes('Python')) {
    printWarning('Python 环境可能未正确配置');
    printWarning('请确保已安装 Python 3.8+ 并将其添加到 PATH');
  } else if (error.message.includes('ENOENT') || error.message.includes('not found')) {
    printWarning('找不到必要的文件或目录');
    printWarning('请检查项目是否正确安装 (npm install)');
  } else if (error.message.includes('EACCES') || error.message.includes('permission')) {
    printWarning('权限不足');
    printWarning('请尝试使用管理员权限运行');
  }

  console.error('\n错误详情:');
  console.error(colors.muted(error.message));

  // 开发模式下显示堆栈跟踪
  if (process.env.NODE_ENV === 'development' || process.env.DEBUG) {
    console.error('\n堆栈跟踪:');
    console.error(error.stack);
  }

  process.exit(1);
}

/**
 * 打印详细使用示例
 */
function printExamples(): void {
  console.log();
  printColoredTitle('igt 使用示例');
  console.log();

  console.log(colors.highlight('1. 生成博弈场景（推荐入门命令）'));
  console.log('  $ igt generate --hospitals 3 --records 100 --scenario gaming');
  console.log('  生成 3 家医院、100 条交易记录的博弈场景，使用 gaming 模式');
  console.log();

  console.log(colors.highlight('2. 生成正常结算场景对比'));
  console.log('  $ igt generate --hospitals 3 --records 100 --scenario normal');
  console.log('  生成正常结算场景，用于与 gaming 场景对比');
  console.log();

  console.log(colors.highlight('3. 对比 normal vs gaming 场景差异'));
  console.log('  $ igt compare --hospitals 3 --records 100');
  console.log('  对比两种场景下的纳什均衡差异');
  console.log();

  console.log(colors.highlight('4. 在浏览器中打开生成的报告'));
  console.log('  $ igt view');
  console.log('  $ igt view --latest');
  console.log('  打开 output/reports/ 下的 HTML 报告');
  console.log();

  console.log(colors.highlight('5. 指定输出目录'));
  console.log('  $ igt generate --hospitals 4 --output my_output');
  console.log('  将输出文件保存到 my_output/ 目录');
  console.log();

  console.log(colors.highlight('6. 使用随机种子重现结果'));
  console.log('  $ igt generate --hospitals 3 --seed 42');
  console.log('  使用固定种子确保结果可重现');
  console.log();

  console.log(colors.highlight('7. 详细输出模式'));
  console.log('  $ igt generate --hospitals 3 --verbose');
  console.log('  显示详细的执行过程和进度');
  console.log();

  console.log(colors.highlight('8. 调试模式'));
  console.log('  $ igt -d generate --hospitals 3');
  console.log('  启用调试输出，查看内部状态');
  console.log();

  console.log(colors.highlight('场景类型说明:'));
  console.log('  normal   - 正常结算场景，各方诚实记账');
  console.log('  gaming   - 博弈场景，存在多记账/少记账行为');
  console.log('  gaming_A - 激进多记账场景');
  console.log('  gaming_B - 激进少记账场景');
  console.log('  mixed    - 混合场景，不同机构不同策略');
  console.log();

  console.log(colors.muted('详细文档请参考项目 README.md'));
  console.log();
}

/**
 * 创建主程序
 * @returns Commander 程序实例
 */
export function createProgram(): Command {
  const program = new Command();

  // 全局配置
  program
    .name('igt')
    .description(
      '医联体结算博弈结构可视化系统\n' +
      '将医联体内部结算建模为非合作博弈，用纳什均衡求解器\n' +
      '计算各方的策略均衡点，通过交互式图表可视化展示博弈结构'
    )
    .version('1.0.0', '-v, --version', '显示版本信息')
    .helpOption('-h, --help', '显示帮助信息')
    .addHelpText(
      'after',
      `
示例:
  $ igt generate --hospitals 3 --scenario gaming
  $ igt view --output output
  $ igt compare --hospitals 3 --records 100
  $ igt simulate --rounds 10

文档:
  详细文档请参考项目 README.md`
    );

  // 注册子命令
  program.addCommand(createGenerateCommand());
  program.addCommand(createViewCommand());
  program.addCommand(createCompareCommand());
  program.addCommand(createSimulateCommand());

  // 全局选项
  program
    .option('-d, --debug', '启用调试模式')
    .option('-e, --examples', '显示详细使用示例')
    .hook('preAction', (thisCommand) => {
      const opts = thisCommand.opts();
      // 处理 --examples 选项
      if (opts.examples) {
        printExamples();
        process.exit(0);
      }
      // 调试模式下打印更多信息
      if (opts.debug) {
        console.log(colors.muted('[DEBUG] 命令参数:'), thisCommand.args);
        console.log(colors.muted('[DEBUG] 选项:'), thisCommand.opts());
      }
    });

  return program;
}

/**
 * 创建 simulate 子命令（模拟博弈运行）
 * @returns Commander 命令对象
 */
function createSimulateCommand(): Command {
  const simulateCmd = new Command('simulate');

  simulateCmd
    .description('模拟博弈运行（多次迭代计算均衡）')
    .option('-r, --rounds <number>', '模拟轮次', '10')
    .option('-h, --hospitals <number>', '参与博弈的医院数量', '3')
    .option('-o, --output <dir>', '输出目录路径', 'output')
    .option('--seed <number>', '随机种子')
    .option('-v, --verbose', '显示详细输出')
    .action(async (options) => {
      printColoredTitle('模拟博弈运行');

      const rounds = parseInt(options.rounds, 10);
      const hospitals = parseInt(options.hospitals, 10);

      if (isNaN(rounds) || rounds < 1) {
        printError('模拟轮次必须大于0');
        process.exit(1);
      }

      if (isNaN(hospitals) || hospitals < 2) {
        printError('医院数量至少为2');
        process.exit(1);
      }

      console.log(colors.muted(`模拟参数:`));
      console.log(`  轮次: ${rounds}`);
      console.log(`  医院数量: ${hospitals}`);
      console.log(`  输出目录: ${options.output}`);
      console.log();

      printWarning('simulate 命令正在开发中...');
      printWarning('当前版本请使用 generate 命令生成单次博弈场景');
      printWarning('或使用 compare 命令对比不同场景');

      // TODO: 实现多次迭代模拟逻辑
      // 1. 运行多次 generate
      // 2. 收集每次的均衡结果
      // 3. 计算统计信息（平均收益、策略分布等）
      // 4. 生成模拟报告

      console.log();
      printColoredTitle('模拟结果（占位）');
      console.log(colors.muted('模拟功能开发中...'));
    });

  return simulateCmd;
}

/**
 * 主函数
 */
export async function main(): Promise<void> {
  try {
    // 在 Commander 解析之前处理 --examples 选项
    if (process.argv.includes('--examples') || process.argv.includes('-e')) {
      printExamples();
      process.exit(0);
    }

    const program = createProgram();
    program.parse(process.argv);
  } catch (error) {
    if (error instanceof Error) {
      errorHandler(error);
    } else {
      printError('发生未知错误');
      console.error(error);
      process.exit(1);
    }
  }
}

// 如果是主模块，则执行主函数
if (require.main === module) {
  main();
}

export default main;