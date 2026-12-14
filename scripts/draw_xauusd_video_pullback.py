# ruff: noqa: E501
"""Draw randomly picked trades of the video setup (two that hit the target, two stopped out).

Writes docs/xauusd-video-pullback-examples.html.
Usage: PYTHONPATH=src .venv/bin/python scripts/draw_xauusd_video_pullback.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np
import study_xauusd_video_pullback as S

OUT = Path("docs/xauusd-video-pullback-examples.html")
MAX_CANDLES = 110


def pick() -> list[dict[str, str]]:
    rows = [r for r in csv.DictReader(open("docs/xauusd-video-pullback-trades.csv")) if r["direction"] == "buy" and int(r["entry_k"]) - int(r["k_high"]) < MAX_CANDLES - 35]
    rng = np.random.default_rng(7)
    out = []
    for why in ("target", "stop"):
        some = [r for r in rows if r["reason"] == why]
        out += [some[i] for i in sorted(rng.choice(len(some), 2, replace=False))]
    return out


def main() -> None:
    S.W = S.world(201401, 202012)
    c = S.W["c"]
    data: list[dict[str, Any]] = []
    for r in pick():
        e = int(r["entry_k"])
        a = int(r["k_high"]) - 12
        x = int(np.searchsorted(c.i0, np.searchsorted(S.W["bars"]["minute_utc"], np.datetime64(r["exit_utc"]).astype("datetime64[s]").astype(int)), side="right")) - 1
        b = min(max(x + 14, e + 24), a + MAX_CANDLES)
        when = np.datetime64(int(c.wall[e]), "m")
        data.append({
            "date": str(when.astype("datetime64[D]")), "win": r["reason"] == "target", "pnl": round(float(r["pnl_equiti"]), 2),
            **{k: float(r[k]) for k in ("leg_start", "leg_end", "entry", "stop", "target", "pullback", "higher_low")},
            "marks": {k: int(r[k]) - a for k in ("k_high", "k_pull", "k_shift", "k_turn")}, "e": e - a, "x": x - a,
            "t": [str(np.datetime64(int(w), "m"))[5:16].replace("T", " ") for w in c.wall[a:b]],
            "c": [[round(float(v), 2) for v in (c.o[k], c.h[k], c.low[k], c.c[k])] for k in range(a, b)],
        })  # fmt: skip
    OUT.write_text(PAGE.replace("__DATA__", json.dumps(data)))


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The video setup on real gold charts</title>
<style>
:root{--bg:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--grid:#e1e0d9;--up:#fcfcfb;--dn:#52514e;--good:#0ca30c;--bad:#d03b3b;--entry:#2a78d6;--zone:#2a78d614}
@media(prefers-color-scheme:dark){:root{--bg:#1a1a19;--ink:#fff;--ink2:#c3c2b7;--grid:#2c2c2a;--up:#1a1a19;--dn:#c3c2b7;--entry:#3987e5;--zone:#3987e522}}
body{margin:0 auto;padding:24px;max-width:1040px;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 2px}p{margin:0 0 8px;color:var(--ink2)}
svg{width:100%;height:auto;display:block}text{fill:var(--ink2);font:12px system-ui,sans-serif}.b{fill:var(--ink);font-weight:600}
#tip{position:fixed;display:none;pointer-events:none;background:var(--bg);color:var(--ink);border:1px solid var(--grid);padding:6px 8px;border-radius:6px;font-size:12px}
</style></head><body>
<h1>The video setup on real gold charts</h1>
<p>15-minute candles, New York time. The trades were picked at random, two winners and two losers. In the full test only about 1 trade in 5 made money. Hollow candles rose, filled candles fell. Shaded area: the cheap half of the 4h move.</p>
<div id="out"></div><div id="tip"></div>
<script>
const D=__DATA__,W=1000,H=430,L=10,R=118,T=22,B=26,tip=document.getElementById('tip');
D.forEach((d,n)=>{
 const ps=d.c.flatMap(c=>[c[1],c[2]]).concat(d.target,d.stop),pad=(Math.max(...ps)-Math.min(...ps))*.07;
 const hi=Math.max(...ps)+pad,lo=Math.min(...ps)-pad,y=p=>T+(hi-p)/(hi-lo)*(H-T-B),w=(W-L-R)/d.c.length,x=i=>L+(i+.5)*w;
 let s='';const mid=(d.leg_start+d.leg_end)/2;
 const z0=Math.max(T,y(mid)),z1=Math.min(H-B,y(d.leg_start));if(z1>z0)s+=`<rect x="${L}" y="${z0}" width="${W-L-R}" height="${z1-z0}" fill="var(--zone)"/>`;
 for(let i=0;i<d.c.length;i+=16)s+=`<line x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${H-B}" stroke="var(--grid)"/><text x="${x(i)}" y="${H-8}" text-anchor="${i?'middle':'start'}">${d.t[i]}</text>`;
 d.c.forEach((c,i)=>{const u=c[3]>=c[0],a=y(Math.max(c[0],c[3])),b=y(Math.min(c[0],c[3]));
  s+=`<line x1="${x(i)}" x2="${x(i)}" y1="${y(c[1])}" y2="${y(c[2])}" stroke="var(--dn)"/><rect x="${x(i)-w*.33}" y="${a}" width="${w*.66}" height="${Math.max(1,b-a)}" fill="var(--${u?'up':'dn'})" stroke="var(--dn)"/>`});
 const lv=[['target',d.target,'good','Target'],['entry',d.entry,'entry','Entry'],['stop',d.stop,'bad','Stop']];
 let ly=lv.map(l=>y(l[1]));for(let i=1;i<3;i++)ly[i]=Math.max(ly[i],ly[i-1]+15);
 lv.forEach((l,i)=>{s+=`<line x1="${x(d.e)}" x2="${W-R}" y1="${y(l[1])}" y2="${y(l[1])}" stroke="var(--${l[2]})" stroke-width="2"/><line x1="${W-R}" x2="${W-R+10}" y1="${y(l[1])}" y2="${ly[i]}" stroke="var(--${l[2]})"/><text x="${W-R+14}" y="${ly[i]+4}">${l[3]} $${l[1].toFixed(2)}</text>`});
 const m=d.marks;[[m.k_high,1,1,'1 4h high'],[m.k_pull,2,-1,'2 Pullback low'],[m.k_shift,1,1,'3 Shift'],[m.k_turn,2,-1,'4 Higher low']].forEach(([i,j,up,t])=>{const q=y(d.c[i][j])-up*9;s+=`<circle cx="${x(i)}" cy="${q}" r="4" fill="var(--entry)" stroke="var(--bg)" stroke-width="2"/><text class="b" x="${x(i)}" y="${q+(up>0?-8:18)}" text-anchor="middle">${t}</text>`});
 const xi=Math.min(d.x,d.c.length-1);s+=`<circle cx="${x(xi)}" cy="${y(d.win?d.target:d.stop)}" r="5" fill="var(--${d.win?'good':'bad'})" stroke="var(--bg)" stroke-width="2"/>`;
 const h=document.createElement('section');h.innerHTML=`<h2>${d.win?'Winner: hit the target':'Loser: stopped out'}, ${d.date}</h2><p>${d.pnl>0?'+':'\\u2212'}$${Math.abs(d.pnl).toFixed(2)} after costs. Bought at $${d.entry.toFixed(2)}, aiming for the 4h high.</p><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gold 15-minute candles with entry, stop and target">${s}</svg>`;
 document.getElementById('out').append(h);const g=h.querySelector('svg');
 g.onmousemove=ev=>{const r=g.getBoundingClientRect(),i=Math.floor(((ev.clientX-r.left)/r.width*W-L)/w),c=d.c[i];if(!c){tip.style.display='none';return}
  tip.style.cssText=`display:block;left:${Math.min(ev.clientX+12,innerWidth-190)}px;top:${ev.clientY+12}px`;tip.textContent=`${d.t[i]}  open ${c[0]}  high ${c[1]}  low ${c[2]}  close ${c[3]}`};
 g.onmouseleave=()=>tip.style.display='none'});
</script></body></html>
"""

if __name__ == "__main__":
    main()
