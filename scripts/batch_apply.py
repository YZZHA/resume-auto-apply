# -*- coding: utf-8 -*-
"""BOSS直聘批量投递脚本 v2（通用分享版，安全加固）

所有个人配置从 ~/.job-apply/user-config.md 读取（见 templates/user-config.example.md），
本文件不含任何个人数据。已投岗位持久化去重到 applied_jobs.txt。

安全护栏：
- 死循环防护：已投岗位绝不重投（持久化去重）
- 硬顶：最大投递数/最大轮次/最大运行时长
- 熔断：连续 comm 失败或异常返回立即停止
- PID 锁：防多实例同时运行
- 慢节奏：每份之间停顿，模拟真人操作
"""
import json, time, urllib.request, urllib.parse, os, datetime, sys, re

DAEMON = "http://127.0.0.1:10086/command"
SESSION = "boss-zhaopin"
HOME = os.path.expanduser("~")
CONFIG_FILE = os.path.join(HOME, ".job-apply", "user-config.md")
APPLIED_FILE = os.path.join(HOME, ".job-apply", "applied_jobs.txt")
LOCK_FILE = os.path.join(HOME, ".job-apply", "batch.lock")
LOG = os.path.join(HOME, ".job-apply", "webbridge-batch.log")

# ---- 安全护栏参数（可按需修改）----
TARGET = 100              # 每日投递上限（BOSS 每日沟通上限 150，留余量）
MAX_ROUNDS = 250          # 最大轮次硬顶
MAX_RUNTIME_MIN = 75      # 最大运行时长（分钟）

def log(msg):
    line = "[%s] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# ---------- 配置读取（从 user-config.md 解析 YAML 风格字段） ----------

def load_config():
    """读取 ~/.job-apply/user-config.md，返回 dict。缺失字段用默认占位。"""
    cfg = {
        "city_code_boss": "101280100",   # 默认深圳，务必改成自己的城市
        "greeting": "",
        "keywords": ["AI应用开发", "agent", "RAG", "智能体"],
    }
    if not os.path.exists(CONFIG_FILE):
        log("!!! 未找到 %s，请先按模板创建配置文件" % CONFIG_FILE)
        return None
    with open(CONFIG_FILE, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"city_code_boss:\s*([0-9]+)", text)
    if m:
        cfg["city_code_boss"] = m.group(1)
    m = re.search(r"greeting:\s*\|?\s*\n((?:\s+.*\n?)*)", text)
    if m:
        cfg["greeting"] = "\n".join(l.strip() for l in m.group(1).splitlines() if l.strip())
    m = re.search(r"keywords:\s*\n((?:\s*-\s*.*\n?)*)", text)
    if m:
        kws = re.findall(r"-\s*(.+)", m.group(1))
        if kws:
            cfg["keywords"] = [k.strip() for k in kws]
    if not cfg["greeting"]:
        log("!!! user-config.md 缺少 greeting，无法投递")
        return None
    return cfg

# ---------- HTTP ----------

def post(payload, timeout=60):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(DAEMON, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "error": str(e)}

def ev(code):
    return post({"action": "evaluate", "args": {"code": code}, "session": SESSION})

def nav(url):
    return post({"action": "navigate", "args": {"url": url, "newTab": False}, "session": SESSION})

# ---------- 锁 / 去重 ----------

def acquire_lock():
    if os.path.exists(LOCK_FILE):
        try:
            old_pid = int(open(LOCK_FILE).read().strip())
            r = os.system("tasklist /FI \"PID eq %d\" 2>nul | findstr %d >nul" % (old_pid, old_pid))
            if r == 0:
                log("!!! 已有实例在运行 (PID %d)，退出" % old_pid)
                return False
        except Exception:
            pass
    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))
    return True

def release_lock():
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    except Exception:
        pass

def load_applied():
    s = set()
    if os.path.exists(APPLIED_FILE):
        with open(APPLIED_FILE, encoding="utf-8") as f:
            for line in f:
                s.add(line.strip())
    return s

def save_applied(job):
    with open(APPLIED_FILE, "a", encoding="utf-8") as f:
        f.write(job + "\n")

# ---------- 浏览器脚本模板 ----------

