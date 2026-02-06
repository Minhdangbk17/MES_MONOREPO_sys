import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App'; // Lúc này nó sẽ tự tìm App.tsx vì file .jsx đã bị xóa
import './index.css'; // Đảm bảo Tailwind được load

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);