/**
 * CLI 参数解析测试
 */

import { parseArgs, validateArgs, formatEquilibriumSummary } from '../cli';

describe('CLI参数解析', () => {
  describe('parseArgs', () => {
    it('should parse default arguments', () => {
      const args = parseArgs(['node', 'igt']);
      expect(args.hospitals).toBe(3);
      expect(args.records).toBe(50);
      expect(args.scenario).toBe('gaming');
      expect(args.output).toBe('output');
    });

    it('should parse custom hospitals', () => {
      const args = parseArgs(['node', 'igt', '-H', '5']);
      expect(args.hospitals).toBe(5);
    });

    it('should parse long form hospitals', () => {
      const args = parseArgs(['node', 'igt', '--hospitals', '7']);
      expect(args.hospitals).toBe(7);
    });

    it('should parse records', () => {
      const args = parseArgs(['node', 'igt', '-R', '100']);
      expect(args.records).toBe(100);
    });

    it('should parse scenario', () => {
      const args = parseArgs(['node', 'igt', '-S', 'normal']);
      expect(args.scenario).toBe('normal');
    });

    it('should parse output directory', () => {
      const args = parseArgs(['node', 'igt', '-O', 'custom_output']);
      expect(args.output).toBe('custom_output');
    });
  });

  describe('validateArgs', () => {
    it('should accept valid arguments', () => {
      const args = {
        hospitals: 3,
        records: 50,
        scenario: 'gaming',
        output: 'output',
      };
      expect(() => validateArgs(args)).not.toThrow();
    });

    it('should reject hospitals < 2', () => {
      const args = {
        hospitals: 1,
        records: 50,
        scenario: 'gaming',
        output: 'output',
      };
      expect(() => validateArgs(args)).toThrow('医院数量必须在2-10之间');
    });

    it('should reject hospitals > 10', () => {
      const args = {
        hospitals: 11,
        records: 50,
        scenario: 'gaming',
        output: 'output',
      };
      expect(() => validateArgs(args)).toThrow('医院数量必须在2-10之间');
    });

    it('should reject records < 1', () => {
      const args = {
        hospitals: 3,
        records: 0,
        scenario: 'gaming',
        output: 'output',
      };
      expect(() => validateArgs(args)).toThrow('交易记录数量必须在1-1000之间');
    });

    it('should reject records > 1000', () => {
      const args = {
        hospitals: 3,
        records: 1001,
        scenario: 'gaming',
        output: 'output',
      };
      expect(() => validateArgs(args)).toThrow('交易记录数量必须在1-1000之间');
    });

    it('should reject invalid scenario', () => {
      const args = {
        hospitals: 3,
        records: 50,
        scenario: 'invalid',
        output: 'output',
      };
      expect(() => validateArgs(args)).toThrow('场景类型必须是');
    });

    it('should reject empty output', () => {
      const args = {
        hospitals: 3,
        records: 50,
        scenario: 'gaming',
        output: '',
      };
      expect(() => validateArgs(args)).toThrow('输出目录不能为空');
    });
  });

  describe('formatEquilibriumSummary', () => {
    it('should format equilibrium data', () => {
      const data = {
        equilibrium_type: 'pure_strategy',
        equilibrium_strategies: [
          { hospital_id: 'hospital_1', strategy: { name: 'TRUTHFUL' } },
          { hospital_id: 'hospital_2', strategy: { name: 'MODERATE_OVER' } },
        ],
        expected_payoffs: {
          hospital_1: 100.5,
          hospital_2: 85.3,
        },
      };

      const summary = formatEquilibriumSummary(data);

      expect(summary).toContain('均衡类型: pure_strategy');
      expect(summary).toContain('hospital_1: TRUTHFUL');
      expect(summary).toContain('hospital_2: MODERATE_OVER');
      expect(summary).toContain('100.5');
      expect(summary).toContain('85.3');
    });

    it('should handle missing fields', () => {
      const data = {};
      const summary = formatEquilibriumSummary(data);
      expect(summary).toContain('='.repeat(60));
    });
  });
});