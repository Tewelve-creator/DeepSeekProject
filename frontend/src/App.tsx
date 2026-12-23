import { useState } from "react";
import { clearAuth, getToken, getStoredUser } from "./api";
import LoginPage from "./pages/LoginPage";

export default function App() {
  const [loggedIn, setLoggedIn] = useState<boolean>(() => !!getToken());
  const user = getStoredUser();

  if (!loggedIn) {
    return <LoginPage onSuccess={() => setLoggedIn(true)} />;
  }

  // P3 阶段替换为完整聊天页
  return (
    <div className="app-placeholder">
      <h1>DeepSeek 智能对话</h1>
      <p>已登录:{user?.username}(聊天功能将在下个任务分支实现)</p>
      <button
        onClick={() => {
          clearAuth();
          setLoggedIn(false);
        }}
      >
        退出登录
      </button>
    </div>
  );
}
