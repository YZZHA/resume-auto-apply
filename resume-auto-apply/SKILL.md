---
name: resume-auto-apply
description: 自动投递简历通用工作流（BOSS直聘/智联招聘）——首次使用引导（环境检查、配置招呼语、试投验证）、批量投递、踩坑沉淀。通用分享版，不含任何个人预设，所有偏好从用户配置文件读取。
---

# 自动投递简历（通用版）

> 在 BOSS直聘 / 智联招聘 上搜索、筛选并批量投递简历。本技能为**通用分享版**：不含任何特定用户的个人信息，所有偏好通过 `~/.job-apply/user-config.md` 读取；首次使用自动引导（onboarding），小白也能跟着走完一遍。

## 触发条件

用户说"帮我投简历 / 投递 / 批量投岗位 / 自动投"等，目标平台为 BOSS直聘（zhipin.com）或智联招聘（zhaopin.com）。

## 首次使用引导（Onboarding）—— 每次会话都从 Step 0 开始

**核心原则：按顺序执行检查；哪一步失败就停在哪一步，解决后再继续。全部通过后才开始正式投递。**

### Step 0. 读取用户配置
- 配置文件：`~/.job-apply/user-config.md`（Windows 即 `C:\Users\<当前用户>\.job-apply\user-config.md`）
- **存在** → 读取全部字段 → Step 1
- **不存在** → **引导用户填写**：按 `templates/user-config.example.md` 逐项询问（城市、薪资范围、目标方向、招呼语、每日目标……），生成配置文件。招呼语可让用户直接粘贴；用户没准备时按下方"招呼语编写规则"帮用户起草初稿，**给用户确认后再落盘**。
- 配置缺失/明显不合理（如薪资范围倒挂）→ 只补问缺失项，不要全量重问。

### Step 1. 检查 Kimi WebBridge（KWB）环境
```powershell
curl.exe -s http://127.0.0.1:10086/status
```
- `extension_connected: true` → 通过
- daemon 未运行 → 按 `references/environment-setup.md` §1 启动
- daemon 在但 `extension_connected: false` → 请用户打开浏览器确认 KWB 扩展已启用，等确认后重查

### Step 2. 检查浏览器登录态
用 KWB navigate 到目标平台搜索页（URL 用配置里的城市代码构造），evaluate 验证：
- BOSS直聘：页面文本含"立即沟通"→ 已登录；否则请用户手动登录
- 智联招聘：页面标题含配置的城市名 → 已登录+城市过滤生效；否则请用户手动登录

### Step 3. 按配置生成投递脚本（JSON 临时文件）
把 `references/evaluate-scripts.md` 中的模板按配置替换占位符，写入 `$env:TEMP`：

| 占位符 | 替换为 |
|--------|--------|
| `{CITY_CODE}` | 配置的 BOSS 城市代码 |
| `{SALARY_MIN}` | 配置的薪资下限（K） |
| `{SALARY_MAX}` | 配置的薪资上限（K） |
| `{EXCLUDE_PURE_DEV}` | 是否排除纯开发岗（true/false） |
| `{GREETING}` | 用户招呼语（写入 JSON 时注意引号转义） |

**规则：一个 evaluate 动作 = 一个 JSON 文件，一次 write_file + 一次 curl.exe --data-binary "@file"。不要把多个动作塞进一个大脚本。**

### Step 4. 试投 1 份（小规模验证）
跑一次完整单循环（BOSS 流程见 `references/boss-zhipin.md` §3，智联见 `references/zhaopin.md` §2），确认三件事：
1. 找到合适岗位（返回 CLICKED_OK）
2. 沟通/投递按钮点击成功
3. **招呼语真正发送成功**（BOSS：返回 SENT；智联：按钮变"已投递"）
- ✅ 通过 → 进入批量
- ❌ 失败 → 按 `references/troubleshooting.md` 排查，修好再批量

### Step 5. 批量循环
按用户 `daily_target` 持续投递。**到达目标前不主动中断**，除非：连续 10+ 轮无合适岗位（换关键词→换平台）、出现风控迹象（验证码/异常弹窗）、或用户叫停。

## 用户配置（~/.job-apply/user-config.md）

完整模板见 `templates/user-config.example.md`。核心字段：

