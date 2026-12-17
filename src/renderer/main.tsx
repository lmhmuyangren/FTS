// 渲染进程入口。
import React from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';

// 全局错误写入 userData/logs/renderer.log（preload 白名单 API，不可用则忽略）。
window.addEventListener('error', (e) => {
  window.api?.log(`[error] ${e.message} @ ${e.filename}:${e.lineno}:${e.colno}`);
});
window.addEventListener('unhandledrejection', (e) => {
  const reason = e.reason instanceof Error ? `${e.reason.name}: ${e.reason.message}` : String(e.reason);
  window.api?.log(`[unhandledrejection] ${reason}`);
});

const root = document.getElementById('root');
if (root) createRoot(root).render(<React.StrictMode><App /></React.StrictMode>);
