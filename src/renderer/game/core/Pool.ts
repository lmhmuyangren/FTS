// 通用对象池：热路径复用对象，避免 GC。
export class Pool<T> {
  private readonly items: T[] = [];
  private cursor = 0;

  constructor(
    private readonly factory: () => T,
    private readonly reset: (item: T) => void,
    prealloc = 0,
  ) {
    for (let i = 0; i < prealloc; i++) { this.items.push(factory()); }
  }

  /** 取一个对象（复用或新建）。 */
  acquire(): T {
    let item: T;
    if (this.cursor < this.items.length) {
      item = this.items[this.cursor]!;
    } else {
      item = this.factory();
      this.items.push(item);
    }
    this.cursor++;
    this.reset(item);
    return item;
  }

  /** 归还所有本帧取出的对象（把游标归零）。 */
  releaseAll(): void { this.cursor = 0; }

  get size(): number { return this.cursor; }
  get capacity(): number { return this.items.length; }
}
