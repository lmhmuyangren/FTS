// Tooltip：命令卡与按钮的快捷键提示。
import React from 'react';

interface Props { text: string; hotkey?: string; visible: boolean }

export const Tooltip: React.FC<Props> = ({ text, hotkey, visible }) => (
  visible ? <div className="tooltip">{text}{hotkey && <kbd>{hotkey}</kbd>}</div> : null
);
