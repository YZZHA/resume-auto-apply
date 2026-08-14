# resume-auto-apply

自动投递简历的 Hermes Agent 技能（通用分享版）——在 **BOSS直聘 / 智联招聘** 上搜索、筛选并批量投递简历。

本技能为**通用分享版**：不含任何特定用户的个人信息，所有偏好（城市、薪资、关键词、打招呼语）通过用户本地配置文件读取；首次使用自动引导（onboarding），新手也能跟着走完一遍。

## 功能特性

- 🤖 **双平台**：BOSS直聘（Vue2 聊天页直发招呼语）+ 智联招聘（React CDP 点击直投）
- 🧭 **新手引导**：首次使用自动检查环境 → 引导填写配置 → 试投 1 份验证 → 批量投递
- 🔒 **隐私友好**：零个人信息硬编码，配置存放在本地 `~/.job-apply/user-config.md`
- 🛡️ **踩坑沉淀**：GATE CHECK 防误投、薪资单位双格式（K/万）、私用区字体解码、风控节奏控制
- ⚙️ **独立脚本**：`scripts/batch_apply.py` 提供不依赖 Hermes 的完整批量投递实现

## 环境要求

| 依赖 | 说明 |
|------|------|
| Hermes Agent | 桌面版（技能运行载体） |
| Kimi WebBridge | 浏览器控制桥（本地 daemon + 浏览器扩展） |
| Chrome / Edge | 已安装 KWB 扩展的浏览器 |
| BOSS直聘 / 智联招聘 账号 | 浏览器中提前登录 |

## 安装

1. 下载/克隆本仓库
2. 将 `resume-auto-apply/` 文件夹放入 Hermes 技能目录：
   ```
   <hermes-home>/skills/productivity/resume-auto-apply/
   ```
3. 重启 Hermes（或重新加载技能）
4. 对 Hermes 说：**"帮我投简历"** 或 **"我要自动投递 BOSS直聘"**

## 首次使用（自动引导）

```
Step 0  读取配置 ~/.job-apply/user-config.md（无 → 逐项提问生成）
Step 1  检查 KWB daemon + 浏览器扩展连接
Step 2  检查浏览器已登录目标平台
Step 3  按配置生成参数化投递脚本
Step 4  试投 1 份验证（找到岗位 → 点击沟通 → 招呼语发送成功）
Step 5  批量循环（达目标 / 风控 / 无新岗位才停）
```

配置模板见 `resume-auto-apply/templates/user-config.example.md`。

## 独立脚本模式（scripts/batch_apply.py）

不依赖 Hermes，直接由 cron / 任务计划程序驱动：

```bash
# 1. 先按模板创建配置文件（必须）
#    复制 resume-auto-apply/templates/user-config.example.md 到 ~/.job-apply/user-config.md 并填写

# 2. 运行（Python 3.10+，仅标准库）
python scripts/batch_apply.py
```

脚本会自动从 `~/.job-apply/user-config.md` 读取城市、关键词、打招呼语，无需改代码。

### 安全护栏（内置，防止封号）

| 护栏 | 说明 |
|------|------|
| 持久化去重 | 已投岗位写入 `applied_jobs.txt`，跨天不重投、绝不骚扰同一 HR |
| 死循环防护 | 命中已投岗位 → 刷新后 `continue`，绝不落入投递流程 |
| 硬顶 | 单次最多 100 份 / 250 轮 / 75 分钟，任一到达即停 |
| 熔断 | 连续 5 次 comm 失败或异常返回 → 立即停止（账号受限信号） |
| PID 锁 | `batch.lock` 防多实例同时运行 |
| 慢节奏 | 每份之间 8 秒+ 停顿，模拟真人操作 |
| 投递量 | 默认 100 份/天（BOSS 每日沟通上限 150，留余量防风控） |

> ⚠️ 自动投递有封号风险（本项目的实战教训：曾因脚本死循环 + 整夜高频运行导致账号被封）。请务必：控制每日投递量、避开深夜运行、发现异常立即停止。使用本项目造成的账号风险由使用者自行承担。

## 目录结构

```
resume-auto-apply/
├── SKILL.md                        主流程 + 引导 + 关键铁律
├── references/
│   ├── environment-setup.md        KWB 环境检查/安装/启动/恢复
│   ├── boss-zhipin.md              BOSS直聘完整流程（Vue2 sendText、时序）
│   ├── zhaopin.md                  智联招聘完整流程（CDP click、城市验证）
│   ├── evaluate-scripts.md         参数化核心脚本模板
│   └── troubleshooting.md          常见问题与排查表
└── templates/
    └── user-config.example.md      用户配置模板
scripts/
└── batch_apply.py                  独立批量投递脚本（安全加固版 v2）
```

## 安全提醒

- 投递平台有风控机制，单日投递量请合理设置（默认 100 份/天）
- 打招呼语是个人简历的浓缩，发出前请自行核对
- 你的个人配置（城市/薪资/招呼语）存放在本地 `~/.job-apply/`，**不会**进入本仓库

## License

[MIT](./LICENSE)
