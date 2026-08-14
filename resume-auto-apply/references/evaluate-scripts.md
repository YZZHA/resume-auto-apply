# 参数化核心脚本模板（evaluate-scripts）

> 使用前先按 `~/.job-apply/user-config.md` 替换占位符 `{VAR}`。
> 每个脚本存为独立 JSON 文件到 `$env:TEMP`，然后 `curl.exe --data-binary "@file"` 调用。
> ⚠️ write_file 时 JSON 字符串里的双引号按工具要求转义。

## §1. 安全找职位并点击（eval-safe.json）——BOSS 直聘

**作用**：在搜索结果页找第一个符合配置条件的岗位并点击；找不到返回 SKIP。

**替换占位符：**
- `{SALARY_MIN}` / `{SALARY_MAX}`：配置的薪资上下限（K）。**区间薪资用 Math.max 查上限、Math.min 查下限**
- `{EXCLUDE_PURE_DEV}`：配置 `exclude_pure_dev` 为 true 时替换成下面这行（去掉"只含开发不含应用"的岗位），为 false 时替换成空字符串：
  ```javascript
  if(!d.includes('应用')&&d.includes('开发'))continue;
  ```
- 排除词表（实习/AIGC/算法/测试/销售…）如需调整，直接改 `d.includes('...')` 列表

```json
{"action":"evaluate","args":{"code":"function dec(t){return t.replace(/[\\uE031-\\uE03A]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xE031+48)})}var links=Array.from(document.querySelectorAll('a[href*=\"/job_detail/\"]'));var found=null;for(var l of links){var p=l.closest('li');var t=p?p.textContent:l.textContent;var d=dec(t);if(d.includes('实习')||d.includes('元/天')||d.includes('天/周'))continue;if(d.includes('AIGC')||d.includes('视频')||d.includes('主播')||d.includes('带货')||d.includes('销售')||d.includes('营销')||d.includes('算法')||d.includes('测试'))continue;{EXCLUDE_PURE_DEV}var dl=d.toLowerCase();if(!dl.includes('ai')&&!d.includes('Agent')&&!d.includes('大模型')&&!d.includes('智能体')&&!d.includes('RAG'))continue;var sl=d.match(/(\\d+)\\s*K/gi);if(sl){var nums=sl.map(function(s){return parseInt(s)});var maxK=Math.max.apply(null,nums);if(maxK>{SALARY_MAX})continue;if(Math.min.apply(null,nums)<{SALARY_MIN})continue}var sw=d.match(/(\\d+(\\.\\d+)?)\\s*万/g);if(sw){var numsW=sw.map(function(s){return parseFloat(s)*10});var maxW=Math.max.apply(null,numsW);if(maxW>{SALARY_MAX})continue}if(l.textContent.trim().length>2){found=l;break}}if(found)try{found.click();'CLICKED_OK:'+found.textContent.trim().substring(0,35)}catch(e){'CLICK_ERR:'+e}else{'SKIP'}"},"session":"boss-zhaopin"}
```

**关键设计（勿删）：**
1. `dec()` 解码 BOSS 私用区字体编码（U+E031~U+E03A → 0-9），否则薪资正则匹配不到
2. `var t=p?p.textContent:l.textContent` — `closest('li')` 为空时用链接文本兜底，避免过滤全部失效
3. **不要**在脚本里检查卡片是否有 button（BOSS 职位卡内无 button，加了会全部 SKIP）
4. AI 关键词判断**必须大小写不敏感**：`var dl=d.toLowerCase(); !dl.includes('ai')` — 否则漏掉"ai应用工程师"等小写岗位
5. 薪资检查覆盖 `K` 和 `万` 两种格式；`万` 转 `K`（×10）后同样查上限

## §2. 点"立即沟通/继续沟通"（eval-comm.json）

```json
{"action":"evaluate","args":{"code":"var btn=Array.from(document.querySelectorAll('a')).find(a=>a.textContent.trim()==='立即沟通'||a.textContent.trim()==='继续沟通')||Array.from(document.querySelectorAll('button')).find(b=>b.textContent.trim()==='立即沟通'||b.textContent.trim()==='继续沟通');if(btn&&!btn.classList.contains('is-disabled')&&!btn.disabled){btn.click();'clicked:'+btn.textContent.trim()}else if(btn){'disabled:'+btn.textContent.trim()}else{'not found'}"},"session":"boss-zhaopin"}
```

## §3. 关闭隐私弹框（close-dialog.json）

```json
{"action":"evaluate","args":{"code":"var dialog=Array.from(document.querySelectorAll('.dialog,.modal,[class*=confirm]')).find(function(el){return el.textContent.includes('确定')&&el.textContent.includes('取消')});if(dialog){var cb=Array.from(dialog.querySelectorAll('button,a,div,span')).find(function(el){return el.textContent.trim()==='确定'});if(cb){cb.click();'CLOSED'}else{'NO_BTN'}}else{'NO_DIALOG'}"},"session":"boss-zhaopin"}
```

## §4. Vue2 直接发送招呼语（vue-send.json）——唯一可靠方式

```json
{"action":"evaluate","args":{"code":"var editor=document.querySelector('.editor-container')?.__vue__;if(editor&&editor.sendText){var msg='{GREETING}';var el=document.querySelector('[contenteditable]');if(el){el.focus();el.innerText=msg}editor._data.enableSubmit=true;editor.sendText();'SENT'}else{'NO_EDITOR'}"},"session":"boss-zhaopin"}
```

> `{GREETING}` 换成用户配置的招呼语。若招呼语含单引号/双引号，先转义或改用 base64 传递。

## §5. 导航到搜索页（nav-search.json）

```json
{"action":"navigate","args":{"url":"https://www.zhipin.com/web/geek/jobs?query=AI%E5%BA%94%E7%94%A8&city={CITY_CODE}","newTab":false},"session":"boss-zhaopin"}
```

## §6. 深滚加载（scroll.json）

```json
{"action":"evaluate","args":{"code":"window.scrollTo(0,document.body.scrollHeight);'SCROLLED'"},"session":"boss-zhaopin"}
```

## §7. 页面健康检查（health.json）

```json
{"action":"evaluate","args":{"code":"'url='+location.href+' links='+document.querySelectorAll('a[href*=\"/job_detail/\"]').length"},"session":"boss-zhaopin"}
```
URL 含 `_security_check` 或 `links=0` → 被安全验证拦截，重新 navigate。

## §8. 智联专用（block-apply.json）

```json
{"action":"click","args":{"selector":"button.a-button.a--filled"},"session":"boss-zhaopin"}
```

## 链式调用示例（PowerShell）

```powershell
# 先准备好 nav.json / eval-safe.json / eval-comm.json / close-dialog.json / vue-send.json
curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@nav.json"
Start-Sleep 5
$r = curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@eval-safe.json"
if ($r -match "CLICKED_OK") {
  Start-Sleep 3
  curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@eval-comm.json" | Out-Null
  Start-Sleep 4
  curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@close-dialog.json" | Out-Null
  Start-Sleep 2
  curl.exe -s -X POST http://127.0.0.1:10086/command -H "Content-Type: application/json" --data-binary "@vue-send.json"
} else {
  Write-Output "SKIP 本轮，刷新或滚动后再试"
}
```
