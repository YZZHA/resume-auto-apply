# 环境准备：Kimi WebBridge（KWB）检查 / 安装 / 启动

> KWB 是浏览器控制桥（本地 daemon + 浏览器扩展），所有投递操作都通过它驱动浏览器。投递前必须先确认它可用。

## 0. 它是什么

- 本地 HTTP 服务，默认端口 `10086`
- 浏览器扩展（Chrome/Edge）连接到 daemon，把浏览器控制权暴露为 HTTP API
- 复用用户已登录的浏览器会话（登录 cookie 在浏览器里，KWB 不存账号密码）

## 1. 检查与启动 daemon

```powershell
# 检查 daemon 状态（返回 JSON，含 extension_connected 字段）
curl.exe -s http://127.0.0.1:10086/status

# daemon 未运行 → 启动（后台常驻，启动后不会自动退出）
~/.kimi-webbridge/bin/kimi-webbridge start --addr 0.0.0.0:10086

# 再查一次状态
curl.exe -s http://127.0.0.1:10086/status
```

- 若 `~/.kimi-webbridge/bin/kimi-webbridge` 不存在 → 未安装，见 §3
- 若返回 `extension_connected: false` → daemon 活着但浏览器扩展没连上，见 §2

## 2. 扩展未连接（extension_connected: false）

按顺序处理：

1. **检查更新**：`~/.kimi-webbridge/bin/kimi-webbridge status`，看 `update_available` 字段
2. **有更新 → 升级**：`~/.kimi-webbridge/bin/kimi-webbridge upgrade`（会自动重启 daemon）
3. **升级/重启后扩展会断开** → 请用户打开浏览器，确认 KWB 扩展已启用（浏览器扩展需要重新连接）
4. 用户确认后重查状态

## 3. 安装（全新电脑）

- 参考 `kimi-webbridge` 技能的安装说明（该技能在 Hermes 技能库中，负责 KWB 的安装与日常操作）
- 装完后：浏览器安装扩展 → 打开浏览器 → 确认 `extension_connected: true`
- 验证命令：
  ```powershell
  curl.exe -s http://127.0.0.1:10086/status
  ```

## 4. daemon 重启后标签页丢失（重要）

KWB daemon 重启（如 upgrade）后，**旧 session 的所有 tabId 全部失效**：

- `find_tab` 会返回 "no matching tab"
- `navigate` 用 `newTab:false` 会静默失败

**处理：**
```powershell
# 下次 navigate 必须 newTab:true 新建标签
# 新标签不继承原标签的登录态 → 可能需要用户重新登录目标平台
```

**新标签登录检查（BOSS直聘示例）：**
```powershell
curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" -d '{"action":"evaluate","args":{"code":"document.body.textContent.indexOf('"'"'立即沟通'"'"')>=0?'"'"'LOGGED_IN'"'"':'"'"'NEED_LOGIN'"'"'"},"session":"boss-zhaopin"}'
```
返回 NEED_LOGIN → 请用户在新标签里手动登录。

## 5. 诊断速查

| 症状 | 处理 |
|------|------|
| curl 连不上（exit code 7） | daemon 没起 → §1 启动 |
| daemon 起、扩展没连 | §2 处理 |
| find_tab 找不到标签 | daemon 重启过 → 用 newTab:true |
| 投递后页面空白/URL 带 `_security_check` | 平台风控，重 navigate，间隔拉长 |
