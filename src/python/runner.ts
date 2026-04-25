/**
 * Python 子进程调用封装
 * 医联体结算博弈结构可视化系统
 *
 * 提供 Python 环境检测、子进程调用、输出解析、错误处理
 */

import { spawn, execSync } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';

/**
 * 运行结果接口
 */
export interface RunResult {
  success: boolean;
  stdout: string;
  stderr: string;
  returnCode: number;
  json?: any;
  error?: string;
}

/**
 * Python 进程封装类
 */
export class PythonRunner {
  private pythonPath: string;
  private baseDir: string;

  constructor(baseDir?: string) {
    this.baseDir = baseDir || path.join(__dirname, '..', '..');
    this.pythonPath = this.findPython();
  }

  /**
   * 查找 Python 可执行文件路径
   */
  private findPython(): string {
    // 优先使用 python3，其次使用 python
    const candidates = ['python3', 'python'];

    for (const candidate of candidates) {
      try {
        const result = execSync(`${candidate} --version`, {
          encoding: 'utf-8',
          stdio: ['pipe', 'pipe', 'pipe'],
          timeout: 5000,
        });
        if (result.includes('Python')) {
          return candidate;
        }
      } catch {
        // 继续尝试下一个
      }
    }

    // 默认返回 python，由运行时检测实际可用性
    return 'python';
  }

  /**
   * 检查 Python 环境是否可用
   */
  public async check_python_environment(): Promise<{ available: boolean; version: string; error?: string }> {
    return new Promise((resolve) => {
      try {
        const child = spawn(this.pythonPath, ['--version'], {
          shell: true,
          stdio: ['pipe', 'pipe', 'pipe'],
        });

        let stdout = '';
        let stderr = '';
        let resolved = false;

        const timeout = setTimeout(() => {
          if (!resolved) {
            resolved = true;
            child.kill();
            resolve({
              available: false,
              version: '',
              error: 'Python 版本检测超时',
            });
          }
        }, 5000);

        child.stdout?.on('data', (data) => {
          stdout += data.toString();
        });

        child.stderr?.on('data', (data) => {
          stderr += data.toString();
        });

        child.on('close', (code) => {
          if (!resolved) {
            clearTimeout(timeout);
            resolved = true;
            const version = (stdout + stderr).trim() || `Python (code: ${code})`;
            resolve({
              available: code === 0,
              version,
              error: code !== 0 ? stderr.trim() : undefined,
            });
          }
        });

        child.on('error', (err) => {
          if (!resolved) {
            clearTimeout(timeout);
            resolved = true;
            resolve({
              available: false,
              version: '',
              error: `无法启动 Python: ${err.message}`,
            });
          }
        });
      } catch (err) {
        resolve({
          available: false,
          version: '',
          error: err instanceof Error ? err.message : '未知错误',
        });
      }
    });
  }

  /**
   * 运行 Python 脚本
   * @param script 脚本路径（相对于 python/src/）
   * @param args 命令行参数
   * @param timeout 超时时间（毫秒），默认 60000
   */
  public async run(script: string, args: string[] = [], timeout: number = 60000): Promise<RunResult> {
    return new Promise((resolve) => {
      // 解析脚本路径
      const scriptPath = script.startsWith('/') || script.includes(':')
        ? script
        : path.join(this.baseDir, 'python', 'src', script);

      // 检查脚本是否存在
      if (!fs.existsSync(scriptPath)) {
        resolve({
          success: false,
          stdout: '',
          stderr: '',
          returnCode: 1,
          error: `Python 脚本不存在: ${scriptPath}`,
        });
        return;
      }

      // 设置 PYTHONPATH 使模块可导入
      // Python 需要能找到 src 模块，它位于 python/ 目录下
      const pythonDir = path.join(this.baseDir, 'python');
      const env = { ...process.env };
      if (env.PYTHONPATH) {
        env.PYTHONPATH = pythonDir + path.delimiter + env.PYTHONPATH;
      } else {
        env.PYTHONPATH = pythonDir;
      }

      const child = spawn(this.pythonPath, [scriptPath, ...args], {
        shell: true,
        cwd: path.join(this.baseDir),
        env,
        stdio: ['pipe', 'pipe', 'pipe'],
      });

      let stdout = '';
      let stderr = '';
      let resolved = false;

      // 超时控制
      const timeoutHandle = setTimeout(() => {
        if (!resolved) {
          resolved = true;
          child.kill();
          resolve({
            success: false,
            stdout,
            stderr,
            returnCode: -1,
            error: `Python 脚本执行超时（${timeout}ms）: ${script}`,
          });
        }
      }, timeout);

      child.stdout?.on('data', (data) => {
        stdout += data.toString();
      });

      child.stderr?.on('data', (data) => {
        stderr += data.toString();
      });

      child.on('close', (code) => {
        if (!resolved) {
          clearTimeout(timeoutHandle);
          resolved = true;
          const returnCode = code ?? 0;
          resolve({
            success: returnCode === 0,
            stdout,
            stderr,
            returnCode,
            ...this.handle_python_error(stderr, returnCode),
          });
        }
      });

      child.on('error', (err) => {
        if (!resolved) {
          clearTimeout(timeoutHandle);
          resolved = true;
          resolve({
            success: false,
            stdout,
            stderr: err.message,
            returnCode: 1,
            error: `启动 Python 进程失败: ${err.message}`,
          });
        }
      });
    });
  }

