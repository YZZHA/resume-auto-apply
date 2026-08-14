# 智联招聘 投递流程（通用版）

> 与 BOSS 的核心区别：**直接"立即投递"，不需要打招呼语**。所有偏好从 `~/.job-apply/user-config.md` 读取。

## 0. 与 BOSS 直聘的核心区别

| 维度 | BOSS直聘 | 智联招聘 |
|------|---------|---------|
| 沟通方式 | 先"立即沟通"再发招呼语 | 直接"立即投递"，无打招呼 |
| 投递结果 | 按钮变"已沟通" | 按钮变"已投递" |
| 弹窗问题 | 隐私保护确认框 | 投递后 `window.open()` 弹成功页（需拦截） |
| 搜索URL | `zhipin.com/web/geek/jobs?query=...&city=...` | `zhaopin.com/sou/jl{city}/p{page}?kw=...` |
| 前端框架 | Vue 2 | React（**btn.click() 无效，必须 CDP click**） |
| 加载方式 | 无限滚动 | 分页制（改 `/pN` 翻页） |

## 1. 🚨 城市代码 `jl` 的双重含义（最容易踩的坑）

| URL 格式 | `jl` 含义 | 结果 |
|---------|----------|------|
| `www.zhaopin.com/sou/jl765/kwxxx/p1` | **城市代码** ✅ | 深圳岗位 |
| `www.zhaopin.com/sou/jl489/kwxxx/p1` | **职位分类** ❌ | 全国岗位（489=技术类） |
| `www.zhaopin.com/sou/?keyword=xxx` | 无 jl ❌ | 全国岗位 |

**正确 URL（城市代码来自配置 `city_code_zhaopin`）：**
```text
https://www.zhaopin.com/sou/jl{CITY_CODE}/p1?kw={关键词URL编码}
```
**验证城市过滤**：页面标题必须含配置的城市名（如"深圳AI应用招聘信息"）。标题不含城市名 → 是全国的，重 navigate。

常用城市代码（公开信息）：北京 530 / 上海 538 / 广州 551 / 深圳 765 / 杭州 536

## 2. 单次投递时序

```
1. navigate 到职位详情页（https://www.zhaopin.com/jobdetail/{jobId}.htm）
   - 首次加载慢：20-30 秒超时
   - 详情页验证城市：页面文本含"深圳"+"某区"
2. sleep 3
3. 拦截 window.open 弹窗（投递后会弹成功页）
   evaluate: window.open=function(){return null}
4. CDP click 点"立即投递"（React 必须真实鼠标事件）
5. sleep 2
6. 验证：页面出现"已投递"文本
```

**核心命令（KWB CDP click，替代 btn.click()）：**
```json
{"action":"click","args":{"selector":"button.a-button.a--filled"},"session":"boss-zhaopin"}
```
> ⚠️ evaluate 里 `btn.click()` 在 React 页面不触发合成事件，返回 CLICKED 但投递不生效。**必须用 action:"click" + CSS 选择器。**

**验证已投递：**
```javascript
var btns=Array.from(document.querySelectorAll('button,a,span')).filter(function(b){return b.textContent.trim().includes('已投递')}).length;btns>0?'YES':'NO'
```

## 3. 批量策略（分页制）

- 智联是分页制：改 URL 中 `/pN`（p1→p2→p3）翻页，没有无限滚动
- 关键词轮换：按配置 keywords 池轮换，每词搜 2-5 页
- 每份投递约 8-10 秒（详情页加载慢）
- 详情页 `.htm` 和 `.h` 两种后缀都有效，最终重定向到 `.htm`

## 4. 陷阱表

| # | 问题 | 解决 |
|---|------|------|
| 1 | 搜索页点岗位不跳转（只展开） | 必须 navigate 到 jobdetail URL |
| 2 | 点"立即投递"后 `window.open()` 弹成功页 | 先 evaluate 拦截 `window.open=function(){return null}` |
| 3 | 城市过滤不生效，混入外省岗位 | 检查 URL 含 `jl{CITY_CODE}`；看标题有没有城市名 |
| 4 | `.htm` / `.h` 两种详情页后缀 | 都支持 |
| 5 | 重复投递同一岗位 | 投前检查按钮是否已是"已投递" |
| 6 | 页面有"立即沟通"和"立即投递"两个按钮 | **只点"立即投递"**，不碰"立即沟通" |
| 7 | 页面加载慢（尤其首次） | navigate 后等 3-5 秒 |
| 8 | `btn.click()` 点了没反应 | React 合成事件问题，改用 KWB CDP click |