def make_eval_safe():
    return r"""function dec(t){return t.replace(/[\uE031-\uE03A]/g,function(c){return String.fromCharCode(c.charCodeAt(0)-0xE031+48)})}var links=Array.from(document.querySelectorAll('a[href*="/job_detail/"]'));var found=null;for(var l of links){var p=l.closest('li');var t=p?p.textContent:l.textContent;var d=dec(t);if(d.includes('实习')||d.includes('元/天')||d.includes('天/周'))continue;var em=d.match(/\d+\s*[-~～－]\s*\d+\s*年/);var om=d.match(/(^|[^\d])\d{1,2}\s*年/);if(d.indexOf('经验不限')<0){if(em){var nm=em[0].match(/\d+/g).map(function(n){return parseInt(n)});if(!(nm[0]===1&&nm[1]===3))continue}else if(om){continue}}if(d.includes('AIGC')||d.includes('视频')||d.includes('主播')||d.includes('带货')||d.includes('销售')||d.includes('营销')||d.includes('算法')||d.includes('测试'))continue;var dl=d.toLowerCase();if(!dl.includes('ai')&&!d.includes('Agent')&&!d.includes('大模型')&&!d.includes('智能体')&&!d.includes('RAG'))continue;var sl=d.match(/(\d+)\s*K/gi);if(sl){var nums=sl.map(function(s){return parseInt(s)});var maxK=Math.max.apply(null,nums);if(maxK>999)continue;if(Math.min.apply(null,nums)<0)continue}var sw=d.match(/(\d+(\.\d+)?)\s*万/g);if(sw){var numsW=sw.map(function(s){return parseFloat(s)*10});var maxW=Math.max.apply(null,numsW);if(maxW>999)continue}if(l.textContent.trim().length>2){found=l;break}}if(found)try{found.click();'CLICKED_OK:'+found.textContent.trim().substring(0,35)}catch(e){'CLICK_ERR:'+e}else{'SKIP'}"""

EVAL_COMM = r"""var btn=Array.from(document.querySelectorAll('a')).find(a=>a.textContent.trim()==='立即沟通'||a.textContent.trim()==='继续沟通')||Array.from(document.querySelectorAll('button')).find(b=>b.textContent.trim()==='立即沟通'||b.textContent.trim()==='继续沟通');if(btn&&!btn.classList.contains('is-disabled')&&!btn.disabled){btn.click();'clicked:'+btn.textContent.trim()}else if(btn){'disabled:'+btn.textContent.trim()}else{'not found'}"""

CLOSE_DIALOG = r"""var closed=0;var block=document.querySelector('.chat-block-dialog,[class*=chat-block]');if(block){var sb=Array.from(block.querySelectorAll('a,button,div,span')).find(function(el){return el.textContent.trim()==='好'});if(sb){sb.click();closed++}}var dialog=Array.from(document.querySelectorAll('.dialog,.modal,[class*=confirm]')).find(function(el){return el.textContent.includes('确定')&&el.textContent.includes('取消')});if(dialog){var cb=Array.from(dialog.querySelectorAll('button,a,div,span')).find(function(el){return el.textContent.trim()==='确定'});if(cb){cb.click();closed++}}closed>0?'CLOSED:'+closed:'NO_DIALOG'"""

def make_vue_send(greeting):
    return "var editor=document.querySelector('.editor-container')?.__vue__;if(editor&&editor.sendText){var msg='" + greeting + "';var el=document.querySelector('[contenteditable]');if(el){el.focus();el.innerText=msg}editor._data.enableSubmit=true;editor.sendText();'SENT'}else{'NO_EDITOR'}"

def main():
    cfg = load_config()
    if cfg is None:
        sys.exit(1)
    if not acquire_lock():
        sys.exit(0)
    try:
        _run(cfg)
    finally:
        release_lock()

