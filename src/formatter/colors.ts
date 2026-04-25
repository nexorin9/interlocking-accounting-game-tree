/**
 * 终端颜色输出封装
 * 医联体结算博弈结构可视化系统
 *
 * 基于 chalk 封装终端颜色输出
 */

import chalk from 'chalk';

/**
 * 颜色配置接口
 */
export interface ColorConfig {
  primary: chalk.Chalk;
  secondary: chalk.Chalk;
  success: chalk.Chalk;
  warning: chalk.Chalk;
  error: chalk.Chalk;
  info: chalk.Chalk;
  muted: chalk.Chalk;
  header: chalk.Chalk;
  highlight: chalk.Chalk;
}

/**
 * 默认颜色配置（支持自动检测终端颜色）
 */
export const colors: ColorConfig = {
  primary: chalk.blue,
  secondary: chalk.cyan,
  success: chalk.green,
  warning: chalk.yellow,
  error: chalk.red,
  info: chalk.blueBright,
  muted: chalk.gray,
  header: chalk.bold.cyan,
  highlight: chalk.bold.yellow,
};

/**
 * 打印带颜色的标题行
 */
export function printColoredTitle(title: string): void {
  console.log(colors.header(`\n${'='.repeat(60)}`));
  console.log(colors.header(`  ${title}`));
  console.log(colors.header(`${'='.repeat(60)}\n`));
}

/**
 * 打印成功消息
 */
export function printSuccess(message: string): void {
  console.log(colors.success(`✓ ${message}`));
}

/**
 * 打印警告消息
 */
export function printWarning(message: string): void {
  console.log(colors.warning(`⚠ ${message}`));
}

/**
 * 打印错误消息
 */
export function printError(message: string): void {
  console.error(colors.error(`✗ ${message}`));
}

/**
 * 打印信息消息
 */
export function printInfo(message: string): void {
  console.log(colors.info(`ℹ ${message}`));
}

/**
 * 打印静音/次要信息
 */
export function printMuted(message: string): void {
  console.log(colors.muted(message));
}

/**
 * 高亮显示关键内容
 */
export function highlight(text: string): string {
  return colors.highlight(text);
}

/**
 * 打印带颜色的标签
 */
export function printLabeledValue(label: string, value: string | number, color: chalk.Chalk = colors.primary): void {
  console.log(`  ${colors.muted(label)}: ${color(value)}`);
}

/**
 * 创建分隔线
 */
export function separator(char: string = '-', length: number = 60): string {
  return colors.muted(char.repeat(length));
}

/**
 * 打印分隔线
 */
export function printSeparator(): void {
  console.log(colors.muted('─'.repeat(60)));
}

export default colors;