  /**
   * 解析 JSON 输出
   * @param stdout 标准输出字符串
   * @returns 解析后的 JSON 对象，如果解析失败返回 null
   */
  public parse_json_output(stdout: string): any | null {
    if (!stdout || stdout.trim() === '') {
      return null;
    }

    // 尝试提取 JSON（跳过前面的日志文本）
    const lines = stdout.split('\n');
    let jsonStart = -1;
    let bracketCount = 0;
    let braceCount = 0;
    let jsonEnd = -1;
    let jsonType: '{' | '[' | null = null;

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();

      // 跳过空行和明显的日志行
      if (!line || line.startsWith('[INFO]') || line.startsWith('[DEBUG]') ||
          line.startsWith('[WARNING]') || line.startsWith('=') || line.startsWith('-')) {
        continue;
      }

      // 尝试找到 JSON 开始
      if (jsonStart === -1) {
        if (line.startsWith('{')) {
          jsonStart = i;
          jsonType = '{';
          braceCount = (line.match(/{/g) || []).length - (line.match(/}/g) || []).length;
          if (line.endsWith('}') && braceCount === 0) {
            jsonEnd = i;
            break;
          }
        } else if (line.startsWith('[')) {
          jsonStart = i;
          jsonType = '[';
          bracketCount = (line.match(/\[/g) || []).length - (line.match(/\]/g) || []).length;
          if (line.endsWith(']') && bracketCount === 0) {
            jsonEnd = i;
            break;
          }
        }
      } else {
        if (jsonType === '{') {
          braceCount += (line.match(/{/g) || []).length - (line.match(/}/g) || []).length;
          if (braceCount === 0 && line.endsWith('}')) {
            jsonEnd = i;
            break;
          }
        } else if (jsonType === '[') {
          bracketCount += (line.match(/\[/g) || []).length - (line.match(/\]/g) || []).length;
          if (bracketCount === 0 && line.endsWith(']')) {
            jsonEnd = i;
            break;
          }
        }
      }
    }

    if (jsonStart === -1 || jsonEnd === -1) {
      return null;
    }

    const jsonStr = lines.slice(jsonStart, jsonEnd + 1).join('\n').trim();

    try {
      return JSON.parse(jsonStr);
    } catch {
      return null;
    }
  }

  /**
   * 处理 Python 错误
   * @param stderr 标准错误输出
   * @param returnCode 返回码
   * @returns 包含 error 字段的部分 RunResult
   */
  public handle_python_error(stderr: string, returnCode: number): Partial<RunResult> {
    if (returnCode === 0) {
      return {};
    }

    // 分类常见错误
    let errorType = 'UNKNOWN';
    let errorDetail = stderr;

    if (stderr.includes('ModuleNotFoundError') || stderr.includes('ImportError')) {
      errorType = 'MISSING_MODULE';
      const match = stderr.match(/ModuleNotFoundError: No module named '([^']+)'/);
      errorDetail = match
        ? `缺少 Python 模块: ${match[1]}，请运行: pip install ${match[1]}`
        : stderr;
    } else if (stderr.includes('SyntaxError')) {
      errorType = 'SYNTAX_ERROR';
      errorDetail = `Python 语法错误: ${stderr.split('\n').pop()?.trim()}`;
    } else if (stderr.includes('FileNotFoundError')) {
      errorType = 'FILE_NOT_FOUND';
      errorDetail = `Python 脚本找不到文件: ${stderr}`;
    } else if (stderr.includes('TimeoutException') || returnCode === -1) {
      errorType = 'TIMEOUT';
      errorDetail = '脚本执行超时';
    } else if (stderr.includes('PermissionError')) {
      errorType = 'PERMISSION_ERROR';
      errorDetail = `权限错误: ${stderr}`;
    }

    return {
      error: `[${errorType}] ${errorDetail}`,
    };
  }

  /**
   * 获取 Python 路径
   */
  public getPythonPath(): string {
    return this.pythonPath;
  }

  /**
   * 获取基础目录
   */
  public getBaseDir(): string {
    return this.baseDir;
  }
}

// 导出单例方便直接使用
export const pythonRunner = new PythonRunner();

export default PythonRunner;
