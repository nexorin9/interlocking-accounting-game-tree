/**
 * Python 子进程调用封装测试
 */

import { PythonRunner, pythonRunner, RunResult } from '../python/runner';

describe('PythonRunner', () => {
  let runner: PythonRunner;

  beforeEach(() => {
    runner = new PythonRunner();
  });

  describe('check_python_environment', () => {
    it('should detect Python environment', async () => {
      const result = await runner.check_python_environment();
      expect(result).toHaveProperty('available');
      expect(result).toHaveProperty('version');
      // 如果可用，应该有版本信息
      if (result.available) {
        expect(result.version).toContain('Python');
      }
    }, 10000);
  });

  describe('run', () => {
    it('should return error for non-existent script', async () => {
      const result = await runner.run('nonexistent_script.py', [], 5000);
      expect(result.success).toBe(false);
      expect(result.error).toContain('不存在');
    });

    it('should handle cli.py with valid arguments', async () => {
      const result = await runner.run(
        'cli.py',
        ['--hospitals', '2', '--records', '5', '--scenario', 'normal', '--output', 'output'],
        30000
      );
      // cli.py 可能返回成功或业务错误，但不应该是脚本不存在
      expect(result).toHaveProperty('success');
      expect(result).toHaveProperty('returnCode');
    }, 40000);

    it('should apply timeout', async () => {
      // 使用一个真实脚本但设置极短的超时
      const result = await runner.run('cli.py', [], 100);
      expect(result.success).toBe(false);
      // 超时应该被处理
      expect(result.returnCode).toBe(-1);
    }, 5000);
  });

  describe('parse_json_output', () => {
    it('should parse valid JSON', () => {
      const stdout = `[INFO] Some log line
{"equilibrium_type": "pure_strategy", "expected_payoffs": {"h1": 100}}`;
      const json = runner.parse_json_output(stdout);
      expect(json).not.toBeNull();
      expect(json.equilibrium_type).toBe('pure_strategy');
      expect(json.expected_payoffs.h1).toBe(100);
    });

    it('should handle multiline JSON', () => {
      const stdout = `[INFO] Running
{
  "hospitals": ["H1", "H2"],
  "strategies": ["A", "B"]
}
[INFO] Done`;
      const json = runner.parse_json_output(stdout);
      expect(json).not.toBeNull();
      expect(json.hospitals).toEqual(['H1', 'H2']);
      expect(json.strategies).toEqual(['A', 'B']);
    });

    it('should return null for non-JSON output', () => {
      const stdout = `[INFO] Just some text output
No JSON here`;
      const json = runner.parse_json_output(stdout);
      expect(json).toBeNull();
    });

    it('should return null for empty input', () => {
      expect(runner.parse_json_output('')).toBeNull();
      expect(runner.parse_json_output('   ')).toBeNull();
    });

    it('should handle array JSON', () => {
      const stdout = `[INFO] Result
[{"id": 1}, {"id": 2}]`;
      const json = runner.parse_json_output(stdout);
      expect(json).not.toBeNull();
      expect(Array.isArray(json)).toBe(true);
      expect(json.length).toBe(2);
    });
  });

  describe('handle_python_error', () => {
    it('should return empty for successful run', () => {
      const result = runner.handle_python_error('', 0);
      expect(Object.keys(result).length).toBe(0);
    });

    it('should identify ModuleNotFoundError', () => {
      const stderr = `Traceback (most recent call last):
ModuleNotFoundError: No module named 'plotly'`;
      const result = runner.handle_python_error(stderr, 1);
      expect(result.error).toContain('MISSING_MODULE');
      expect(result.error).toContain('plotly');
    });

    it('should identify SyntaxError', () => {
      const stderr = `  File "test.py", line 1
    print('hello
           ^
SyntaxError: invalid syntax`;
      const result = runner.handle_python_error(stderr, 1);
      expect(result.error).toContain('SYNTAX_ERROR');
    });

    it('should identify FileNotFoundError', () => {
      const stderr = `FileNotFoundError: [Errno 2] No such file: 'cli.py'`;
      const result = runner.handle_python_error(stderr, 1);
      expect(result.error).toContain('FILE_NOT_FOUND');
    });

    it('should identify PermissionError', () => {
      const stderr = `PermissionError: [Errno 13] Permission denied: 'output.txt'`;
      const result = runner.handle_python_error(stderr, 1);
      expect(result.error).toContain('PERMISSION_ERROR');
    });
  });

  describe('getter methods', () => {
    it('should return python path', () => {
      expect(runner.getPythonPath()).toBeTruthy();
      expect(typeof runner.getPythonPath()).toBe('string');
    });

    it('should return base directory', () => {
      expect(runner.getBaseDir()).toBeTruthy();
      expect(typeof runner.getBaseDir()).toBe('string');
    });
  });

  describe('singleton export', () => {
    it('should export a working singleton instance', async () => {
      const result = await pythonRunner.check_python_environment();
      expect(result).toHaveProperty('available');
    });
  });
});
