/**
 * 进度条显示
 * 医联体结算博弈结构可视化系统
 *
 * 基于 cli-progress 封装进度条显示
 */

import cliProgress from 'cli-progress';

/**
 * 进度条配置接口
 */
export interface ProgressConfig {
  format: string;
  fps: number;
  etaBuffer: number;
}

/**
 * 默认进度条格式配置
 */
const defaultFormat = `${'{bar}'} ${'{percentage}%'} | ${'{stage}'} | ${'{name}'}`;

/**
 * 进度条颜色主题
 */
const progressTheme = {
  bar: {
    complete: '█',
    incomplete: '░',
  },
  format: {
    percentage: '#{percentage}%',
    stage: '[{stage}]',
  },
};

/**
 * 创建多阶段进度条
 */
export class MultiStageProgress {
  private bars: Map<string, cliProgress.SingleBar>;
  private currentStage: string;

  constructor() {
    this.bars = new Map();
    this.currentStage = '初始化';
  }

  /**
   * 创建新的进度条
   */
  public createBar(stage: string, total: number = 100): cliProgress.SingleBar {
    // 如果已存在先停止
    if (this.bars.has(stage)) {
      this.bars.get(stage)?.stop();
    }

    const bar = new cliProgress.SingleBar({
      format: `${progressTheme.bar.complete}${progressTheme.bar.incomplete} ${'{percentage}%'} | ${'{stage}'} | ${'{name}'}`,
      barCompleteChar: progressTheme.bar.complete,
      barIncompleteChar: progressTheme.bar.incomplete,
      fps: 5,
      etaBuffer: 10,
      hideCursor: true,
    });

    bar.start(total, 0, { stage, name: '' });
    this.bars.set(stage, bar);
    this.currentStage = stage;

    return bar;
  }

  /**
   * 更新指定阶段的进度
   */
  public update(stage: string, current: number, name: string = ''): void {
    const bar = this.bars.get(stage);
    if (bar) {
      bar.update(current, { stage, name });
    }
  }

  /**
   * 完成指定阶段的进度条
   */
  public stop(stage: string): void {
    const bar = this.bars.get(stage);
    if (bar) {
      bar.stop();
      this.bars.delete(stage);
    }
  }

  /**
   * 停止所有进度条
   */
  public stopAll(): void {
    this.bars.forEach((bar) => bar.stop());
    this.bars.clear();
  }

  /**
   * 获取当前阶段
   */
  public getCurrentStage(): string {
    return this.currentStage;
  }
}

/**
 * 全局进度条单例
 */
let globalProgress: MultiStageProgress | null = null;

/**
 * 获取全局进度条实例
 */
export function getGlobalProgress(): MultiStageProgress {
  if (!globalProgress) {
    globalProgress = new MultiStageProgress();
  }
  return globalProgress;
}

/**
 * 打印生成进度（简单文本模式）
 */
export function printGenerationProgress(stage: string, percent: number, details?: string): void {
  const barLength = 30;
  const filledLength = Math.round((barLength * percent) / 100);
  const bar = '█'.repeat(filledLength) + '░'.repeat(barLength - filledLength);
  const stageLabel = `[${stage.padEnd(8, ' ')}]`;
  const detailStr = details ? ` ${details}` : '';

  process.stdout.write(`\r${stageLabel} |${bar}| ${percent.toString().padStart(3)}%${detailStr}`);

  if (percent >= 100) {
    process.stdout.write('\n');
  }
}

/**
 * 清除当前行
 */
export function clearLine(): void {
  process.stdout.write('\r\x1b[K');
}

/**
 * 打印阶段标题
 */
export function printStageTitle(stage: string): void {
  console.log(`\n📊 ${stage}`);
  console.log('─'.repeat(50));
}

/**
 * 打印阶段完成
 */
export function printStageComplete(stage: string): void {
  console.log(`✅ ${stage} 完成\n`);
}

export default {
  MultiStageProgress,
  getGlobalProgress,
  printGenerationProgress,
  clearLine,
  printStageTitle,
  printStageComplete,
};
