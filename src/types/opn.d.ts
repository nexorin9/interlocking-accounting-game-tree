/**
 * opn 模块类型声明
 */

declare module 'opn' {
  interface Options {
    app?: string | readonly string[];
  }

  function opn(target: string, options?: Options): Promise<void>;
  export = opn;
}
