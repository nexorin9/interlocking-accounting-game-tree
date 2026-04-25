/**
 * compare 命令测试
 * 医联体结算博弈结构可视化系统
 */

import {
  CompareOptions,
  CompareResult,
  ScenarioResult,
  DiffAnalysis,
  runNormalScenario,
  runGamingScenario,
  diffAnalysis,
  printDiffAnalysis,
  printComparisonResults,
  runComparePipeline,
  printCompareResult,
} from '../commands/compare';

// Mock the PythonRunner
jest.mock('../python/runner', () => {
  return {
    PythonRunner: jest.fn().mockImplementation(() => ({
      check_python_environment: jest.fn().mockResolvedValue({
        available: true,
        version: 'Python 3.10.0',
      }),
      run: jest.fn().mockResolvedValue({
        success: true,
        stdout: JSON.stringify({
          equilibrium_type: 'mixed',
          equilibrium_strategies: [
            { hospital_id: 'H1', hospital_name: '第一医院', strategy: { name: '实记账' }, expected_payoff: 100.5 },
            { hospital_id: 'H2', hospital_name: '第二医院', strategy: { name: '多记账' }, expected_payoff: 85.3 },
            { hospital_id: 'H3', hospital_name: '第三医院', strategy: { name: '少记账' }, expected_payoff: 62.1 },
          ],
          expected_payoffs: { H1: 100.5, H2: 85.3, H3: 62.1 },
        }),
        stderr: '',
        returnCode: 0,
      }),
      parse_json_output: jest.fn().mockReturnValue({
        equilibrium_type: 'mixed',
        equilibrium_strategies: [
          { hospital_id: 'H1', hospital_name: '第一医院', strategy: { name: '实记账' }, expected_payoff: 100.5 },
          { hospital_id: 'H2', hospital_name: '第二医院', strategy: { name: '多记账' }, expected_payoff: 85.3 },
          { hospital_id: 'H3', hospital_name: '第三医院', strategy: { name: '少记账' }, expected_payoff: 62.1 },
        ],
        expected_payoffs: { H1: 100.5, H2: 85.3, H3: 62.1 },
      }),
    })),
  };
});

