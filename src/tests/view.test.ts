/**
 * view 命令测试
 */

import * as path from 'path';
import * as fs from 'fs';
import { findLatestHtml, listHtmlReports } from '../commands/view';

describe('view 命令', () => {
  const testOutputDir = path.join(__dirname, '..', '..', 'test-output', 'view-test');

  beforeAll(() => {
    // 创建测试目录结构
    const reportsDir = path.join(testOutputDir, 'reports');
    fs.mkdirSync(reportsDir, { recursive: true });

    // 创建测试 HTML 文件
    const files = [
      { name: 'game_tree.html', content: '<html><body>Game Tree</body></html>' },
      { name: 'sankey.html', content: '<html><body>Sankey</body></html>' },
      { name: 'analysis_report.html', content: '<html><body>Analysis</body></html>' },
    ];

    files.forEach((file, index) => {
      const filePath = path.join(reportsDir, file.name);
      fs.writeFileSync(filePath, file.content);
      // 模拟不同时间戳
      const now = Date.now();
      fs.utimesSync(filePath, new Date(now - index * 1000), new Date(now - index * 1000));
    });
  });

  afterAll(() => {
    // 清理测试目录
    if (fs.existsSync(testOutputDir)) {
      fs.rmSync(testOutputDir, { recursive: true });
    }
  });

  describe('findLatestHtml', () => {
    it('应返回 analysis_report.html 作为最新报告', () => {
      const result = findLatestHtml(testOutputDir);
      expect(result).toBe(path.join(testOutputDir, 'reports', 'analysis_report.html'));
    });

    it('当 reports 目录不存在时返回 null', () => {
      const result = findLatestHtml('/non/existent/dir');
      expect(result).toBeNull();
    });
  });

  describe('listHtmlReports', () => {
    it('应返回所有 HTML 文件列表', () => {
      const reports = listHtmlReports(testOutputDir);
      expect(reports).toHaveLength(3);
      // 验证包含所有三个报告文件
      const reportNames = reports.map(r => r.name);
      expect(reportNames).toContain('analysis_report.html');
      expect(reportNames).toContain('game_tree.html');
      expect(reportNames).toContain('sankey.html');
    });

    it('当 reports 目录不存在时返回空数组', () => {
      const reports = listHtmlReports('/non/existent/dir');
      expect(reports).toHaveLength(0);
    });
  });
});