| 字段 | 含义 | 示例 |
|------|------|------|
| `name` | 称呼（可选，进招呼语） | 张三 |
| `city` / `city_code_boss` / `city_code_zhaopin` | 目标城市 + 双平台城市代码 | 深圳 / 101280600 / 765 |
| `salary_min` / `salary_max` | 薪资范围（K，**区间薪资取最大值判断上限**） | 9 / 20 |
| `keywords` | 目标方向关键词池 | AI应用, Agent, 大模型, 智能体 |
| `exclude` | 排除方向 | 实习, AIGC, 算法, 测试, 销售, 主播, 带货, 视频 |
| `exclude_pure_dev` | 排除"只含开发不含应用"的岗位 | true |
| `greeting` | 打招呼语（仅 BOSS 用；智联直接投递不需要） | 见模板 |
| `resume_path` | 简历文件路径（可选） | C:\Users\x\Desktop\简历.pdf |
| `daily_target` | 单日投递目标份数 | 30 |

## 平台选择

| 条件 | 走哪个流程 |
|------|-----------|
| 用户提到 BOSS直聘 / zhipin | `references/boss-zhipin.md` |
| 用户提到 智联 / zhaopin | `references/zhaopin.md` |
| 未指定平台 | 先 BOSS（可发招呼语、主动性强），投不动再切智联 |

## 关键铁律（踩坑沉淀，双平台通用）

1. **GATE CHECK**：evaluate 没找到合适岗位（返回 SKIP）时，**绝不**点"立即沟通/立即投递"。只有 CLICKED_OK 才继续。
2. **优先 evaluate() 而非 @e refs**：平台页面 DOM 频繁变化，@e 引用每次切页就失效。
3. **BOSS 招呼语不会自动发送**：点"立即沟通"后必须调 Vue2 `editor.sendText()`，按钮点击被 `enableSubmit` 阻止。
4. **智联必须用 KWB CDP click**（`action:"click"` + CSS 选择器）：`btn.click()` 不触发 React 合成事件，点了等于没点。
5. **刷新优先于换词**：同一关键词 navigate+深滚刷新就有新岗位；连续 10+ 轮全 SKIP 才换下一个关键词，且只换目标方向内的词。
6. **节奏**：每个动作间 sleep 2-5 秒（navigate 后 5 秒），防风控。
7. **不写大脚本**：拆成小 evaluate 步骤，每步结果可见可调试。大脚本易 SyntaxError 且不可排错。
8. **中文 JSON 用文件传**：write_file 写 JSON 文件 + `curl.exe --data-binary "@file"`，不要在命令行 -d 里传中文。
9. **薪资单位两种**：`K` 和 `万` 都要解析（1.5万 = 15K），上限用 Math.max 检查。
10. **BOSS 薪资字体是 Unicode 私用区编码**（U+E031~U+E03A 映射 0-9），正则 `\d` 匹配不到，必须先用 `dec()` 解码。

## 招呼语编写规则（帮用户起草时用）

1. 项目成果优先，工具名靠后——先说"我用 XX 解决了 XX 问题"，不列"我会什么工具"
2. 2-3 句话，HR 扫一眼能懂
3. 模板结构：`您好，我做过{项目/成果}，熟悉{技术栈/工具链}。简历和项目链接可以发您看看吗？`
4. 起草后**必须让用户确认/修改**，不要用未经确认的招呼语投递

## 完成汇报

批量结束（达目标/无新岗位/用户叫停）后，按此模板汇报：

```
今日投递：N 份（BOSS x / 智联 y）
- 平台 / 关键词 / 轮次
- 已沟通 / 已投递明细
- 遇到的问题与处理
- 明日建议（换词 / 换区 / 调薪资）
```

## Reference 文件

- `references/environment-setup.md` — KWB 环境检查/安装/启动/扩展恢复/标签页丢失
- `references/boss-zhipin.md` — BOSS直聘完整投递流程（时序、Vue2 发送、隐私弹框、深滚刷新）
- `references/zhaopin.md` — 智联招聘完整投递流程（CDP click、城市验证、window.open 拦截）
- `references/evaluate-scripts.md` — 参数化核心脚本模板（safe eval / comm / dialog / vue-send / scroll）
- `references/troubleshooting.md` — 常见问题与排查表
- `templates/user-config.example.md` — 用户配置文件模板