describe('compare 命令', () => {
  describe('CompareOptions 接口', () => {
    it('应该接受有效的选项对象', () => {
      const options: CompareOptions = {
        hospitals: 3,
        records: 100,
        output: 'output',
        verbose: false,
      };

      expect(options.hospitals).toBe(3);
      expect(options.records).toBe(100);
      expect(options.output).toBe('output');
    });

    it('应该支持可选的 seed 参数', () => {
      const options: CompareOptions = {
        hospitals: 3,
        records: 100,
        output: 'output',
        seed: 42,
        verbose: true,
      };

      expect(options.seed).toBe(42);
    });
  });

  describe('ScenarioResult 接口', () => {
    it('应该正确构建 normal 场景结果', () => {
      const result: ScenarioResult = {
        scenarioType: 'normal',
        equilibrium: {
          equilibrium_type: 'pure',
          equilibrium_strategies: [],
          expected_payoffs: { H1: 100, H2: 80 },
        },
        strategyProfile: [],
        expectedPayoffs: { H1: 100, H2: 80 },
        totalPayoff: 180,
      };

      expect(result.scenarioType).toBe('normal');
      expect(result.totalPayoff).toBe(180);
    });

    it('应该正确构建 gaming 场景结果', () => {
      const result: ScenarioResult = {
        scenarioType: 'gaming',
        equilibrium: {
          equilibrium_type: 'mixed',
          equilibrium_strategies: [],
          expected_payoffs: { H1: 90, H2: 70 },
        },
        strategyProfile: [],
        expectedPayoffs: { H1: 90, H2: 70 },
        totalPayoff: 160,
      };

      expect(result.scenarioType).toBe('gaming');
      expect(result.totalPayoff).toBe(160);
    });
  });

  describe('DiffAnalysis 接口', () => {
    it('应该正确构建差异分析结果', () => {
      const diff: DiffAnalysis = {
        strategyChanges: [
          {
            hospitalId: 'H1',
            hospitalName: '第一医院',
            normalStrategy: '实记账',
            gamingStrategy: '多记账',
            payoffChange: -10.5,
          },
        ],
        payoffDiffs: { H1: -10.5, H2: 5.3 },
        totalPayoffDiff: -5.2,
        gamingLoss: 5.2,
        keyFindings: ['Gaming 场景下总收益下降 5.20 万'],
      };

      expect(diff.strategyChanges.length).toBe(1);
      expect(diff.totalPayoffDiff).toBe(-5.2);
      expect(diff.gamingLoss).toBe(5.2);
    });
  });

  describe('diffAnalysis', () => {
    it('应该返回 undefined 当 normalResult 缺失', () => {
      const result = diffAnalysis(undefined, {
        scenarioType: 'gaming',
        expectedPayoffs: { H1: 100 },
        totalPayoff: 100,
      });
      expect(result).toBeUndefined();
    });

    it('应该返回 undefined 当 gamingResult 缺失', () => {
      const result = diffAnalysis({
        scenarioType: 'normal',
        expectedPayoffs: { H1: 100 },
        totalPayoff: 100,
      }, undefined);
      expect(result).toBeUndefined();
    });

    it('应该正确计算收益差异', () => {
      const normalResult: ScenarioResult = {
        scenarioType: 'normal',
        expectedPayoffs: { H1: 100, H2: 80 },
        totalPayoff: 180,
      };
      const gamingResult: ScenarioResult = {
        scenarioType: 'gaming',
        expectedPayoffs: { H1: 90, H2: 70 },
        totalPayoff: 160,
      };

      const result = diffAnalysis(normalResult, gamingResult);

      expect(result).toBeDefined();
      expect(result?.payoffDiffs.H1).toBe(-10);
      expect(result?.payoffDiffs.H2).toBe(-10);
      expect(result?.totalPayoffDiff).toBe(-20);
      expect(result?.gamingLoss).toBe(20);
    });

    it('应该正确识别策略变化', () => {
      const normalResult: ScenarioResult = {
        scenarioType: 'normal',
        strategyProfile: [
          { hospital_id: 'H1', hospital_name: '第一医院', strategy: { name: '实记账' }, expected_payoff: 100 },
        ],
        expectedPayoffs: { H1: 100 },
        totalPayoff: 100,
      };
      const gamingResult: ScenarioResult = {
        scenarioType: 'gaming',
        strategyProfile: [
          { hospital_id: 'H1', hospital_name: '第一医院', strategy: { name: '多记账' }, expected_payoff: 110 },
        ],
        expectedPayoffs: { H1: 110 },
        totalPayoff: 110,
      };

      const result = diffAnalysis(normalResult, gamingResult);

      expect(result).toBeDefined();
      expect(result?.strategyChanges.length).toBe(1);
      expect(result?.strategyChanges[0].hospitalId).toBe('H1');
      expect(result?.strategyChanges[0].normalStrategy).toBe('实记账');
      expect(result?.strategyChanges[0].gamingStrategy).toBe('多记账');
    });

    it('应该生成正确的关键发现', () => {
      const normalResult: ScenarioResult = {
        scenarioType: 'normal',
        expectedPayoffs: { H1: 200, H2: 180 },
        totalPayoff: 380,
      };
      const gamingResult: ScenarioResult = {
        scenarioType: 'gaming',
        expectedPayoffs: { H1: 150, H2: 130 },
        totalPayoff: 280,
      };

      const result = diffAnalysis(normalResult, gamingResult);

      expect(result).toBeDefined();
      expect(result?.keyFindings.length).toBeGreaterThan(0);
      expect(result?.keyFindings.some(f => f.includes('下降'))).toBe(true);
    });
  });

  describe('runComparePipeline', () => {
    it('应该验证 Python 环境并返回结果', async () => {
      const options: CompareOptions = {
        hospitals: 3,
        records: 100,
        output: 'output',
        verbose: false,
      };

      const result = await runComparePipeline(options);

      expect(result).toBeDefined();
      expect(result.success).toBe(true);
      expect(result.outputDir).toBeDefined();
    });

    it('应该包含 normal 和 gaming 场景结果', async () => {
      const options: CompareOptions = {
        hospitals: 3,
        records: 100,
        output: 'output',
        verbose: false,
      };

      const result = await runComparePipeline(options);

      expect(result.success).toBe(true);
      // compare 命令运行两个场景
      expect(result.normal).toBeDefined();
      expect(result.gaming).toBeDefined();
    });
  });
});