def _run(cfg):
    city = cfg["city_code_boss"]
    keywords = cfg["keywords"]
    vue_send = make_vue_send(cfg["greeting"])
    eval_safe = make_eval_safe()
    kw_urls = [(k, "https://www.zhipin.com/web/geek/jobs?query=%s&city=%s" % (urllib.parse.quote(k), city)) for k in keywords]

    log("======== 批量投递 v2(通用版) 启动 target=%d 城市=%s ========" % (TARGET, city))
    sent = 0
    ki = 0
    skip_streak = 0
    rounds = 0
    comm_fail_streak = 0
    abnormal_streak = 0
    start_time = time.time()

    applied_jobs = load_applied()
    log("已投历史岗位 %d 个（持久化去重）" % len(applied_jobs))

    kw_name, kw_url = kw_urls[ki]
    log("导航到关键词[%s]" % kw_name)
    nav(kw_url)
    time.sleep(6)

    while sent < TARGET:
        rounds += 1
        elapsed_min = (time.time() - start_time) / 60.0

        if rounds > MAX_ROUNDS:
            log("!!! 达到最大轮次(%d)，停止" % MAX_ROUNDS)
            break
        if elapsed_min > MAX_RUNTIME_MIN:
            log("!!! 达到最大运行时长(%.0f 分钟)，停止" % elapsed_min)
            break

        if rounds % 5 == 0:
            log("节奏停顿 8 秒")
            time.sleep(8)

        r = ev("'URL:'+location.href")
        url = r.get("data", {}).get("value", "")
        if "_security_check" in url:
            log("!!! 风控拦截(_security_check)，停止")
            break

        r = ev(eval_safe)
        v = r.get("data", {}).get("value", "")
        if v.startswith("CLICKED_OK"):
            abnormal_streak = 0
            skip_streak = 0
            job = v[11:]
            if job in applied_jobs:
                log("已投过该岗位(%s)，跳过" % job)
                for _ in range(3):
                    ev("window.scrollTo(0,document.body.scrollHeight)")
                    time.sleep(1)
                nav(kw_url)
                time.sleep(6)
                continue  # 关键：刷新后绝不落入投递流程
            else:
                log(">>> 命中岗位: %s" % job)
        elif v == "SKIP":
            skip_streak += 1
            log("SKIP(连续%d轮)" % skip_streak)
            for _ in range(8):
                ev("window.scrollTo(0,document.body.scrollHeight)")
                time.sleep(0.8)
            if skip_streak >= 8:
                ki = (ki + 1) % len(kw_urls)
                kw_name, kw_url = kw_urls[ki]
                log("连续8轮SKIP -> 换关键词[%s]" % kw_name)
                nav(kw_url)
                time.sleep(6)
                skip_streak = 0
            else:
                time.sleep(3)
                continue
        else:
            abnormal_streak += 1
            log("异常返回: %s (连续%d次)" % (v, abnormal_streak))
            if abnormal_streak >= 5:
                log("!!! 连续5次异常返回，熔断停止")
                break
            time.sleep(5)
            continue

        time.sleep(4)
        r = ev(EVAL_COMM)
        v = r.get("data", {}).get("value", "")
        log("comm: %s" % v)
        if not v.startswith("clicked"):
            comm_fail_streak += 1
            log("comm 失败(%s) 连续%d次" % (v, comm_fail_streak))
            if comm_fail_streak >= 5:
                log("!!! 连续5次 comm 失败（疑似账号受限），熔断停止")
                break
            nav(kw_url)
            time.sleep(6)
            continue
        comm_fail_streak = 0

        time.sleep(2)
        ev(CLOSE_DIALOG)
        time.sleep(1)
        editor_ready = False
        for i in range(12):
            time.sleep(2)
            ev(CLOSE_DIALOG)
            r = ev("'URL:'+location.href+'|EDITOR:'+(!!document.querySelector('.editor-container'))")
            val = r.get("data", {}).get("value", "")
            if "_security_check" in val:
                log("!!! 风控拦截，停止")
                break
            if "EDITOR:true" in val:
                editor_ready = True
                break
        if not editor_ready:
            log("聊天页未就绪，放弃该岗位")
            applied_jobs.add(job)
            save_applied(job)
            nav(kw_url)
            time.sleep(6)
            continue

        ev(CLOSE_DIALOG)
        time.sleep(1)
        r = ev(vue_send)
        v = r.get("data", {}).get("value", "")
        log("send: %s" % v)

        if v == "SENT":
            time.sleep(2)
            r = ev("(function(){var ed=document.querySelector('[contenteditable]');return ed&&(ed.innerText||'').trim().length===0?'EMPTY':'NOT_EMPTY'})()")
            if r.get("data", {}).get("value") == "EMPTY":
                sent += 1
                applied_jobs.add(job)
                save_applied(job)
                log("### 第 %d 份送达 ✓ (%s)" % (sent, job))
            else:
                log("SENT 但输入框未清空，计失败")
        else:
            log("send 失败: %s" % v)

        time.sleep(5)
        nav(kw_url)
        time.sleep(8)

    log("======== 批量结束: 共送达 %d 份, 轮次 %d, 用时 %.1f 分钟 ========" % (sent, rounds, (time.time() - start_time) / 60.0))

if __name__ == "__main__":
    main()
