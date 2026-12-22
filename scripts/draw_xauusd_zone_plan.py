# ruff: noqa: E501
"""Draw setups of the video's zone plan on real gold candles, the way the video does.

Usage: PYTHONPATH=src .venv/bin/python scripts/draw_xauusd_zone_plan.py OUT.html [check]
``check`` draws the first setups of 2014 without results (to check the drawing).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_zone_plan as S


def item(w: dict[str, Any], s: S.Setup, t: Any, show: bool) -> dict[str, Any]:
    c, k0 = w["c"], s.r.k_start
    x = int(np.searchsorted(c.i0, t.exit_min, side="right")) - 1
    a, b = max(0, k0 - 30), min(len(c), (max(x, s.k + 6) + 10) if show else s.k + 1)
    d = t.direction
    seg = slice(k0, s.k)
    low = float(c.low[seg].min() if d < 0 else c.h[seg].max())
    k_low = k0 + int(np.argmin(c.low[seg]) if d < 0 else np.argmax(c.h[seg]))
    return {
        "date": str(np.datetime64(int(c.wall[s.k]), "m").astype("datetime64[D]")), "d": d, "pnl": round(t.pnl, 2) if show else None, "why": t.reason if show else "",
        "start": s.r.start, "far": low, "edge": s.edge, "entry": t.entry, "stop": t.stop, "target": t.target,
        "ks": k0 - a, "kl": k_low - a, "kb": s.r.known - a, "e": s.k - a, "x": x - a,
        "t": [str(np.datetime64(int(q), "m"))[5:16].replace("T", " ") for q in c.wall[a:b]],
        "c": [[round(float(q), 2) for q in (c.o[i], c.h[i], c.low[i], c.c[i])] for i in range(a, b)],
    }  # fmt: skip


def main() -> None:
    out, check = Path(sys.argv[1]), len(sys.argv) > 2
    S.W = w = S.world(201401, 201412 if check else 202012)
    got = S.trades(w, S.MAIN, "c35")
    if check:
        pick, intro = (
            got[:6],
            "Setups as the rules draw them, up to the moment of entry. No results shown.",
        )
    else:
        rng = np.random.default_rng(7)
        short = [q for q in got if q[0].k - q[0].r.k_start < 120]
        pick = []
        for why in ("target", "stop"):
            some = [q for q in short if q[1].reason == why]
            pick += [some[i] for i in sorted(rng.choice(len(some), 2, replace=False))]
        wins = sum(t.pnl > 0 for _, t in got)
        intro = f"15-minute candles, New York time. Four trades picked at random: two winners and two losers. In the full test {wins} of {len(got)} trades made money."
    data = [item(w, s, t, not check) for s, t in pick]
    out.write_text(
        PAGE.replace("__INTRO__", intro).replace("__DATA__", json.dumps(data))
    )


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The video's 15-minute plan on real gold charts</title>
<style>
:root{--bg:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--grid:#e1e0d9;--up:#fcfcfb;--dn:#52514e;--good:#0ca30c;--bad:#d03b3b;--entry:#2a78d6;--half:#2a78d610;--zone:#2a78d638}
@media(prefers-color-scheme:dark){:root{--bg:#1a1a19;--ink:#fff;--ink2:#c3c2b7;--grid:#2c2c2a;--up:#1a1a19;--dn:#c3c2b7;--entry:#3987e5;--half:#3987e518;--zone:#3987e54d}}
body{margin:0 auto;padding:24px;max-width:1040px;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 2px}p{margin:0 0 8px;color:var(--ink2)}
svg{width:100%;height:auto;display:block}text{fill:var(--ink2);font:12px system-ui,sans-serif}.b{fill:var(--ink);font-weight:600}
#tip{position:fixed;display:none;pointer-events:none;background:var(--bg);color:var(--ink);border:1px solid var(--grid);padding:6px 8px;border-radius:6px;font-size:12px}
</style></head><body>
<h1>The video's 15-minute plan on real gold charts</h1>
<p>__INTRO__ Light shade: the half of the range where he waits. Darker shade: the zone he trades from. Hollow candles rose, filled candles fell.</p>
<div id="out"></div><div id="tip"></div>
<script>
const D=__DATA__,W=1000,H=430,L=10,R=118,T=24,B=26,tip=document.getElementById('tip');
D.forEach(d=>{
 const ps=d.c.flatMap(c=>[c[1],c[2]]).concat(d.target,d.stop),pad=(Math.max(...ps)-Math.min(...ps))*.07;
 const hi=Math.max(...ps)+pad,lo=Math.min(...ps)-pad,y=p=>T+(hi-p)/(hi-lo)*(H-T-B),w=(W-L-R)/d.c.length,x=i=>L+(i+.5)*w;
 const box=(a,b,f)=>`<rect x="${x(d.ks)}" y="${Math.min(y(a),y(b))}" width="${W-R-x(d.ks)}" height="${Math.abs(y(a)-y(b))}" fill="var(--${f})"/>`;
 let s=box(d.start,(d.start+d.far)/2,'half')+box(d.start,d.edge,'zone');
 const st=Math.max(8,Math.ceil(d.c.length/7));
 for(let i=0;i<d.c.length;i+=st)s+=`<line x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${H-B}" stroke="var(--grid)"/><text x="${x(i)}" y="${H-8}" text-anchor="${i?'middle':'start'}">${d.t[i]}</text>`;
 d.c.forEach((c,i)=>{const u=c[3]>=c[0],a=y(Math.max(c[0],c[3])),b=y(Math.min(c[0],c[3]));
  s+=`<line x1="${x(i)}" x2="${x(i)}" y1="${y(c[1])}" y2="${y(c[2])}" stroke="var(--dn)"/><rect x="${x(i)-w*.33}" y="${a}" width="${w*.66}" height="${Math.max(1,b-a)}" fill="var(--${u?'up':'dn'})" stroke="var(--dn)"/>`});
 const lv=[['stop',d.stop,'bad','Stop'],['entry',d.entry,'entry',d.d<0?'Sell':'Buy'],['target',d.target,'good','Target']].sort((a,b)=>b[1]-a[1]);
 let ly=lv.map(l=>y(l[1]));for(let i=1;i<3;i++)ly[i]=Math.max(ly[i],ly[i-1]+15);
 lv.forEach((l,i)=>{s+=`<line x1="${x(d.e)}" x2="${W-R}" y1="${y(l[1])}" y2="${y(l[1])}" stroke="var(--${l[2]})" stroke-width="2"/><line x1="${W-R}" x2="${W-R+10}" y1="${y(l[1])}" y2="${ly[i]}" stroke="var(--${l[2]})"/><text x="${W-R+14}" y="${ly[i]+4}">${l[3]} $${l[1].toFixed(2)}</text>`});
 const sell=d.d<0;[[d.ks,d.start,sell?1:-1,sell?'1 Real high':'1 Real low'],[d.kl,d.far,sell?-1:1,sell?'3 New low':'3 New high']].forEach(([i,p,up,t])=>{const q=y(p)-up*9;s+=`<circle cx="${x(i)}" cy="${q}" r="4" fill="var(--entry)" stroke="var(--bg)" stroke-width="2"/><text class="b" x="${Math.max(x(i),45)}" y="${q+(up>0?-8:18)}" text-anchor="middle">${t}</text>`});
 const bq=sell?d.c[d.kb][1]:d.c[d.kb][2],by=y(bq)+(sell?-9:9);if(d.kb!==d.kl||1)s+=`<circle cx="${x(d.kb)}" cy="${by}" r="4" fill="var(--entry)" stroke="var(--bg)" stroke-width="2"/><text class="b" x="${x(d.kb)+8}" y="${by+(sell?-4:12)}">2 Break</text>`;
 if(d.why){const xi=Math.min(d.x,d.c.length-1),p=d.why=='target'?d.target:d.why=='stop'?d.stop:d.c[xi][0];s+=`<circle cx="${x(xi)}" cy="${y(p)}" r="5" fill="var(--${d.pnl>0?'good':'bad'})" stroke="var(--bg)" stroke-width="2"/>`}
 const h=document.createElement('section'),ttl=d.why?(d.why=='target'?'Winner: hit the target':'Loser: stopped out'):'Setup';
 h.innerHTML=`<h2>${ttl}, ${d.date}</h2><p>${d.why?`${d.pnl>0?'+':'\\u2212'}$${Math.abs(d.pnl).toFixed(2)} after costs of $0.35 per ounce. `:''}${sell?'Sell':'Buy'} at $${d.entry.toFixed(2)}, stop ${'$'+Math.abs(d.entry-d.stop).toFixed(2)} away.</p><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gold 15-minute candles with zone, entry, stop and target">${s}</svg>`;
 document.getElementById('out').append(h);const g=h.querySelector('svg');
 g.onmousemove=ev=>{const r=g.getBoundingClientRect(),i=Math.floor(((ev.clientX-r.left)/r.width*W-L)/w),c=d.c[i];if(!c){tip.style.display='none';return}
  tip.style.cssText=`display:block;left:${Math.min(ev.clientX+12,innerWidth-190)}px;top:${ev.clientY+12}px`;tip.textContent=`${d.t[i]}  open ${c[0]}  high ${c[1]}  low ${c[2]}  close ${c[3]}`};
 g.onmouseleave=()=>tip.style.display='none'});
</script></body></html>
"""

if __name__ == "__main__":
    main()
