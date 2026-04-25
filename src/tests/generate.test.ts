/**
 * generate 命令测试
 * 医联体结算博弈结构可视化系统
 */

import { validateOutputDir, GenerateOptions, runGeneratePipeline } from '../commands/generate';

// Mock the PythonRunner
jest.mock('../python/runner', () => {
  return {
    PythonRunner: jest.fn().mockImplementation(() => ({
      check_python_environment: jest.fn().mockResolvedValue({
        available: true,
        version: 'Python 3.10.0'
      }),
      run: jest.fn().mockResolvedValue({
        success: true,
        stdout: '{"equilibrium_type":"mixed","equilibrium_strategies":[],"expected_payoffs":{}}',
        stderr: '',
        returnCode: 0
      }),
      parse_json_output: jest.fn().mockReturnValue({
        equilibrium_type: 'mixed',
        equilibrium_strategies: [],
        expected_payoffs: {}
      })
    }))
  };
});

describe('generate 命令', () => {
  describe('validateOutputDir', () => {
    it('应该拒绝不存在的父目录', () => {
      const result = validateOutputDir('/nonexistent_parent/test_output');
      expect(result.valid).toBe(false);
      expect(result.error).toContain('父目录不存在');
    });

    it('应该拒绝已存在但不是目录的路径', () => {
      const result = validateOutputDir('package.json');
      expect(result.valid).toBe(false);
      expect(result.error).toContain('不是目录');
    });
  });

  describe('GenerateOptions 接口', () => {
    it('应该接受有效的选项对象', () => {
      const options: GenerateOptions = {
        hospitals: 3,
        records: 100,
        scenario: 'gaming',
        output: 'output',
        verbose: false,
      };

      expect(options.hospitals).toBe(3);
      expect(options.records).toBe(100);
      expect(options.scenario).toBe('gaming');
    });

    it('应该支持可选的 seed 参数', () => {
      const options: GenerateOptions = {
        hospitals: 3,
        records: 100,
        scenario: 'normal',
        output: 'output',
        seed: 42,
        verbose: true,
      };

      expect(options.seed).toBe(42);
    });
  });

  describe('runGeneratePipeline', () => {
    it('应该验证输出目录是否有效', async () => {
      const options: GenerateOptions = {
        hospitals: 3,
        records: 100,
        scenario: 'gaming',
        output: '/nonexistent_parent/output',
        verbose: false,
      };

      const result = await runGeneratePipeline(options);
      expect(result.success).toBe(false);
      expect(result.error).toContain('父目录不存在');
    });
  });
});