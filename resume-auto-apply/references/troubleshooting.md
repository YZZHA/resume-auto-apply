# 常见问题与排查（通用版）

## 投递前故障

| 症状 | 原因 | 处理 |
|------|------|------|
| curl 连不上 10086 | daemon 没运行 | environment-setup.md §1 启动 |
| status 显示 extension_connected: false | 扩展没连/daemon 刚升级 | 请用户打开浏览器确认扩展启用 |
| find_tab 找不到标签 | daemon 重启过 | navigate 用 newTab:true |
| navigate 后页面空白 / URL 带 `_security_check` | 平台风控 | 重新 navigate，动作间隔拉长 |
| 页面是登录页 | 新标签没登录态 | 请用户手动登录 |

## BOSS 单次投递故障

| 症状 | 原因 | 处理 |
|------|------|------|
| eval-safe 返回 SKIP 但页面明明有岗位 | 过滤条件全不满足 | 放宽薪资/关键词（问用户）；确认排除词没误伤 |
| eval-safe 返回 CLICK_ERR | 链接点击异常 | 重试；可能页面结构变了，snapshot 看实际 DOM |
| eval-comm 返回 not found | 页面不在详情面板状态 | 重新 navigate 搜索页 |
| eval-comm 返回 disabled | 按钮不可用（已投/关闭） | 跳过该岗位，下一轮 |
| close-dialog 一直 NO_DIALOG | 没弹隐私框（正常） | 直接继续 |
| vue-send 返回 NO_EDITOR | 没进聊天页 / 弹框未关 | sleep 后再试；检查 URL 是否 /web/geek/chat |
| vue-send 返回 SENT 但实际没发出去 | 招呼语太长/含特殊字符 | 缩短招呼语；检查 contenteditable 是否清空 |
| **发出去的招呼语是空的** | innerText 赋值失败 | 先 el.focus() 再赋 innerText；检查转义 |

## 智联故障

| 症状 | 原因 | 处理 |
|------|------|------|
| 标题不含城市名 | URL 没有 jl 城市代码 | 用 `jl{CITY_CODE}` 格式重导航 |
| click 返回成功但按钮没变"已投递" | 用了 evaluate btn.click()（React 不触发） | 改用 KWB `action:"click"` + `button.a-button.a--filled` |
| 投递后弹出新页面 | window.open 成功页 | 投递前先 evaluate `window.open=function(){return null}` |
| 按钮显示"已投递"还是点了 | 重复投递 | 投前检查按钮文本 |

## 批量过程问题

| 症状 | 原因 | 处理 |
|------|------|------|
| 连续多轮 SKIP | 关键词下岗位投完了 | 深滚 30-50 次 → navigate 刷新 → 换关键词 |
| 越投越慢 / 频繁验证码 | 触发风控 | 放慢节奏：动作间隔 5-10 秒，或暂停 10 分钟再继续 |
| 页面 DOM 变化脚本失效 | 平台改版 | snapshot 看实际结构，用 evaluate 找新选择器 |

## 已投数量核对

- BOSS：从消息页统计"已沟通"联系人，或手动计数
- 智联：详情页按钮"已投递"数量
- 不要依赖搜索页卡片状态（BOSS 卡片不自动更新已投状态，需要 navigate 刷新才变）
