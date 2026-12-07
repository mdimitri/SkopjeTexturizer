/**
 * Undo / Redo command history manager.
 */
export class HistoryManager {
  constructor(maxDepth = 80, onChange = null) {
    this.maxDepth = maxDepth;
    this.undoStack = [];
    this.redoStack = [];
    this.onChange = onChange;
    this._busy = false;
  }

  get canUndo() {
    return this.undoStack.length > 0 && !this._busy;
  }

  get canRedo() {
    return this.redoStack.length > 0 && !this._busy;
  }

  push(entry) {
    // entry: { label, undo: async () => void, redo: async () => void }
    this.undoStack.push(entry);
    if (this.undoStack.length > this.maxDepth) {
      this.undoStack.shift();
    }
    this.redoStack = [];
    this._notify();
  }

  async undo() {
    if (!this.canUndo) return null;
    this._busy = true;
    const entry = this.undoStack.pop();
    try {
      await entry.undo();
      this.redoStack.push(entry);
    } finally {
      this._busy = false;
      this._notify();
    }
    return entry.label;
  }

  async redo() {
    if (!this.canRedo) return null;
    this._busy = true;
    const entry = this.redoStack.pop();
    try {
      await entry.redo();
      this.undoStack.push(entry);
    } finally {
      this._busy = false;
      this._notify();
    }
    return entry.label;
  }

  clear() {
    this.undoStack = [];
    this.redoStack = [];
    this._notify();
  }

  _notify() {
    if (this.onChange) this.onChange(this.canUndo, this.canRedo);
  }
}
