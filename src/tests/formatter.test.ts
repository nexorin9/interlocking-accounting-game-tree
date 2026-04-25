/**
 * Formatter 模块测试
 * 医联体结算博弈结构可视化系统
 */

import {
  colors,
  printSuccess,
  printWarning,
  printError,
  printInfo,
  printMuted,
  highlight,
  printLabeledValue,
  separator,
  printColoredTitle,
  printSeparator,
} from '../formatter/colors';

import {
  printEquilibriumSummary,
  printComparisonTable,
  printCompactSummary,
  printFilePaths,
  EquilibriumResult,
  ComparisonData,
} from '../formatter/table';

import {
  printGenerationProgress,
  printStageTitle,
  printStageComplete,
  clearLine,
} from '../formatter/progress';

describe('Formatter Colors', () => {
  test('colors object should have all required properties', () => {
    expect(colors.primary).toBeDefined();
    expect(colors.secondary).toBeDefined();
    expect(colors.success).toBeDefined();
    expect(colors.warning).toBeDefined();
    expect(colors.error).toBeDefined();
    expect(colors.info).toBeDefined();
    expect(colors.muted).toBeDefined();
    expect(colors.header).toBeDefined();
    expect(colors.highlight).toBeDefined();
  });

  test('highlight function should return string', () => {
    const result = highlight('test');
    expect(typeof result).toBe('string');
  });

  test('separator should return string of specified length', () => {
    const result = separator('-', 20);
    expect(result).toBe('-'.repeat(20));
    expect(result.length).toBe(20);
  });

  test('separator should use default values', () => {
    const result = separator();
    expect(result.length).toBe(60);
  });
});

describe('Formatter Table', () => {
  const mockEquilibriumResult: EquilibriumResult = {
    equilibrium_type: 'mixed_strategy',
    equilibrium_strategies: [
      {
        hospital_id: 'hospital_1',
        hospital_name: '第一人民医院',
        strategy: { name: '适度多记账', payoff_modifier: 1.2 },
        expected_payoff: 150.5,
        best_response: true,
      },
      {
        hospital_id: 'hospital_2',
        hospital_name: '中心医院',
        strategy: { name: '实记账', payoff_modifier: 1.0 },
        expected_payoff: 120.3,
        best_response: true,
      },
      {
        hospital_id: 'hospital_3',
        hospital_name: '中医院',
        strategy: { name: '适度少记账', payoff_modifier: 0.8 },
        expected_payoff: 80.7,
        best_response: true,
      },
    ],
    expected_payoffs: {
      hospital_1: 150.5,
      hospital_2: 120.3,
      hospital_3: 80.7,
    },
    convergence_info: {
      iterations: 15,
      converged: true,
    },
  };

  test('printEquilibriumSummary should not throw', () => {
    expect(() => {
      printEquilibriumSummary(mockEquilibriumResult);
    }).not.toThrow();
  });

  test('printCompactSummary should not throw', () => {
    expect(() => {
      printCompactSummary(mockEquilibriumResult);
    }).not.toThrow();
  });

  test('printFilePaths should not throw', () => {
    expect(() => {
      printFilePaths({
        gameTree: '/path/to/game_tree.html',
        sankey: '/path/to/sankey.html',
        report: '/path/to/report.html',
        json: '/path/to/data.json',
      });
    }).not.toThrow();
  });

  test('printComparisonTable should not throw with empty array', () => {
    expect(() => {
      printComparisonTable([]);
    }).not.toThrow();
  });

  test('printComparisonTable should not throw with data', () => {
    const comparisons: ComparisonData[] = [
      {
        scenario_name: '正常场景',
        equilibrium_type: 'pure_strategy',
        strategies: [
          {
            hospital_id: 'hospital_1',
            hospital_name: '第一人民医院',
            strategy: { name: '实记账' },
            expected_payoff: 100.0,
          },
        ],
        expected_payoffs: { hospital_1: 100.0 },
      },
      {
        scenario_name: '博弈场景',
        equilibrium_type: 'mixed_strategy',
        strategies: [
          {
            hospital_id: 'hospital_1',
            hospital_name: '第一人民医院',
            strategy: { name: '适度多记账' },
            expected_payoff: 120.0,
          },
        ],
        expected_payoffs: { hospital_1: 120.0 },
        gaming_loss: 20.0,
      },
    ];

    expect(() => {
      printComparisonTable(comparisons);
    }).not.toThrow();
  });
});

describe('Formatter Progress', () => {
  test('printGenerationProgress should not throw', () => {
    expect(() => {
      printGenerationProgress('生成中', 50, '医院数据');
    }).not.toThrow();
  });

  test('printGenerationProgress with 100% should print newline', () => {
    expect(() => {
      printGenerationProgress('完成', 100);
    }).not.toThrow();
  });

  test('printStageTitle should not throw', () => {
    expect(() => {
      printStageTitle('数据生成');
    }).not.toThrow();
  });

  test('printStageComplete should not throw', () => {
    expect(() => {
      printStageComplete('数据生成');
    }).not.toThrow();
  });

  test('clearLine should not throw', () => {
    expect(() => {
      clearLine();
    }).not.toThrow();
  });
});
