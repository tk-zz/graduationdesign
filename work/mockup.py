# -*- coding: utf-8 -*-
"""生成 4 屏界面示意 HTML，供 headless Edge 截图。"""
import math, random, os

W, H = 1440, 900

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
     background:#E9EDF4;color:#1A2233;-webkit-font-smoothing:antialiased}
.wrap{padding:28px 40px}
.cap{font-size:15px;color:#5B6779;margin:0 0 10px 2px;font-weight:600;letter-spacing:.5px}
.cap b{color:#1A2233}
.app{width:1440px;height:900px;display:flex;background:#F4F6FA;overflow:hidden;
     border-radius:12px;box-shadow:0 6px 30px rgba(15,23,42,.10);position:relative}
/* sidebar */
.side{width:196px;background:#101828;color:#C7D0E0;display:flex;flex-direction:column;padding:20px 14px;flex:0 0 196px}
.logo{display:flex;align-items:center;gap:9px;padding:2px 6px 20px}
.logo .mark{width:28px;height:28px;border-radius:8px;background:linear-gradient(135deg,#4F7DF3,#7C5CF0);
  display:flex;align-items:center;justify-content:center;color:#fff;font-size:15px;font-weight:700}
.logo .nm{font-size:16px;font-weight:700;color:#fff;letter-spacing:1px}
.logo .sub{font-size:10px;color:#7A879E;letter-spacing:.6px;margin-top:2px}
.nav{display:flex;flex-direction:column;gap:3px;margin-top:6px}
.nav a{display:flex;align-items:center;gap:9px;padding:9px 10px;border-radius:8px;font-size:13px;color:#AEBACD;text-decoration:none}
.nav a.on{background:#22304A;color:#fff;font-weight:600}
.nav a .ic{width:16px;text-align:center;opacity:.85;font-size:13px}
.side .foot{margin-top:auto;font-size:11px;color:#5D6B82;line-height:1.6;padding:10px}
/* main */
.main{flex:1;padding:16px 20px 14px;display:flex;flex-direction:column;overflow:hidden}
.top{height:44px;display:flex;align-items:center;justify-content:space-between;flex:0 0 44px}
.h1{font-size:19px;font-weight:700;letter-spacing:.3px}
.h1 span{font-size:12px;color:#7A879C;font-weight:400;margin-left:10px;letter-spacing:0}
.top .r{display:flex;align-items:center;gap:8px;font-size:12px;color:#6B7789}
.ava{width:26px;height:26px;border-radius:50%;background:#DCE4F5;color:#3B5BDB;display:flex;
     align-items:center;justify-content:center;font-size:11px;font-weight:700}
.card{background:#fff;border:1px solid #E6EAF2;border-radius:10px}
.chip{display:inline-flex;align-items:center;gap:4px;padding:3px 9px;border-radius:999px;font-size:11px;
      background:#F1F4F9;color:#5B6779;border:1px solid #E6EAF2}
.chip.on{background:#EDF2FE;color:#2F4BC7;border-color:#C9D8FB;font-weight:600}
.mono{font-variant-numeric:tabular-nums;font-feature-settings:"tnum"}
.badge{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:600}
.b-rise{background:#E7F6EC;color:#0E7A3E}
.b-burst{background:#FFF0E6;color:#C2410C}
.b-lurk{background:#EEF1F6;color:#5B6779}
.b-long{background:#F0EDFB;color:#6D4AC0}
.b-down{background:#FDECEC;color:#B91C1C}
.muted{color:#7A879C}
.tiny{font-size:11px}
.sec{font-size:12px;font-weight:700;color:#404B5E;letter-spacing:.4px;margin-bottom:8px;display:flex;
     align-items:center;justify-content:space-between}
.sec i{display:inline-block;width:3px;height:11px;border-radius:2px;background:#4F7DF3;margin-right:6px;vertical-align:-1px;font-style:normal}
table{border-collapse:collapse;width:100%}
th{font-size:11px;color:#8794A8;font-weight:600;text-align:left;padding:6px 8px;border-bottom:1px solid #EDF0F6;white-space:nowrap}
td{font-size:12px;padding:5px 8px;border-bottom:1px solid #F2F4F9;color:#2A3446}
tr:last-child td{border-bottom:none}
.btn{padding:6px 12px;border-radius:7px;font-size:12px;font-weight:600;background:#2F4BC7;color:#fff;border:none}
.btn.ghost{background:#fff;color:#2F4BC7;border:1px solid #C9D8FB}
.bar{height:5px;border-radius:3px;background:#EDF0F6;overflow:hidden}
.bar i{display:block;height:100%;border-radius:3px;background:#4F7DF3}
"""

# ---------------- helpers ----------------
def spark_pts(vals, w, h, pad=2):
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    n = len(vals)
    pts = []
    for i, v in enumerate(vals):
        x = pad + (w - 2 * pad) * i / (n - 1)
        y = h - pad - (h - 2 * pad) * (v - lo) / rng
        pts.append((x, y))
    return pts

def spark(vals, w=150, h=40, color="#4F7DF3", fill=True, dash=False, sw=2):
    pts = spark_pts(vals, w, h)
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = ""
    if fill:
        area = (f'<polygon points="{d} {w-2:.1f},{h-2:.1f} 2,{h-2:.1f}" fill="{color}" opacity=".10"/>')
    line = f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"'
    if dash:
        line += ' stroke-dasharray="5,4"'
    line += "/>"
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="display:block">{area}{line}</svg>'

def gen(n, start, end, wobble=0.08, seed=1, expo=1.0):
    r = random.Random(seed)
    out = []
    for i in range(n):
        t = i / (n - 1)
        v = start + (end - start) * (t ** expo)
        v *= 1 + r.uniform(-wobble, wobble)
        out.append(round(v, 2))
    return out

def big_chart(vals, w, h, color="#2F4BC7", now_idx=None, pred=None, label=""):
    pad_l, pad_b, pad_t = 42, 26, 14
    cw, ch = w - pad_l - 14, h - pad_b - pad_t
    lo, hi = 0, max(vals) * 1.15
    def xy(i, v, vmax=None):
        vmax = vmax or hi
        x = pad_l + cw * i / (len(vals) - 1 + (len(pred) if pred else 0))
        y = pad_t + ch - ch * v / vmax
        return x, y

    g = []
    # grid
    for k in range(5):
        y = pad_t + ch * k / 4
        val = hi * (1 - k / 4)
        g.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+cw:.1f}" y2="{y:.1f}" stroke="#EDF0F6" stroke-width="1"/>')
        g.append(f'<text x="{pad_l-8}" y="{y+3.5:.1f}" font-size="10" fill="#9AA6B8" text-anchor="end">{val:.0f}</text>')

    pts = [xy(i, v) for i, v in enumerate(vals)]
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f'<polygon points="{d} {pts[-1][0]:.1f},{pad_t+ch:.1f} {pts[0][0]:.1f},{pad_t+ch:.1f}" fill="url(#g1)"/>'
    g.append(area)
    g.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>')
    # last point
    g.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3.6" fill="#fff" stroke="{color}" stroke-width="2"/>')

    if pred:
        offset = len(vals) - 1
        pp = [(pts[-1][0], pts[-1][1])]
        for j, v in enumerate(pred):
            x = pts[-1][0] + (cw / (len(vals) - 1 + len(pred))) * (j + 1)
            y = pad_t + ch - ch * v / hi
            pp.append((x, y))
        dd = " ".join(f"{x:.1f},{y:.1f}" for x, y in pp)
        g.append(f'<polyline points="{dd}" fill="none" stroke="#9B7BF0" stroke-width="2" stroke-dasharray="6,4"/>')

    if now_idx is not None:
        x = pts[now_idx][0]
        g.append(f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t+ch}" stroke="#C9D2E3" stroke-dasharray="4,4"/>')
        g.append(f'<text x="{x:.1f}" y="{pad_t+12}" font-size="10" fill="#7A879C" text-anchor="middle">now</text>')

    # x labels
    for i, lab in enumerate(["-48h", "-36h", "-24h", "-12h", "现在"]):
        x = pad_l + cw * i / 4
        g.append(f'<text x="{x:.1f}" y="{h-8}" font-size="10" fill="#9AA6B8" text-anchor="middle">{lab}</text>')

    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity=".22"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            + "".join(g) + "</svg>")

def dual_chart(demand, supply, w, h):
    pad_l, pad_b, pad_t = 42, 24, 12
    cw, ch = w - pad_l - 12, h - pad_b - pad_t
    dmax, smax = max(demand) * 1.1, max(supply) * 1.5
    def poly(vals, vmax, color, dash=False):
        pts = []
        for i, v in enumerate(vals):
            x = pad_l + cw * i / (len(vals) - 1)
            y = pad_t + ch - ch * v / vmax
            pts.append((x, y))
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        extra = ' stroke-dasharray="5,4"' if dash else ""
        return f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="2"{extra} stroke-linejoin="round"/>'
    g = []
    for k in range(4):
        y = pad_t + ch * k / 3
        g.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l+cw:.1f}" y2="{y:.1f}" stroke="#EDF0F6"/>')
    # gap shading between curves
    dp = []
    sp = []
    for i in range(len(demand)):
        x = pad_l + cw * i / (len(demand) - 1)
        dp.append((x, pad_t + ch - ch * demand[i] / dmax))
        sp.append((x, pad_t + ch - ch * supply[i] / smax))
    gap = " ".join(f"{x:.1f},{y:.1f}" for x, y in dp) + " " + " ".join(
        f"{x:.1f},{y:.1f}" for x, y in reversed(sp))
    g.append(f'<polygon points="{gap}" fill="#4F7DF3" opacity=".07"/>')
    g.append(poly(demand, dmax, "#2F4BC7"))
    g.append(poly(supply, smax, "#E8833A", dash=True))
    for i, lab in enumerate(["-24h", "-18h", "-12h", "-6h", "现在"]):
        x = pad_l + cw * i / 4
        g.append(f'<text x="{x:.1f}" y="{h-6}" font-size="10" fill="#9AA6B8" text-anchor="middle">{lab}</text>')
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">' + "".join(g) + "</svg>"

def radar(w=150, h=150):
    cx, cy, r = w / 2, h / 2, 54
    labels = ["领域", "形式", "量级", "风格", "时效"]
    vals = [0.92, 0.85, 0.70, 0.88, 0.95]
    g = []
    for k in (1, .66, .33):
        pts = []
        for i in range(5):
            a = -math.pi / 2 + 2 * math.pi * i / 5
            pts.append(f"{cx + r*k*math.cos(a):.1f},{cy + r*k*math.sin(a):.1f}")
        g.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="#E3E8F1"/>')
    pts = []
    for i, v in enumerate(vals):
        a = -math.pi / 2 + 2 * math.pi * i / 5
        pts.append(f"{cx + r*v*math.cos(a):.1f},{cy + r*v*math.sin(a):.1f}")
    g.append(f'<polygon points="{" ".join(pts)}" fill="#4F7DF3" fill-opacity=".22" stroke="#2F4BC7" stroke-width="2"/>')
    for i, lab in enumerate(labels):
        a = -math.pi / 2 + 2 * math.pi * i / 5
        g.append(f'<text x="{cx + (r+15)*math.cos(a):.1f}" y="{cy + (r+15)*math.sin(a)+3:.1f}" '
                 f'font-size="9.5" fill="#7A879C" text-anchor="middle">{lab}</text>')
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">' + "".join(g) + "</svg>"

def sidebar(active):
    items = [("◉", "热点雷达"), ("◈", "事件详情"), ("✦", "选题推荐"), ("▤", "评估看板"), ("◍", "账号管理")]
    lis = "".join(
        f'<a class="{"on" if t == active else ""}" href="#"><span class="ic">{i}</span>{t}</a>'
        for i, t in items)
    return f"""
<div class="side">
  <div class="logo"><div class="mark">潮</div>
    <div><div class="nm">潮汐</div><div class="sub">TIDE · 选题决策</div></div></div>
  <div class="nav">{lis}</div>
  <div class="foot">热点 × 账号 × 时机<br>v0.3 演示版 · 示例数据</div>
</div>"""

def topbar(title, sub):
    return f"""<div class="top"><div class="h1">{title}<span>{sub}</span></div>
    <div class="r"><span class="chip">数据更新 12:00</span>
    <span class="chip on">抖音 · 微博 · B站</span>
    <div class="ava">食</div><span>小城食记</span></div></div>"""

# ---------------- screen 1 ----------------
def screen1():
    ev = [
        dict(rank=1, t="AI 生成年画 / 赛博春联", tags=["抖音", "微博", "B站"], st=("上升期", "b-rise"),
             heat="68.2", g="+212%", boi="5.1", hue=1.0, n="180", seed=11, expo=1.5),
        dict(rank=2, t="冷空气南下 多地气温断崖式下跌", tags=["微博", "抖音"], st=("上升期", "b-rise"),
             heat="82.4", g="+147%", boi="3.7", hue=.9, n="320", seed=12, expo=1.2),
        dict(rank=3, t="大学生返乡行李收纳", tags=["抖音", "B站"], st=("潜伏期", "b-lurk"),
             heat="21.6", g="+38%", boi="4.2", hue=.55, n="46", seed=13, expo=1.8),
        dict(rank=4, t="某综艺名场面模仿挑战", tags=["抖音", "微博", "B站"], st=("爆发期", "b-burst"),
             heat="96.1", g="+31%", boi="0.8", hue=.3, n="4200", seed=14, expo=.6),
        dict(rank=5, t="菜市场文学：把日子写成诗", tags=["微博", "B站"], st=("长尾期", "b-long"),
             heat="34.9", g="-8%", boi="1.4", hue=.45, n="210", seed=15, expo=.5),
        dict(rank=6, t="春节档电影预售开启", tags=["微博", "抖音"], st=("潜伏期", "b-lurk"),
             heat="44.1", g="+52%", boi="3.3", hue=.6, n="92", seed=16, expo=1.6),
        dict(rank=7, t="跨年烟花 去哪儿看", tags=["抖音", "B站"], st=("爆发期", "b-burst"),
             heat="91.3", g="+18%", boi="0.6", hue=.32, n="3100", seed=17, expo=.7),
        dict(rank=8, t="南方小土豆 哈尔滨", tags=["微博"], st=("长尾期", "b-long"),
             heat="38.7", g="-12%", boi="1.2", hue=.4, n="160", seed=18, expo=.4),
    ]
    rows = []
    for e in ev:
        vals = gen(24, 8, 60 * e["hue"] + 8, .10, e["seed"], e["expo"])
        boi_color = "#0E7A3E" if float(e["boi"]) >= 3 else ("#B45309" if float(e["boi"]) >= 1.2 else "#B91C1C")
        rows.append(f"""
<div class="card" style="display:flex;align-items:center;gap:16px;padding:10px 16px">
  <div style="font-size:15px;font-weight:800;color:#C3CBDA;width:18px;text-align:center">{e['rank']}</div>
  <div style="flex:1;min-width:0">
    <div style="display:flex;align-items:center;gap:8px">
      <span style="font-size:14.5px;font-weight:600">{e['t']}</span>
      <span class="badge {e['st'][1]}">{e['st'][0]}</span>
    </div>
    <div style="display:flex;gap:5px;margin-top:6px">
      {''.join(f'<span class="chip">{x}</span>' for x in e['tags'])}
      <span class="tiny muted" style="margin-left:6px">热度 {e['heat']} · 24h {e['g']} · 新增作品 {e['n']}/24h</span>
    </div>
  </div>
  <div style="text-align:center">{spark(vals, 132, 38)}<div class="tiny muted" style="margin-top:2px">48h 热度</div></div>
  <div style="width:76px;text-align:center;padding-left:10px;border-left:1px solid #EEF1F7">
    <div class="mono" style="font-size:19px;font-weight:800;color:{boi_color}">{e['boi']}</div>
    <div class="tiny muted">机会指数</div>
  </div>
  <div><button class="btn ghost">查看</button></div>
</div>""")

    return f"""
<div class="wrap"><div class="cap"><b>屏 1</b>　热点雷达（首页）—— 一屏看完全网热点，但每一行都带"阶段 + 机会"判断</div>
<div class="app">{sidebar('热点雷达')}<div class="main">
{topbar('热点雷达', '跨平台事件聚合 · 每 30 分钟更新')}
<div style="display:flex;gap:8px;margin:10px 0 12px">
  <span class="chip on">全部平台</span><span class="chip">抖音</span><span class="chip">微博</span>
  <span class="chip">B站</span><span class="chip">快手</span>
  <span style="width:14px"></span>
  <span class="chip on">全部领域</span><span class="chip">美食</span><span class="chip">生活</span>
  <span class="chip">数码</span><span class="chip">剧情</span>
  <span style="margin-left:auto" class="chip">按机会指数排序 ▾</span>
</div>
<div style="display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px;flex:none;align-items:start">
  <div style="display:flex;flex-direction:column;gap:9px;min-height:0">
    <div class="sec"><span><i></i>今日事件 · 已聚合成 128 个（原始条目 2,941）</span>
      <span class="tiny muted">去重率 95.6%</span></div>
    {''.join(rows)}
  </div>
  <div style="display:flex;flex-direction:column;gap:12px">
    <div class="card" style="padding:14px">
      <div class="sec"><span><i></i>生命周期分布</span></div>
      {''.join(f'''<div style="display:flex;align-items:center;gap:8px;margin-bottom:9px">
        <span style="width:42px;font-size:11.5px;color:#5B6779">{n}</span>
        <div class="bar" style="flex:1"><i style="width:{w}%;background:{c}"></i></div>
        <span class="mono tiny" style="width:26px;text-align:right;color:#7A879C">{v}</span></div>'''
       for n, w, v, c in [("潜伏", 18, 23, "#9AA6B8"), ("上升", 46, 59, "#34A853"),
                          ("爆发", 21, 27, "#E8833A"), ("衰退", 9, 12, "#DC5B5B"), ("长尾", 6, 7, "#8B6FD4")])}
    </div>
    <div class="card" style="padding:14px;flex:1">
      <div class="sec"><span><i></i>今日最该埋伏的 3 个</span></div>
      <div class="tiny muted" style="margin-bottom:10px">规则：上升期或潜伏期 且 机会指数 &gt; 3 且 头部集中度 &lt; 0.35</div>
      {''.join(f'''<div style="padding:9px 0;border-bottom:1px dashed #EDF0F6">
        <div style="font-size:12.5px;font-weight:600;line-height:1.4">{t}</div>
        <div class="tiny muted" style="margin-top:3px">{sub}</div></div>'''
       for t, sub in [("AI 生成年画 / 赛博春联", "机会 5.1 · 供给仅 180 条/24h"),
                      ("大学生返乡行李收纳", "机会 4.2 · 处于潜伏，尚未起量"),
                      ("冷空气 × 本地热汤", "机会 3.7 · 头部集中度 0.18")])}
      <div class="tiny muted" style="margin-top:10px;line-height:1.6">
        这三条在热榜上排第 3、第 11、第 2——<br>但按"能不能做"排序，它们是第 1。</div>
      <div style="padding-top:14px;border-top:1px dashed #EEF1F7;margin-top:18px">
        <div class="sec" style="margin-bottom:8px"><span><i></i>采集健康度</span><span class="tiny muted">近 1 小时</span></div>
        <div style="display:flex;align-items:center;gap:7px;padding:4px 0" class="tiny"><span style="width:6px;height:6px;border-radius:50%;background:#34A853;flex:0 0 6px"></span><span style="width:52px">微博</span><span class="muted" style="flex:1">正常 · 12:00</span><span class="mono muted">0.4s</span></div><div style="display:flex;align-items:center;gap:7px;padding:4px 0" class="tiny"><span style="width:6px;height:6px;border-radius:50%;background:#E8833A;flex:0 0 6px"></span><span style="width:52px">抖音</span><span class="muted" style="flex:1">限流重试 2 次</span><span class="mono muted">3.1s</span></div><div style="display:flex;align-items:center;gap:7px;padding:4px 0" class="tiny"><span style="width:6px;height:6px;border-radius:50%;background:#34A853;flex:0 0 6px"></span><span style="width:52px">B站</span><span class="muted" style="flex:1">正常 · 12:00</span><span class="mono muted">0.9s</span></div><div style="display:flex;align-items:center;gap:7px;padding:4px 0" class="tiny"><span style="width:6px;height:6px;border-radius:50%;background:#C3CBDA;flex:0 0 6px"></span><span style="width:52px">快手</span><span class="muted" style="flex:1">未启用</span><span class="mono muted">—</span></div>
        <div class="tiny muted" style="margin-top:8px;line-height:1.55">单平台失败不影响其它平台；每次抓取留原始快照，可回放。</div>
      </div>
    </div>
  </div>
</div>
<div class="tiny muted" style="margin-top:8px">示例数据，仅作界面示意</div>
</div></div></div>"""

# ---------------- screen 2 ----------------
def screen2():
    vals = gen(30, 12, 82, .05, 21, 1.7)
    pred = gen(8, 84, 100, .04, 22, .6)
    demand = gen(24, 10, 78, .07, 31, 1.3)
    supply = gen(24, 12, 38, .10, 32, 1.0)
    arts = [
        ("零下 8 度，我在哈尔滨喝了 7 碗汤", "东北一家人", "8.2w", "126.4w", "5h", "38.2%"),
        ("寒潮来了，外卖小哥的一天", "城市切片", "2.1w", "88.7w", "3h", "41.6%"),
        ("气温断崖下跌，这 3 件衣服别穿了", "穿搭小七", "15.6w", "64.2w", "6h", "35.1%"),
        ("南方人第一次见零下 20 度", "南北方差异", "43.9w", "52.8w", "9h", "33.7%"),
        ("降温了，火锅店老板笑疯了", "街角观察", "6.4w", "47.3w", "7h", "36.9%"),
    ]
    trs = "".join(f"""<tr><td style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{a}</td>
      <td>{b}</td><td class="mono">{c}</td><td class="mono" style="font-weight:600">{d}</td>
      <td class="mono muted">{e}</td><td class="mono">{f}</td></tr>""" for a, b, c, d, e, f in arts)

    metrics = [("当前热度", "82.4", "全平台第 3", "#1A2233"),
               ("24h 增速", "+147%", "同类均值 +34%", "#0E7A3E"),
               ("加速度", "+0.31", "仍在加快", "#0E7A3E"),
               ("供给侧新增", "320 条", "24h 内，含 6 个头部", "#1A2233"),
               ("头部集中度", "0.18", "低·无垄断", "#0E7A3E"),
               ("机会指数 BOI", "3.7", "需求 / 供给", "#0E7A3E")]

    return f"""
<div class="wrap"><div class="cap"><b>屏 2</b>　事件详情 —— "什么时候做"的判断依据：热度曲线 + 供需缺口 + 头部集中度</div>
<div class="app">{sidebar('事件详情')}<div class="main">
{topbar('冷空气南下 多地气温断崖式下跌', '｜抖音 · 微博 · B站 ｜首次出现 12-05 09:12')}
<div style="display:flex;gap:8px;margin:10px 0 12px;align-items:center">
  <span class="badge b-rise">● 上升期 · 第 2 天</span>
  <span class="chip">事件 ID ev_2041</span>
  <span class="chip">已合并 3 平台 47 个话题标签</span>
  <span class="chip">生命周期预测：预计 36h 后进入爆发期</span>
</div>
<div style="display:grid;grid-template-columns:1fr 340px;gap:14px">
  <div style="display:flex;flex-direction:column;gap:12px">
    <div class="card" style="padding:14px 16px 6px">
      <div class="sec"><span><i></i>热度曲线（每小时）</span>
        <span class="tiny"><span style="color:#2F4BC7">━ 实际</span>　
        <span style="color:#9B7BF0">┄ 预测 12h</span></span></div>
      {big_chart(vals, 700, 228, now_idx=len(vals)-1, pred=pred)}
    </div>
    <div class="card" style="padding:14px 16px 6px">
      <div class="sec"><span><i></i>需求 vs 供给（归一化后）</span>
        <span class="tiny"><span style="color:#2F4BC7">━ 需求</span>　
        <span style="color:#E8833A">┄ 供给</span>　阴影＝缺口</span></div>
      {dual_chart(demand, supply, 700, 164)}
      <div class="tiny muted" style="padding:0 0 8px">需求涨了 6.8 倍，供给只涨了 2.1 倍 → 缺口扩大，此刻入场仍有位置</div>
    </div>
  </div>
  <div style="display:flex;flex-direction:column;gap:12px">
    <div class="card" style="padding:14px">
      <div class="sec"><span><i></i>关键指标</span></div>
      {''.join(f'''<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px dashed #F0F3F8">
        <span class="tiny" style="color:#5B6779">{k}</span>
        <span><span class="mono" style="font-size:15px;font-weight:700;color:{c}">{v}</span>
        <span class="tiny muted" style="margin-left:6px">{s}</span></span></div>''' for k, v, s, c in metrics)}
    </div>
    <div class="card" style="padding:14px;flex:1">
      <div class="sec"><span><i></i>阶段时间轴</span></div>
      <div style="display:flex;align-items:center;gap:0;margin:14px 0 6px">
        <div style="flex:1;height:6px;border-radius:3px;background:#9AA6B8"></div>
        <div style="flex:2;height:6px;border-radius:3px;background:#34A853;box-shadow:0 0 0 3px rgba(52,168,83,.15)"></div>
        <div style="flex:1.2;height:6px;border-radius:3px;background:#EDF0F6"></div>
        <div style="flex:1.5;height:6px;border-radius:3px;background:#EDF0F6"></div>
      </div>
      <div style="display:flex;font-size:10.5px;color:#8794A8">
        <span style="flex:1">潜伏</span><span style="flex:2;color:#0E7A3E;font-weight:700">上升 ← 当前</span>
        <span style="flex:1.2">爆发</span><span style="flex:1.5">衰退 / 长尾</span>
      </div>
      <div class="tiny" style="margin-top:16px;line-height:1.7;color:#404B5E">
        <b>系统判断：</b>处于上升期第 2 天，需求增速（+147%）显著高于供给增速（+61%），
        头部集中度仅 0.18，说明尚未被大号垄断。<br>
        <b>建议：</b>窗口期约 24–36 小时，优先出 1 条，不建议做系列。
      </div>
    </div>
  </div>
</div>
<div class="card" style="padding:12px 16px;margin-top:12px">
  <div class="sec"><span><i></i>供给侧：该事件下近期高表现作品（用于判断"生产难度"与"切入角度"）</span>
    <span class="tiny muted">共 320 条 · 展示 top5</span></div>
  <table><thead><tr><th>作品</th><th>账号</th><th>粉丝</th><th>播放</th><th>发布</th><th>完播率</th></tr></thead>
  <tbody>{trs}</tbody></table>
</div>
</div></div></div>"""

# ---------------- screen 3 ----------------
def screen3():
    recs = [
        ("冷空气 × 一碗热汤", "冷空气南下 多地气温断崖式下跌", 92, "3.7", ("上升期", "b-rise"),
         [("热度", 88, "#2F4BC7"), ("匹配度", 94, "#34A853"), ("新颖度", 86, "#8B6FD4"),
          ("竞争度", 22, "#34A853"), ("风险", 8, "#34A853"), ("时效", 95, "#34A853")]),
        ("菜市场文学 × 探店", "菜市场文学：把日子写成诗", 86, "1.4", ("长尾期", "b-long"),
         [("热度", 61, "#2F4BC7"), ("匹配度", 90, "#34A853"), ("新颖度", 93, "#8B6FD4"),
          ("竞争度", 12, "#34A853"), ("风险", 5, "#34A853"), ("时效", 70, "#E8833A")]),
        ("赛博春联 × 年夜饭", "AI 生成年画 / 赛博春联", 74, "5.1", ("上升期", "b-rise"),
         [("热度", 79, "#2F4BC7"), ("匹配度", 63, "#E8833A"), ("新颖度", 96, "#8B6FD4"),
          ("竞争度", 18, "#34A853"), ("风险", 26, "#E8833A"), ("时效", 91, "#34A853")]),
        ("跨年烟花 × 深夜食堂", "跨年烟花 去哪儿看", 71, "0.6", ("爆发期", "b-burst"),
         [("热度", 95, "#2F4BC7"), ("匹配度", 68, "#E8833A"), ("新颖度", 74, "#8B6FD4"),
          ("竞争度", 78, "#B91C1C"), ("风险", 12, "#34A853"), ("时效", 30, "#B91C1C")]),
    ]
    reasons = [
        "可做、能火、有位置：降温是全民话题，本账号 3 条同类作品均播 12 万+，头部集中度仅 0.18。",
        "低竞争长尾：热度不高但竞争度只有 12，适合养号，不适合冲量。",
        "热度最高但抢不过：匹配度 68、竞争度 78，三条里唯一建议放弃的一条 —— 这也是系统敢说「不」的证据。",
        "窗口已过：爆发期第 3 天，头部已被 2 个大号占位，建议只做二次剪辑不做原创。",
    ]
    cards = []
    for i, (t, src, sc, boi, st, parts) in enumerate(recs):
        bars = "".join(f"""<div style="display:flex;align-items:center;gap:6px">
          <span class="tiny muted" style="width:38px">{k}</span>
          <div class="bar" style="flex:1"><i style="width:{v}%;background:{c}"></i></div>
          <span class="mono tiny muted" style="width:22px;text-align:right">{v}</span></div>""" for k, v, c in parts)
        cards.append(f"""
<div class="card" style="padding:13px 15px;{'border-color:#C9D8FB;box-shadow:0 2px 12px rgba(79,125,243,.10)' if i==0 else ''}">
  <div style="display:flex;gap:13px;align-items:flex-start">
    <div style="width:52px;text-align:center;flex:0 0 52px">
      <div class="mono" style="font-size:23px;font-weight:800;color:{'#2F4BC7' if i==0 else '#5B6779'};line-height:1">{sc}</div>
      <div class="tiny muted" style="margin-top:2px">匹配分</div></div>
    <div style="flex:1;min-width:0">
      <div style="display:flex;align-items:center;gap:8px">
        <span style="font-size:14.5px;font-weight:650">{t}</span>
        <span class="badge {st[1]}">{st[0]}</span>
        <span class="chip">机会 {boi}</span>
      </div>
      <div class="tiny muted" style="margin:5px 0 7px">↳ 基于事件：{src}</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 22px;margin-top:2px">{bars}</div>
      <div class="tiny" style="margin-top:8px;line-height:1.55;color:#5B6779;border-top:1px dashed #EEF1F7;padding-top:7px">
        <b style="color:#2F4BC7">推荐理由</b>　{reasons[i]}</div>
    </div>
    <div style="display:flex;flex-direction:column;gap:5px;flex:0 0 84px;align-items:stretch">
      <button class="btn" style="padding:5px 8px">生成选题</button>
      <button class="btn ghost" style="padding:4px 8px;font-weight:500">收藏</button></div>
  </div>
</div>""")

    return f"""
<div class="wrap"><div class="cap"><b>屏 3</b>　选题推荐 —— 同样的热点，对不同账号给不同答案；分数可拆解、可解释</div>
<div class="app">{sidebar('选题推荐')}<div class="main">
{topbar('选题推荐', '按当前账号画像重排 · 12:00 刷新')}
<div style="display:grid;grid-template-columns:286px minmax(0,1fr);gap:14px;margin-top:12px;flex:1;min-height:0">
  <div style="display:flex;flex-direction:column;gap:12px">
    <div class="card" style="padding:14px">
      <div class="sec"><span><i></i>当前账号画像</span><span class="tiny muted">编辑</span></div>
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">
        <div style="width:38px;height:38px;border-radius:10px;background:#EDF2FE;color:#2F4BC7;
             display:flex;align-items:center;justify-content:center;font-weight:800">食</div>
        <div><div style="font-size:13.5px;font-weight:700">小城食记</div>
        <div class="tiny muted">美食探店 · 12.8 万粉 · 竖屏 60–90s</div></div></div>
      <div style="display:flex;justify-content:center">{radar()}</div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:center;margin-top:2px">
        <span class="chip">本地生活</span><span class="chip">烟火气</span><span class="chip">实拍</span></div>
      <div class="tiny muted" style="margin-top:11px;padding-top:10px;border-top:1px dashed #EEF1F7;line-height:1.6">
        画像来源：手动填写 + 粘贴 30 条历史标题自动抽取<br>
        <span style="color:#34A853">未接入任何平台账号数据</span></div>
    </div>
    <div class="card" style="padding:14px;flex:1;display:flex;flex-direction:column">
      <div class="sec"><span><i></i>近 30 天表现</span></div>
      {''.join(f'''<div style="display:flex;justify-content:space-between;padding:6px 0" class="tiny">
        <span class="muted">{k}</span><span class="mono" style="font-weight:700">{v}</span></div>'''
       for k, v in [("作品数", "18"), ("均播", "8.2 万"), ("最高播放", "63.1 万"),
                    ("爆款率（>10w）", "12%"), ("主投时段", "18:00–21:00")])}
      <div style="margin-top:auto;padding-top:9px;border-top:1px dashed #EEF1F7">
        <div class="tiny muted" style="margin-bottom:5px">近 7 天播放（万）</div>
        <div style="display:flex;align-items:flex-end;gap:6px;height:40px">{''.join(f'<div style="flex:1;background:#DCE4F7;border-radius:3px 3px 0 0;height:{h}%"></div>' for h in [38, 52, 33, 45, 62, 41, 48])}</div>
        <div class="tiny muted" style="display:flex;justify-content:space-between;margin-top:5px">
          <span>12-01</span><span>12-06 今天</span></div>
      </div>
    </div>
    <div class="card" style="padding:12px 14px">
      <div class="sec" style="margin-bottom:9px"><span><i></i>换个账号，答案就变</span></div>
      <div style="display:flex;gap:9px;align-items:flex-start;margin-bottom:10px">
        <span class="badge b-rise" style="flex:0 0 44px;text-align:center">数码</span>
        <div><div style="font-size:12.5px;font-weight:600;line-height:1.45">赛博春联 × 相机拍年味</div>
        <div class="tiny muted" style="margin-top:2px">同一事件，切入角度完全不同</div></div></div>
      <div style="display:flex;gap:9px;align-items:flex-start">
        <span class="badge" style="flex:0 0 44px;text-align:center;background:#F3EEFB;color:#6B4FB0">剧情</span>
        <div><div style="font-size:12.5px;font-weight:600;line-height:1.45">综艺名场面 × 返乡版</div>
        <div class="tiny muted" style="margin-top:2px">美食号会把它过滤掉</div></div></div>
    </div>
  </div>
  <div style="display:flex;flex-direction:column;gap:10px;min-height:0">
    <div class="sec"><span><i></i>为你排出的 4 个选题（从 128 个事件中召回 41 个，排序后取 top4）</span>
      <span class="tiny muted">权重 热度2 · 匹配3.5 · 新颖2 · 竞争−1.5 · 风险−1</span></div>
    {''.join(cards)}
    <div class="card" style="padding:11px 15px;background:#FAFBFD;border-style:dashed">
      <div class="tiny muted" style="line-height:1.7">
        <b style="color:#B91C1C">已过滤：</b>某综艺名场面模仿挑战（领域不匹配 0.21、竞争度 0.94、头部垄断 0.62）　
        <b style="color:#7A879C">｜</b>　大学生返乡行李收纳（形式不匹配：需剧情演绎，账号为实拍）</div>
    </div>
  </div>
</div>
</div></div></div>"""

# ---------------- screen 4 ----------------
def screen4():
    shots = [("1", "温度计特写 −8℃，手指划出白雾", "3s", "今天零下八度"),
             ("2", "推门进店，热汤翻滚的大锅占满画面", "4s", "我跑了六家店"),
             ("3", "老板盛汤、撒葱花的手部特写", "5s", "只为找一碗最烫的"),
             ("4", "客人第一口的表情 + 汤汁挂壁", "6s", "这一口，值了"),
             ("5", "菜单与价格牌，镜头轻推", "4s", "人均 18 块"),
             ("6", "出店，街景与呼出的白气，边走边说", "8s", "地址放评论区")]
    trs = "".join(f"""<tr><td class="mono" style="width:34px;color:#8794A8">{a}</td>
      <td>{b}</td><td class="mono muted" style="width:46px">{c}</td>
      <td style="width:150px;color:#5B6779">{d}</td></tr>""" for a, b, c, d in shots)

    return f"""
<div class="wrap"><div class="cap"><b>屏 4</b>　选题详情 —— 大模型的产出不是一段文案，而是"标题 + 角度 + 钩子 + 分镜 + 证据"</div>
<div class="app">{sidebar('选题推荐')}<div class="main">
{topbar('冷空气 × 一碗热汤', '｜生成于 12:04 ｜模型 deepseek-chat ｜耗时 3.2s')}
<div style="display:grid;grid-template-columns:1fr 320px;gap:14px;margin-top:12px">
  <div style="display:flex;flex-direction:column;gap:12px">
    <div class="card" style="padding:14px 16px">
      <div class="sec"><span><i></i>标题候选（3 选 1，均由证据支撑）</span>
        <span class="tiny muted">可编辑</span></div>
      {''.join(f'''<div style="display:flex;align-items:center;gap:9px;padding:8px 10px;border-radius:8px;
        {'background:#F5F8FF;border:1px solid #D7E2FB' if i==0 else 'border:1px solid transparent'}">
        <span style="width:13px;height:13px;border-radius:50%;border:2px solid {'#2F4BC7' if i==0 else '#CBD3E1'};
              display:inline-block;{'background:#2F4BC7;box-shadow:inset 0 0 0 2px #fff' if i==0 else ''}"></span>
        <span style="font-size:13.5px;{'font-weight:650' if i==0 else ''}">{t}</span></div>'''
       for i, t in enumerate(["零下 8 度，这座城市的人都在喝这碗汤",
                              "寒潮来了，我跑了 6 家店只为找一碗最烫的",
                              "天越冷，这碗汤越贵——老板说一天卖 400 碗"]))}
    </div>
    <div class="card" style="padding:14px 16px;display:grid;grid-template-columns:1fr 1fr;gap:16px">
      <div><div class="sec"><span><i></i>切入角度</span></div>
        <div style="font-size:12.5px;line-height:1.75;color:#2A3446">用"全民降温"这个公共话题做入口，
        切到"本地一碗热汤"这个极具体的对象。冷暖对比 + 价格反差（越冷越贵 / 人均 18）构成叙事张力，
        不需要出镜也能讲完。</div></div>
      <div><div class="sec"><span><i></i>前 3 秒钩子</span></div>
        <div style="font-size:12.5px;line-height:1.75;color:#2A3446">温度计 −8℃ 特写（0.0–1.2s）→ 手指划出白雾（1.2–2.0s）→
        硬切翻滚的汤锅，声音先入（2.0–3.0s）。<span class="muted">依据：该事件下高完播作品前 3 秒平均 2 次硬切。</span></div></div>
    </div>
    <div class="card" style="padding:12px 16px">
      <div class="sec"><span><i></i>分镜大纲（6 镜 / 约 30s）</span>
        <span class="tiny muted">可直接导出为拍摄清单</span></div>
      <table><thead><tr><th>#</th><th>画面</th><th>时长</th><th>字幕 / 口播</th></tr></thead><tbody>{trs}</tbody></table>
    </div>
    <div class="card" style="padding:12px 16px;display:flex;gap:0;align-items:center">
      {''.join(f"""<div style="flex:1;padding:0 14px;{'border-left:1px solid #EEF1F7' if i else ''}">
        <div class="tiny muted">{k}</div><div style="font-size:12.5px;font-weight:600;margin-top:3px">{v}</div></div>"""
        for i, (k, v) in enumerate([("最佳发布", "18:00–20:00"), ("建议时长", "28–35s"),
                                    ("封面上限", "5 字 / 2 行"), ("话题词", "#冷空气 #本地美食 #探店")]))}
    </div>
    <div class="card" style="padding:13px 16px">
      <div class="sec" style="margin-bottom:10px"><span><i></i>生成链路（每一步都可复现）</span><span class="tiny muted">同样的输入，同样的输出</span></div>
      <div style="display:flex;align-items:flex-start;gap:10px"><div style="flex:1;display:flex;flex-direction:column;gap:3px"><div style="display:flex;align-items:center;gap:6px"><span style="width:16px;height:16px;border-radius:50%;background:#EDF2FE;color:#2F4BC7;font-size:10px;display:flex;align-items:center;justify-content:center;font-weight:700">1</span><span style="font-size:12px;font-weight:700">召回证据包</span></div><div class="tiny muted" style="line-height:1.45">事件热度/供需/3 条同题作品 · 3.1k tokens</div></div><div style="color:#C3CBDA;padding-top:2px">&#8594;</div><div style="flex:1;display:flex;flex-direction:column;gap:3px"><div style="display:flex;align-items:center;gap:6px"><span style="width:16px;height:16px;border-radius:50%;background:#EDF2FE;color:#2F4BC7;font-size:10px;display:flex;align-items:center;justify-content:center;font-weight:700">2</span><span style="font-size:12px;font-weight:700">注入账号画像</span></div><div class="tiny muted" style="line-height:1.45">美食探店 · 竖屏 · 18 点档 · 实拍</div></div><div style="color:#C3CBDA;padding-top:2px">&#8594;</div><div style="flex:1;display:flex;flex-direction:column;gap:3px"><div style="display:flex;align-items:center;gap:6px"><span style="width:16px;height:16px;border-radius:50%;background:#EDF2FE;color:#2F4BC7;font-size:10px;display:flex;align-items:center;justify-content:center;font-weight:700">3</span><span style="font-size:12px;font-weight:700">LLM 生成 3 候选</span></div><div class="tiny muted" style="line-height:1.45">deepseek-chat · 2.6s · 温度 0.4</div></div><div style="color:#C3CBDA;padding-top:2px">&#8594;</div><div style="flex:1;display:flex;flex-direction:column;gap:3px"><div style="display:flex;align-items:center;gap:6px"><span style="width:16px;height:16px;border-radius:50%;background:#EDF2FE;color:#2F4BC7;font-size:10px;display:flex;align-items:center;justify-content:center;font-weight:700">4</span><span style="font-size:12px;font-weight:700">规则校验 + 自评</span></div><div class="tiny muted" style="line-height:1.45">命中 2 条改写（绝对化用词 / 价格）</div></div><div style="color:#C3CBDA;padding-top:2px">&#8594;</div></div>
    </div>
  </div>
  <div style="display:flex;flex-direction:column;gap:12px">
    <div class="card" style="padding:14px">
      <div class="sec"><span><i></i>证据链（每条可点回原文）</span></div>
      {''.join(f'''<div style="padding:8px 0;border-bottom:1px dashed #F0F3F8">
        <div style="font-size:12px;font-weight:600">{h}</div>
        <div class="tiny muted" style="margin-top:2px">{s}</div></div>'''
       for h, s in [("微博热搜 #冷空气# 第 3 位", "12-05 10:20 · 在榜 6h"),
                    ("抖音话题「降温」播放 2.1 亿", "24h 增长 147%"),
                    ("同类探店视频均播 12.4 万", "样本 37 条 · 中位数")])}
      <div class="tiny" style="margin-top:9px;color:#0E7A3E">✓ 全部 3 条引用均通过事实校验（无编造实体）</div>
    </div>
    <div class="card" style="padding:14px">
      <div class="sec"><span><i></i>质量自评</span></div>
      {''.join(f'''<div style="display:flex;align-items:center;gap:7px;margin-bottom:7px">
        <span class="tiny muted" style="width:46px">{k}</span>
        <div class="bar" style="flex:1"><i style="width:{v}%;background:{c}"></i></div>
        <span class="mono tiny">{v}</span></div>''' for k, v, c in [
          ("相关性", 94, "#34A853"), ("新颖度", 86, "#8B6FD4"),
          ("可执行", 91, "#2F4BC7"), ("事实性", 96, "#34A853")])}
      <div class="tiny muted" style="margin-top:8px;line-height:1.6">评分模型与人工评分一致性 κ=0.71（n=200）</div>
    </div>
    <div class="card" style="padding:14px">
      <div class="sec"><span><i></i>风险提示</span></div>
      <div class="tiny" style="line-height:1.7;color:#B45309">⚠ 涉及食品卫生表述，避免"最干净""绝无添加"等绝对化用语；
      价格需实地核实。<span class="muted">（命中规则 R-07 / R-12）</span></div>
      <button class="btn" style="width:100%;margin-top:11px">采纳并导出拍摄清单</button>
      <div class="tiny muted" style="text-align:center;margin-top:6px">采纳记录将回流用于调权</div>
    </div>
    <div class="card" style="padding:13px 14px">
      <div class="sec" style="margin-bottom:9px"><span><i></i>重复投放检查</span></div>
      <div style="display:flex;align-items:baseline;gap:6px">
        <span class="mono" style="font-size:19px;font-weight:800;color:#34A853">0.42</span>
        <span class="tiny muted">与本账号近 30 天 18 条作品的最大标题相似度</span></div>
      <div class="tiny muted" style="margin-top:8px;line-height:1.55">低于阈值 0.60，不判定为重复选题。<br>相似度用句向量计算，与"查重"口径分开。</div>
    </div>
  </div>
</div>
</div></div></div>"""

HTML = ("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>" + CSS +
        "</style></head><body>" + screen1() + screen2() + screen3() + screen4() + "</body></html>")

os.makedirs("work/shot", exist_ok=True)
with open("work/shot/mockup.html", "w", encoding="utf-8") as f:
    f.write(HTML)
print("written", len(HTML))

# ---- solo screens for screenshots ----
SOLO_CSS = CSS + ".wrap{padding:0!important}.cap{display:none!important}body{background:#fff}"
for i, fn in enumerate([screen1, screen2, screen3, screen4], start=1):
    h = ("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>" + SOLO_CSS +
         "</style></head><body>" + fn() + "</body></html>")
    with open(f"work/shot/s{i}.html", "w", encoding="utf-8") as f:
        f.write(h)
print("solo written")
