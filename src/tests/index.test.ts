/**
 * 主入口集成测试
 */

import { createProgram, errorHandler } from '../index';

describe('主入口集成测试', () => {
  describe('createProgram', () => {
    it('should create a program with all commands', () => {
      const program = createProgram();

      // 验证程序名称
      expect(program.name()).toBe('igt');

      // 验证子命令已注册
      const commandNames = program.commands.map(cmd => cmd.name());
      expect(commandNames).toContain('generate');
      expect(commandNames).toContain('view');
      expect(commandNames).toContain('compare');
      expect(commandNames).toContain('simulate');
    });

    it('should have version configured', () => {
      const program = createProgram();
      expect(program.version()).toBe('1.0.0');
    });

    it('should have description', () => {
      const program = createProgram();
      expect(program.description()).toBeTruthy();
      expect(program.description()).toContain('医联体结算博弈');
    });
  });

  describe('errorHandler', () => {
    let consoleErrorSpy: jest.SpyInstance;
    let processExitSpy: jest.SpyInstance;

    beforeEach(() => {
      consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
      processExitSpy = jest.spyOn(process, 'exit').mockImplementation(() => {
        throw new Error('process.exit called');
      });
    });

    afterEach(() => {
      consoleErrorSpy.mockRestore();
      processExitSpy.mockRestore();
    });

    it('should handle generic error', () => {
      const error = new Error('Test error');
      expect(() => errorHandler(error)).toThrow('process.exit called');
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle Python-related error', () => {
      const error = new Error('Python environment not found');
      expect(() => errorHandler(error)).toThrow('process.exit called');
    });

    it('should handle file not found error', () => {
      const error = new Error('ENOENT: no such file or directory');
      expect(() => errorHandler(error)).toThrow('process.exit called');
    });
  });

  describe('CLI 命令结构', () => {
    it('generate command should have correct options', () => {
      const program = createProgram();
      const generateCmd = program.commands.find(cmd => cmd.name() === 'generate');

      expect(generateCmd).toBeDefined();
      expect(generateCmd?.options).toBeDefined();

      // Get all option flags (both short and long forms)
      const allFlags: string[] = [];
      generateCmd?.options.forEach(opt => {
        if (opt.short) allFlags.push(opt.short);
        if (opt.long) allFlags.push(opt.long);
      });

      // Should have hospitals (either -h or --hospitals), records, scenario, output
      expect(allFlags.some(f => f === '-h' || f === '--hospitals')).toBe(true);
      expect(allFlags.some(f => f === '-r' || f === '--records')).toBe(true);
      expect(allFlags.some(f => f === '-s' || f === '--scenario')).toBe(true);
      expect(allFlags.some(f => f === '-o' || f === '--output')).toBe(true);
    });

    it('view command should have correct options', () => {
      const program = createProgram();
      const viewCmd = program.commands.find(cmd => cmd.name() === 'view');

      expect(viewCmd).toBeDefined();
      expect(viewCmd?.options).toBeDefined();

      const allFlags: string[] = [];
      viewCmd?.options.forEach(opt => {
        if (opt.short) allFlags.push(opt.short);
        if (opt.long) allFlags.push(opt.long);
      });

      expect(allFlags.some(f => f === '-o' || f === '--output')).toBe(true);
    });

    it('compare command should have correct options', () => {
      const program = createProgram();
      const compareCmd = program.commands.find(cmd => cmd.name() === 'compare');

      expect(compareCmd).toBeDefined();
      expect(compareCmd?.options).toBeDefined();

      const allFlags: string[] = [];
      compareCmd?.options.forEach(opt => {
        if (opt.short) allFlags.push(opt.short);
        if (opt.long) allFlags.push(opt.long);
      });

      expect(allFlags.some(f => f === '-h' || f === '--hospitals')).toBe(true);
      expect(allFlags.some(f => f === '-r' || f === '--records')).toBe(true);
    });

    it('simulate command should have correct options', () => {
      const program = createProgram();
      const simulateCmd = program.commands.find(cmd => cmd.name() === 'simulate');

      expect(simulateCmd).toBeDefined();
      expect(simulateCmd?.options).toBeDefined();

      const allFlags: string[] = [];
      simulateCmd?.options.forEach(opt => {
        if (opt.short) allFlags.push(opt.short);
        if (opt.long) allFlags.push(opt.long);
      });

      expect(allFlags.some(f => f === '-r' || f === '--rounds')).toBe(true);
      expect(allFlags.some(f => f === '-h' || f === '--hospitals')).toBe(true);
    });
  });
});