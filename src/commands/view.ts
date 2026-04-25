/**
 * view 命令 - 在浏览器中打开 HTML 报告
 *
 * 支持功能：
 * - 打开指定的 HTML 文件
 * - 自动查找最新生成的报告
 * - 指定输出目录查找最新报告
 */

import * as path from 'path';
import * as fs from 'fs';
import { Command } from 'commander';
import opn from 'opn';

export interface ViewOptions {
  output: string;
  report: string;
  browser: string;
}

// opn.Options 类型（与 opn 模块类型声明对应）
interface OpenOptions {
  app?: string | readonly string[];
}

/**
 * 在默认浏览器中打开 HTML 文件
 * @param filepath HTML 文件路径
 * @param browser 指定的浏览器（可选）
 */
export async function openHtml(filepath: string, browser?: string): Promise<void> {
  const absolutePath = path.resolve(filepath);

  if (!fs.existsSync(absolutePath)) {
    throw new Error(`文件不存在: ${absolutePath}`);
  }

  if (!absolutePath.endsWith('.html') && !absolutePath.endsWith('.htm')) {
    throw new Error(`不是 HTML 文件: ${absolutePath}`);
  }

  const openOptions: OpenOptions = browser ? { app: browser } : {};
  await opn(absolutePath, openOptions);
}

/**
 * 在输出目录中查找最新的 HTML 报告
 * @param outputDir 输出目录
 * @returns 最新报告的路径，如果没有找到则返回 null
 */
export function findLatestHtml(outputDir: string): string | null {
  const reportsDir = path.join(outputDir, 'reports');

  if (!fs.existsSync(reportsDir)) {
    return null;
  }

  const htmlFiles = fs.readdirSync(reportsDir)
    .filter(file => file.endsWith('.html'))
    .map(file => ({
      name: file,
      path: path.join(reportsDir, file),
      mtime: fs.statSync(path.join(reportsDir, file)).mtime.getTime()
    }))
    .sort((a, b) => b.mtime - a.mtime);

  if (htmlFiles.length === 0) {
    return null;
  }

  // 优先返回 analysis_report.html，如果不存在则返回最新的
  const analysisReport = htmlFiles.find(f => f.name === 'analysis_report.html');
  return analysisReport ? analysisReport.path : htmlFiles[0].path;
}

/**
 * 列出输出目录中的所有 HTML 报告
 * @param outputDir 输出目录
 * @returns HTML 文件列表（包含路径和修改时间）
 */
export function listHtmlReports(outputDir: string): Array<{ name: string; path: string; mtime: Date }> {
  const reportsDir = path.join(outputDir, 'reports');

  if (!fs.existsSync(reportsDir)) {
    return [];
  }

  return fs.readdirSync(reportsDir)
    .filter(file => file.endsWith('.html'))
    .map(file => {
      const filePath = path.join(reportsDir, file);
      return {
        name: file,
        path: filePath,
        mtime: fs.statSync(filePath).mtime
      };
    })
    .sort((a, b) => b.mtime.getTime() - a.mtime.getTime());
}

/**
 * 创建 view 命令
 * @returns Commander 命令对象
 */
export function createViewCommand(): Command {
  const viewCmd = new Command('view');

  viewCmd
    .description('在浏览器中打开 HTML 报告')
    .option('-o, --output <dir>', '输出目录 (默认: output)', 'output')
    .option('-r, --report <name>', '报告名称 (game_tree/sankey/analysis_report)', 'analysis_report')
    .option('-b, --browser <name>', '指定浏览器 (如: chrome, firefox)')
    .action(async (options) => {
      try {
        const outputDir = path.resolve(options.output);
        const reportName = options.report;

        // 如果指定了报告名称，直接构造路径
        let htmlPath: string | null = null;

        if (reportName) {
          const reportsDir = path.join(outputDir, 'reports');
          const htmlFile = reportName.endsWith('.html') ? reportName : `${reportName}.html`;
          htmlPath = path.join(reportsDir, htmlFile);

          if (!fs.existsSync(htmlPath)) {
            console.error(`报告文件不存在: ${htmlPath}`);
            console.log('\n可用报告:');
            const reports = listHtmlReports(outputDir);
            if (reports.length === 0) {
              console.log('  (无报告文件，请先运行 igt generate)');
            } else {
              reports.forEach(r => {
                console.log(`  - ${r.name} (${r.mtime.toLocaleString('zh-CN')})`);
              });
            }
            process.exit(1);
          }
        } else {
          // 自动查找最新报告
          htmlPath = findLatestHtml(outputDir);

          if (!htmlPath) {
            console.error(`在 ${outputDir} 中未找到 HTML 报告`);
            console.log('\n请先运行 igt generate 生成报告');
            process.exit(1);
          }

          console.log(`找到最新报告: ${path.basename(htmlPath)}`);
        }

        console.log(`正在浏览器中打开: ${htmlPath}`);
        await openHtml(htmlPath, options.browser);
        console.log('已打开');

      } catch (error) {
        if (error instanceof Error) {
          console.error(`错误: ${error.message}`);
        }
        process.exit(1);
      }
    });

  return viewCmd;
}
