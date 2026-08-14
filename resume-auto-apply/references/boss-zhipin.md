# BOSS直聘 投递流程（通用版）

> 技术细节均经实战验证。所有个人偏好（城市/薪资/关键词/招呼语）来自 `~/.job-apply/user-config.md`，本文件不含任何硬编码预设。

## 0. API 调用格式

所有 KWB 请求用 `args` 嵌套格式并携带 `session` 字段：

| Action | 请求格式 |
|--------|---------|
| navigate | `{"action":"navigate","args":{"url":"...","newTab":false},"session":"boss-zhaopin"}` |
| click | `{"action":"click","args":{"selector":"..."},"session":"boss-zhaopin"}` |
| evaluate | `{"action":"evaluate","args":{"code":"..."},"session":"boss-zhaopin"}` |
| snapshot | `{"action":"snapshot","args":{},"session":"boss-zhaopin"}` |

`find_tab` 需传完整 URL（`*zhipin.com*` 通配符不可用）。

## 1. 搜索 URL 构造

```text
https://www.zhipin.com/web/geek/jobs?query={关键词URL编码}&city={CITY_CODE}
```

- 关键词：配置 `keywords` 池中的词，URL 编码（如 AI应用 → AI%E5%BA%94%E7%94%A8）
- 城市代码：配置 `city_code_boss`（示例：深圳 101280600）
- 可选区域过滤：追加 `&district=xxx`（示例区域代码 101280606）——**默认不加**，除非用户要求限定区域

## 2. 页面就绪检测

BOSS 是 Vue 前端，navigate 后内容异步渲染。**navigate → sleep 5 秒** 再操作。

```json
{"action":"evaluate","args":{"code":"var cards=document.querySelectorAll('a[href*=\"/job_detail/\"]').length;cards>0?'READY:'+cards:'NOT_READY'"},"session":"boss-zhaopin"}
```
NOT_READY → 再等 2-3 秒重试；URL 含 `_security_check` → 重新 navigate。

## 3. 单次投递（11 步时序）

```
1. 确保在搜索页        → navigate 搜索 URL（newTab:false）
2. sleep 5             → Vue 渲染职位列表
3. 点击合适岗位        → evaluate safe eval（references/evaluate-scripts.md §1）
4. 检查返回值          → 只有 CLICKED_OK 继续；SKIP 直接进下一轮（GATE CHECK！）
5. sleep 3             → 详情面板加载
6. 点"立即沟通/继续沟通" → evaluate comm 脚本
7. sleep 4             → 页面导航到独立聊天页 /web/geek/chat
8. 关闭隐私保护弹框    → evaluate dialog 脚本（如存在）
9. sleep 2
10. Vue2 直接发送      → evaluate vue-send 脚本（调 editor.sendText()）
11. 验证发送           → 检查 contenteditable 是否清空 / 返回 SENT
```

**推荐链式调用：**
```powershell
curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@nav.json"
sleep 5
$r = curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@eval-safe.json"
if ($r -match "CLICKED_OK") {
  sleep 3
  curl.exe ... @eval-comm.json
  sleep 4
  curl.exe ... @close-dialog.json
  sleep 2
  $s = curl.exe ... @vue-send.json
  # 检查 $s 含 SENT
} else {
  # 没找到合适岗位 → 刷新/滚动，不要碰"立即沟通"！
}
```

## 4. 两个按钮的区别

| 按钮 | 含义 | 行为 |
|------|------|------|
| "立即沟通" | 首次联系 | 导航到独立聊天页 `/web/geek/chat`，**不会自动发任何消息** |
| "继续沟通" | 已有过联系 | 进入已有对话 |

**BOSS 不会自动发送招呼语**——必须 Step 10 主动调 `editor.sendText()`。

## 5. Vue2 聊天组件（发送招呼语的唯一可靠方式）

BOSS 聊天页用 Vue 2 的 `Editor` 组件：

| 属性 | 访问方式 |
|------|---------|
| 组件根 | `.editor-container` |
| Vue 实例 | `el.__vue__` |
| 控制属性 | `editor._data.enableSubmit`（默认 false，所以按钮永远点不动） |
| 发送方法 | `editor.sendText()`（含 WebSocket 调用） |

**为什么按钮点击无效**：Vue 2 响应式基于 `Object.defineProperty`，合成事件（dispatchEvent/innerText）不经过 setter；按钮 `v-show` 绑定 computed，依赖响应式 data。所以：

- ❌ 不要点 `.btn-sure-v2`（永远是 disabled）
- ❌ 不要用"contenteditable + 点发送按钮"旧流程
- ✅ 直接 `editor.sendText()`

**发送脚本（打招呼语来自配置）：**
```javascript
var editor=document.querySelector('.editor-container')?.__vue__;
if(editor&&editor.sendText){
  var msg='{GREETING}';
  var el=document.querySelector('[contenteditable]');
  if(el){el.focus();el.innerText=msg}
  editor._data.enableSubmit=true;
  editor.sendText();
  'SENT'
}else{'NO_EDITOR'}
```

## 6. 隐私保护弹框

投递较多后点"立即沟通"可能弹出号码隐私保护确认框（含"确定"+"取消"），会阻止聊天面板加载。在 Step 8 检测并点"确定"关闭。**不是每次都有，检测代码保留以防万一。**

## 7. 批量策略：刷新优先、深滚加载

- BOSS 搜索支持无限滚动（每次滚到底约加载 15 个岗位）
- **主策略：同一关键词 navigate + 深滚刷新**，不要频繁换词
- 深滚：`window.scrollTo(0,document.body.scrollHeight)`，间隔 0.5 秒，**30-50 次**可覆盖数百岗位
- 每投 3-5 份 → navigate 回同一搜索 URL 刷新
- 连续 10+ 轮全 SKIP → 换下一个关键词（只在配置 keywords 池内换）
- 关键词池穷尽 → 提示用户，或按配置切智联

## 8. 会话生命周期注意

- 升级/重启 daemon 后：`newTab:true` + 用户重新登录（见 environment-setup.md §4）
- 同一 session 名 + `newTab:false` 保持同一标签页，避免丢历史
- 登录态检查：页面文本是否含"立即沟通"
