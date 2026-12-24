#!/usr/bin/env python3
"""
ALTITUDE AI 7.0 — expanded-universe accumulation and rotation research dashboard
Runs on Render with: python altitude_ai_5_single_file-2.py
Discovers liquid Binance USDT spot markets; Binance supplies all historical candles.
"""

import json
import math
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

APP_NAME = "ALTITUDE AI 7.3"
DIVERGENCE_TIMEFRAMES = ["1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"]
DIVERGENCE_CACHE = {"at": 0, "result": None}
DIVERGENCE_LOCK = threading.Lock()
PORT = int(os.environ.get("PORT", "10000"))
# Expanded fallback universe. Binance public market data supplies discovery and historical candles.
ASSETS = [
    "BTC", "ETH", "BNB", "XRP", "SOL", "ADA", "DOGE", "TRX", "AVAX", "LINK",
    "DOT", "LTC", "BCH", "NEAR", "ATOM", "UNI", "ETC", "FIL", "APT", "OP",
    "ARB", "INJ", "SUI", "SEI", "TIA", "RENDER", "AAVE", "XLM", "ICP", "FET"
]
DATA_HOSTS = [
    "https://data-api.binance.vision",
    "https://api.binance.com",
]
CACHE = {}
VOLUME_CACHE = {}
CACHE_LOCK = threading.Lock()

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ALTITUDE AI 7.3</title>
<style>
:root{color-scheme:dark;--bg:#0b1220;--panel:#121d2e;--line:#26364a;--muted:#9aabc0;--text:#eef4fb;--accent:#63d8e6;--green:#48d597;--red:#ff7889}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,Segoe UI,Arial}
main{max-width:980px;margin:auto;padding:22px 16px 48px}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:16px;border-bottom:1px solid var(--line)}
.brand{font-size:23px;font-weight:800;letter-spacing:.4px}.brand span{color:var(--accent)}.tag{color:var(--muted);font-size:11px;letter-spacing:.7px;margin-top:2px}.badge{border:1px solid var(--line);padding:6px 10px;border-radius:8px;color:var(--muted);font-size:11px}
.hero{margin:18px 0;padding:20px;border:1px solid var(--line);border-radius:14px;background:var(--panel)}h1{font-size:clamp(23px,4vw,32px);margin:0 0 5px}.hero p{color:var(--muted);max-width:680px;margin:0;font-size:13px}
.controls{display:grid;grid-template-columns:repeat(3,minmax(0,1fr)) auto;gap:10px;align-items:end;margin-top:18px}.field label{display:block;color:var(--muted);font-size:11px;margin-bottom:5px;letter-spacing:.4px}select{width:100%;background:#0b1422;color:var(--text);border:1px solid var(--line);padding:11px;border-radius:9px}
button{background:var(--accent);color:#07131b;border:0;border-radius:9px;padding:12px 17px;font-weight:750;cursor:pointer;min-height:42px}button:disabled{opacity:.55;cursor:wait}.status{margin-top:12px;color:var(--muted);white-space:pre-wrap;line-height:1.5;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0 18px}.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:15px;min-width:0}.label{font-size:11px;color:var(--muted);letter-spacing:.35px}.value{font-size:24px;font-weight:800;margin-top:5px;overflow-wrap:anywhere}.sub{font-size:11px;color:var(--muted);margin-top:5px}.section{font-size:16px;margin:22px 0 9px}.wide{display:grid;grid-template-columns:1fr 1fr;gap:10px}.bar{height:8px;background:#25344a;border-radius:20px;overflow:hidden;margin:10px 0}.bar>i{display:block;height:100%;width:0;background:var(--accent)}
.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:12px;min-width:520px}td,th{text-align:left;padding:9px 7px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--muted);font-weight:600}.positive{color:var(--green)}.negative{color:var(--red)}.stage{display:inline-block;padding:3px 7px;border-radius:7px;font-size:10px;font-weight:800;letter-spacing:.25px;background:#26364a;color:var(--text)}.stage.forming{background:#4b3b18;color:#ffd477}.stage.early{background:#3e2d20;color:#ffbd85}.stage.momentum{background:#173c48;color:#7ce4f1}.stage.reversal{background:#173d31;color:#75e5ad}.signal-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin:12px 0}.signal-box{background:#0d1725;border:1px solid var(--line);border-radius:10px;padding:11px}.signal-box b{display:block;font-size:20px}.foot{color:var(--muted);font-size:11px;line-height:1.6;margin-top:22px}
details{margin:14px 0;border:1px solid var(--line);border-radius:12px;background:#0e1827;overflow:hidden}summary{cursor:pointer;padding:14px 16px;font-weight:700;font-size:13px;list-style:none}summary::-webkit-details-marker{display:none}summary:after{content:'＋';float:right;color:var(--accent)}details[open]>summary:after{content:'−'}details .inside{padding:0 14px 14px}details .section{margin-top:18px}
@media(max-width:700px){.signal-grid{grid-template-columns:repeat(2,minmax(0,1fr))}main{padding:16px 12px 36px}.controls{grid-template-columns:1fr 1fr}.controls button{grid-column:1/-1;width:100%}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.wide{grid-template-columns:1fr}.value{font-size:21px}.hero{padding:16px}}
</style>
</head>
<body><main>
<div class="top"><div><div class="brand">ALTITUDE <span>AI</span> 7.3</div><div class="tag">RELATIVE ALTCOIN STRENGTH · EARLY ACCUMULATION · CAPITAL ROTATION</div></div><div class="badge" id="health">CONNECTING TO BACKEND…</div></div>
<section class="hero"><h1>Find the strongest early setups.</h1><p>Live Binance USDT market discovery · one-year altcoin breadth vs BTC · early accumulation detection · capital rotation. Run analysis to refresh the rankings.</p>
<div class="controls"><div class="field"><label>HISTORY</label><select id="days"><option value="365">1 year</option><option value="730" selected>2 years</option><option value="1095">3 years</option></select></div><div class="field"><label>ENTRY SCORE</label><select id="entry"><option>55</option><option selected>65</option><option>70</option><option>75</option></select></div><div class="field"><label>EXIT SCORE</label><select id="exit"><option>35</option><option selected>45</option><option>50</option><option>55</option></select></div><button id="run">RUN MARKET ANALYSIS</button></div>
<div class="status" id="status">Ready when you are. Run market analysis to load the latest data and rankings.</div></section>
<div class="grid">
<div class="card"><div class="label">CURRENT MARKET HEALTH</div><div class="value" id="score">—</div><div class="sub" id="regime">Awaiting data</div></div>
<div class="card"><div class="label">STRATEGY RETURN</div><div class="value" id="ret">—</div><div class="sub">After estimated fees · 5.3 control execution retained</div></div>
<div class="card"><div class="label">MAX DRAWDOWN</div><div class="value" id="dd">—</div><div class="sub">Strategy equity curve</div></div>
<div class="card"><div class="label">WIN RATE</div><div class="value" id="win">—</div><div class="sub" id="trades">Completed trades: —</div></div>
</div>
<div class="wide">
<div class="card"><div class="label">MARKET FACTOR CONTRIBUTION</div><div id="factors" class="status">No analysis yet.</div></div>
<div class="card"><div class="label">BACKTEST SUMMARY</div><table><tbody id="summary"><tr><td>Benchmark return</td><td>—</td></tr><tr><td>Exposure</td><td>—</td></tr><tr><td>Assets retrieved</td><td>—</td></tr><tr><td>Data window</td><td>—</td></tr></tbody></table></div>
</div>
<details><summary>Advanced performance & validation</summary><div class="inside"><h2 class="section">Strategy equity curve</h2>
<div class="card" style="padding:14px">
  <div class="label">GROWTH OF $1 — STRATEGY VS BUY-AND-HOLD BASKET</div>
  <canvas id="equityChart" height="260" style="display:block;width:100%;height:260px;margin-top:12px"></canvas>
  <div class="sub">Daily simulated portfolio value, starting at $1.00. This is historical research, not a forecast. Historical candles: Binance public market data.</div>
</div>
<h2 class="section">Strategy comparison</h2><div class="card"><div class="label">SAME ASSETS, DATES, FEES AND ENTRY/EXIT THRESHOLDS</div><table><thead><tr><th>Model</th><th>Return</th><th>Max DD</th><th>Win rate</th><th>Trades</th></tr></thead><tbody id="comparison"><tr><td colspan="5">Run backtest to compare models.</td></tr></tbody></table><div class="sub">Historical model comparison. 6.0 leadership research is diagnostic only; the 5.3 execution engine remains unchanged.</div></div><h2 class="section">Out-of-sample validation</h2><div class="card"><div class="label">FINAL 25% OF HISTORY — CHRONOLOGICAL HOLDOUT</div><table><thead><tr><th>Model</th><th>Return</th><th>Max DD</th><th>Win rate</th><th>Trades</th></tr></thead><tbody id="oos"><tr><td colspan="5">Run backtest to validate.</td></tr></tbody></table><div class="sub" id="oosNote">Fixed rules; historical holdout is not a forecast.</div><div class="sub" id="wfNote">Walk-forward checks will appear after analysis.</div></div></div></details><h2 class="section">RELATIVE ALTCOIN STRENGTH — 1-YEAR BREADTH</h2>
<div class="grid">
<div class="card"><div class="label">ALTCOINS BEATING BTC</div><div class="value" id="rsBreadth">—</div><div class="sub" id="rsBreadthState">Awaiting breadth scan</div></div>
<div class="card"><div class="label">BTC 1-YEAR RETURN</div><div class="value" id="rsBtcReturn">—</div><div class="sub">Same measurement window as altcoins</div></div>
<div class="card"><div class="label">ALTCOINS WITH POSITIVE RETURNS</div><div class="value" id="rsPositive">—</div><div class="sub">Absolute breadth — separates rising from merely falling less</div></div>
<div class="card"><div class="label">ASSETS MEASURED</div><div class="value" id="rsCoverage">—</div><div class="sub" id="rsUpdated">Binance liquid USDT spot-market proxy</div></div>
</div>
<div class="card"><div class="label">RELATIVE LEADERS — 1-YEAR OUTPERFORMANCE VS BTC</div><div class="table-wrap"><table><thead><tr><th>Rank</th><th>Asset</th><th>1Y return</th><th>Excess vs BTC</th></tr></thead><tbody id="rsLeaders"><tr><td colspan="4">Run market analysis to calculate one-year relative strength.</td></tr></tbody></table></div><div class="sub" id="rsMethod">Method: percentage of the top 100 liquid Binance USDT spot altcoins with a one-year return greater than BTC's one-year return. This is a liquidity-ranked proxy, not a market-cap-ranked top-100 index.</div></div>
<h2 class="section">Capital rotation intelligence</h2><div class="card"><div id="rotationState" class="status">Awaiting data.</div></div><h2 class="section">Capital rotation leaderboard</h2>
<div class="card"><div class="label">30-DAY ALTCOIN PERFORMANCE — EXPANDED ALTCOIN UNIVERSE (EXCLUDES BTC AND ETH)</div><table><thead><tr><th>Rank</th><th>Asset</th><th>30D return</th><th>vs BTC</th><th>RSI (14)</th><th>Trend</th></tr></thead><tbody id="rotation"><tr><td colspan="6">Run backtest to rank assets.</td></tr></tbody></table></div>
<h2 class="section">ALTCOIN LEADERSHIP INTELLIGENCE</h2>
<div class="card"><div class="label">LEADERSHIP SCORE — RELATIVE STRENGTH, ABSOLUTE RETURN, PERSISTENCE, MOMENTUM AND TREND</div><table><thead><tr><th>Rank</th><th>Asset</th><th>Stage</th><th>Leadership</th><th>30D return</th><th>vs BTC</th><th>BTC dependency</th></tr></thead><tbody id="leaders"><tr><td colspan="7">Run backtest to identify leaders.</td></tr></tbody></table><div class="sub">BTC dependency is a rolling 60-day daily-return correlation, not proof of causation or actual capital flows.</div></div>
<details><summary>Research validation & extra indicators</summary><div class="inside"><h2 class="section">Early-leader historical validation</h2><div class="card"><div class="label">NO-LOOKAHEAD TEST — LEADERS SELECTED USING PAST DATA, THEN MEASURED OVER THE FOLLOWING 30 DAYS</div><div id="leaderValidation" class="status">Run backtest to validate early leaders.</div></div>
<h2 class="section">ALTITUDE 6.0 — predictive edge laboratory</h2><div class="card"><div class="label">MULTI-HORIZON FORWARD TESTS · SELECTED TOP-3 VS EQUAL-WEIGHT ALT BASKET VS SIMPLE 30D MOMENTUM BASELINE</div><div id="predictiveValidation" class="status">Run backtest to test whether leadership signals actually predict future relative performance.</div><div class="sub">Each signal uses only information available on that date. Forward windows overlap, so observations are not independent. No signal is promoted into the trading engine unless it consistently beats both baselines out of sample.</div></div>
</div></details><h2 class="section" id="legacy63">ALTITUDE 7.0 — accumulation radar</h2><div class="card"><div class="label">VOLUME CONFIRMATION · COMPRESSION · HIGHER LOWS · BTC-ADJUSTED STRENGTH</div><table><thead><tr><th>Rank</th><th>Asset</th><th>Score</th><th>Volume ratio</th><th>Compression</th><th>Higher lows</th><th>Relative trend</th><th>Assessment</th></tr></thead><tbody id="accumulation"><tr><td colspan="8">Run backtest to calculate accumulation evidence.</td></tr></tbody></table><div class="sub">Volume ratio compares recent 20-day average quote-volume proxy with the preceding 20 days. Binance candle volume is base-asset volume, so this is a relative activity proxy, not verified dollar flow. Universe: live Binance USDT spot markets with at least $5M reported 24h quote volume. Historical candles are sourced from Binance.</div><div class="status" id="accumValidation">Forward validation will appear after analysis.</div></div><h2 class="section">Multi-horizon leadership radar</h2><div class="card"><table><thead><tr><th>Rank</th><th>Asset</th><th>7D vs BTC</th><th>14D vs BTC</th><th>30D vs BTC</th><th>Acceleration</th><th>90D return</th><th>6.0 score</th></tr></thead><tbody id="radar"><tr><td colspan="8">Run backtest to calculate multi-horizon leadership.</td></tr></tbody></table><div class="sub">Acceleration compares recent 14-day relative performance with the preceding 14 days. A high score is a research ranking, not a forecast.</div></div>
<h2 class="section" id="prepump">PRE-PUMP BEHAVIOUR RADAR</h2>
<div class="card"><div class="label">50-MINUTE FINGERPRINT MATCH · HISTORICAL + LIVE BINANCE MARKET DATA</div>
<div class="status" id="prepumpStatus">Run market analysis to scan recent pre-pump behaviour.</div>
<div class="table-wrap"><table><thead><tr><th>Rank</th><th>Asset</th><th>Pattern similarity</th><th>Volume acceleration</th><th>Compression</th><th>Higher lows</th><th>Resistance pressure</th><th>Historical examples</th><th>Assessment</th></tr></thead><tbody id="prepumpRows"><tr><td colspan="9">Waiting for scan.</td></tr></tbody></table></div>
<div class="sub" id="prepumpNote">Similarity measures resemblance to historical pre-expansion fingerprints; it is not a pump probability. Historical event sample is limited to the most recent 1,000 five-minute candles per Binance spot market (about 3.5 days). No trade signal is generated.</div></div>
<h2 class="section" id="divergence">ALTITUDE AI — MULTI-TIMEFRAME DIVERGENCE RADAR</h2>
<div class="card"><div class="label">REGULAR BULLISH DIVERGENCE · RSI + MACD · BINANCE LIVE USDT SPOT MARKETS</div>
<div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:12px 0"><button id="runDivergence">RUN ALL-TIMEFRAME DIVERGENCE SCAN</button><label style="font-size:12px;color:var(--muted)"><input type="checkbox" id="onlyBullish"> Show only coins with bullish divergence</label></div>
<div class="status" id="divStatus">Not scanned yet. Scan discovered Binance USDT markets across 15 timeframes.</div>
<div class="signal-grid"><div class="signal-box"><span class="label">FORMING</span><b id="divForming">—</b><span class="sub">Potential divergence · unconfirmed</span></div><div class="signal-box"><span class="label">EARLY WARNING</span><b id="divEarly">—</b><span class="sub">Confirmed lower-low divergence</span></div><div class="signal-box"><span class="label">MOMENTUM SHIFT</span><b id="divMomentum">—</b><span class="sub">RSI + MACD improving</span></div><div class="signal-box"><span class="label">REVERSAL DEVELOPING</span><b id="divReversal">—</b><span class="sub">Higher low + momentum + volume</span></div></div>
<h3 class="section">EARLY DISCOVERIES · PRIORITIZED BY STAGE</h3><div class="table-wrap"><table style="min-width:950px"><thead><tr><th>Coin</th><th>TF</th><th>Stage</th><th>RSI</th><th>MACD</th><th>Momentum</th><th>Higher low</th><th>Volume</th><th>Price trend</th><th>vs SMA20</th></tr></thead><tbody id="divDiscoveryRows"><tr><td colspan="10">Waiting for scan.</td></tr></tbody></table></div>
<h3 class="section">MULTI-TIMEFRAME DIVERGENCE MAP</h3><div class="table-wrap"><table style="min-width:900px"><thead id="divHead"><tr><th>Coin</th><th>1m</th><th>3m</th><th>5m</th><th>15m</th><th>30m</th><th>1h</th><th>2h</th><th>4h</th><th>6h</th><th>8h</th><th>12h</th><th>1D</th><th>3D</th><th>1W</th><th>1M</th><th>Signals</th></tr></thead><tbody id="divRows"><tr><td colspan="17">Waiting for scan.</td></tr></tbody></table></div>
<div class="sub" id="divNote">FORMING is an unconfirmed candidate and may disappear. CONFIRMED signals use completed candles and right-confirmed swing lows. Moving averages are context only and never block discovery. Volume is a relative base-volume proxy, not verified dollar flow. Research only—not a trade signal.</div>
</div>
<h2 class="section">Asset data status</h2><div class="card"><table><thead><tr><th>Asset</th><th>Latest close</th><th>1D change</th><th>Data</th></tr></thead><tbody id="assets"><tr><td colspan="4">Run backtest to load assets.</td></tr></tbody></table></div>
<div class="foot">Research prototype only. The basket is fixed to today's selected assets and does not account for delisted-coin survivorship, funding, slippage, taxes or all exchange restrictions. Historical results do not predict future returns. Not a trade signal or investment advice.</div>
</main>
<script>
const $=id=>document.getElementById(id);
async function checkHealth(){try{const r=await fetch('/api/health',{cache:'no-store'});const j=await r.json();$('health').textContent=j.status==='ok'?'BACKEND ONLINE':'BACKEND ISSUE';}catch(e){$('health').textContent='BACKEND OFFLINE';}}
function pct(v){return (v>=0?'+':'')+(v*100).toFixed(2)+'%'}
function showError(msg){$('status').textContent='Backtest failed: '+msg;$('run').disabled=false;$('run').textContent='RUN MARKET ANALYSIS';}
function drawEquityCurve(points){
 const canvas=$('equityChart'); if(!canvas||!points||!points.length)return;
 const dpr=window.devicePixelRatio||1, w=Math.max(300,canvas.clientWidth), h=260;
 canvas.width=w*dpr; canvas.height=h*dpr;
 const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);ctx.clearRect(0,0,w,h);
 const pad={l:48,r:12,t:16,b:30}, pw=w-pad.l-pad.r, ph=h-pad.t-pad.b;
 const vals=points.flatMap(p=>[p.strategy,p.benchmark]).filter(Number.isFinite);
 let min=Math.min(0.5,...vals),max=Math.max(1.1,...vals);
 if(max-min<0.1){max=min+0.1;}
 const y=v=>pad.t+(max-v)/(max-min)*ph, x=i=>pad.l+i/(points.length-1||1)*pw;
 ctx.font='11px system-ui';ctx.lineWidth=1;ctx.strokeStyle='#26364e';ctx.fillStyle='#91a2bb';
 for(let k=0;k<=4;k++){const v=min+(max-min)*k/4, yy=y(v);ctx.beginPath();ctx.moveTo(pad.l,yy);ctx.lineTo(w-pad.r,yy);ctx.stroke();ctx.fillText(v.toFixed(2)+'x',4,yy+4);}
 function line(key,color){ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=2.2;points.forEach((p,i)=>{const xx=x(i),yy=y(p[key]);if(i===0)ctx.moveTo(xx,yy);else ctx.lineTo(xx,yy);});ctx.stroke();}
 line('strategy','#55d6e8');line('benchmark','#f4b860');
 ctx.fillStyle='#55d6e8';ctx.fillText('Strategy',pad.l, h-7);
 ctx.fillStyle='#f4b860';ctx.fillText('Buy & hold',pad.l+85,h-7);
 ctx.fillStyle='#91a2bb';ctx.fillText(points[0].date,pad.l,h-18);
 ctx.textAlign='right';ctx.fillText(points[points.length-1].date,w-pad.r,h-18);ctx.textAlign='left';
}
async function loadRelativeStrength(){
 try{
  $('rsBreadthState').textContent='Scanning up to 100 liquid Binance altcoins…';
  const r=await fetch('/api/relative-strength',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})});
  const j=await r.json();if(!r.ok||j.error)throw new Error(j.error||('HTTP '+r.status));
  $('rsBreadth').textContent=j.relative_breadth.toFixed(1)+'%';
  $('rsBreadth').className='value '+(j.relative_breadth>=50?'positive':j.relative_breadth<45?'negative':'');
  $('rsBreadthState').textContent=j.signal+' · '+j.beating_btc+' of '+j.measured+' beating BTC';
  $('rsBtcReturn').textContent=pct(j.btc_return_1y);$('rsBtcReturn').className='value '+(j.btc_return_1y>=0?'positive':'negative');
  $('rsPositive').textContent=j.positive_breadth.toFixed(1)+'%';$('rsPositive').className='value '+(j.positive_breadth>=50?'positive':'negative');
  $('rsCoverage').textContent=j.measured+'/100';$('rsUpdated').textContent='Updated '+j.updated+' · Binance daily candles';
  $('rsLeaders').innerHTML=(j.leaders||[]).map((a,i)=>'<tr><td>'+(i+1)+'</td><td>'+a.symbol+'</td><td class="'+(a.return_1y>=0?'positive':'negative')+'">'+pct(a.return_1y)+'</td><td class="'+(a.excess_vs_btc>=0?'positive':'negative')+'">'+pct(a.excess_vs_btc)+'</td></tr>').join('')||'<tr><td colspan="4">No leader data available.</td></tr>';
  $('rsMethod').textContent=j.method+' '+(j.note||'');
 }catch(e){$('rsBreadthState').textContent='Breadth scan unavailable: '+e.message;}
}

async function loadPrePumpRadar(){
 $('prepumpStatus').textContent='Scanning Binance 5-minute history and current 50-minute fingerprints. This can take a little while…';
 $('prepumpRows').innerHTML='<tr><td colspan="9">Scanning markets…</td></tr>';
 try{
  const r=await fetch('/api/prepump',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({limit:20})});
  const j=await r.json();if(!r.ok||j.error)throw new Error(j.error||('HTTP '+r.status));
  $('prepumpRows').innerHTML=(j.matches||[]).map((a,i)=>'<tr><td>'+(i+1)+'</td><td>'+a.symbol+'</td><td><b>'+a.similarity.toFixed(1)+'%</b></td><td>'+a.volume_ratio.toFixed(2)+'x</td><td>'+a.compression.toFixed(1)+'/100</td><td>'+a.higher_lows.toFixed(1)+'/100</td><td>'+a.resistance_pressure.toFixed(1)+'/100</td><td>'+a.examples+'</td><td>'+a.assessment+'</td></tr>').join('')||'<tr><td colspan="9">No qualifying fingerprints found.</td></tr>';
  $('prepumpStatus').textContent='Scanned '+j.scanned+' markets · historical 40%+ 24h expansion events: '+j.events+' · current matches: '+j.matches.length+'. '+j.message;
  $('prepumpNote').textContent=j.limitations;
 }catch(e){$('prepumpStatus').textContent='Pre-pump scan unavailable: '+e.message;$('prepumpRows').innerHTML='<tr><td colspan="9">Scan failed. Main ALTITUDE analysis remains available.</td></tr>';}
}
function renderDivergence(j){
 const tf=j.timeframes||[]; const rows=j.rows||[];
 const counts=j.stage_counts||{};
 $('divForming').textContent=counts.FORMING??0;$('divEarly').textContent=counts['EARLY WARNING']??0;$('divMomentum').textContent=counts['MOMENTUM SHIFT']??0;$('divReversal').textContent=counts['REVERSAL DEVELOPING']??0;
 const discoveries=(j.discoveries||[]).filter(x=>!$('onlyBullish').checked||x.stage);
 $('divDiscoveryRows').innerHTML=discoveries.slice(0,150).map(x=>{const cls=x.stage==='FORMING'?'forming':x.stage==='EARLY WARNING'?'early':x.stage==='MOMENTUM SHIFT'?'momentum':'reversal';return '<tr><td><b>'+x.symbol+'</b></td><td>'+x.timeframe+'</td><td><span class="stage '+cls+'">'+x.stage+'</span></td><td>'+(x.rsi?'YES':'—')+'</td><td>'+(x.macd?'YES':'—')+'</td><td>'+x.momentum+'</td><td>'+(x.higher_low?'YES':'—')+'</td><td>'+Number(x.volume_ratio||0).toFixed(2)+'x</td><td>'+x.price_trend+'</td><td>'+(x.below_sma20?'Below':'Above')+'</td></tr>';}).join('')||'<tr><td colspan="10">No early divergence candidates found in this scan.</td></tr>';
 const filtered=rows.filter(a=>!$('onlyBullish').checked||a.count>0);
 $('divRows').innerHTML=filtered.map(a=>'<tr><td><b>'+a.symbol+'</b></td>'+tf.map(t=>{const x=a.timeframes[t];let label=x&&x.signal?((x.rsi&&x.macd)?'RSI + MACD':x.rsi?'RSI':'MACD'):x&&x.forming?'FORMING':'—';return '<td class="'+(x&&x.signal?'positive':x&&x.forming?'negative':'')+'">'+label+'</td>';}).join('')+'<td><b class="'+(a.count?'positive':'')+'">'+a.count+'/'+tf.length+'</b></td></tr>').join('')||'<tr><td colspan="17">No matching coins for this filter.</td></tr>';
 $('divStatus').textContent='Scan complete · '+j.scanned+' coins · '+tf.length+' timeframes · '+j.total_signals+' confirmed timeframe signals · '+(j.forming_signals||0)+' forming candidates · '+j.discoveries_count+' prioritized discoveries · updated '+j.updated+'.';
 $('divNote').textContent=j.method+' '+(j.warnings&&j.warnings.length?'Warnings: '+j.warnings.slice(0,5).join(' | '):'');
}
$('runDivergence').addEventListener('click',async()=>{
 const b=$('runDivergence');b.disabled=true;b.textContent='SCANNING…';$('divStatus').textContent='Fetching completed Binance candles and checking RSI/MACD swing-low divergence across all timeframes. This can take several minutes.';
 try{const r=await fetch('/api/divergence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})});const j=await r.json();if(!r.ok||j.error)throw new Error(j.error||('HTTP '+r.status));window.divergenceResult=j;renderDivergence(j);}
 catch(e){$('divStatus').textContent='Divergence scan failed: '+e.message;}
 finally{b.disabled=false;b.textContent='REFRESH DIVERGENCE SCAN';}
});
$('onlyBullish').addEventListener('change',()=>{if(window.divergenceResult)renderDivergence(window.divergenceResult);});

$('run').addEventListener('click',async()=>{
 $('run').disabled=true;$('run').textContent='ANALYSING…';$('status').textContent='Downloading daily candles and calculating market factors. This may take a little while…';
 try{
  const r=await fetch('/api/backtest',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({days:+$('days').value,entry:+$('entry').value,exit:+$('exit').value})});
  const j=await r.json();if(!r.ok||j.error)throw new Error(j.error||('HTTP '+r.status));
  $('score').textContent=j.current.score.toFixed(1)+'/100';$('regime').textContent=j.current.regime+' | '+j.rotation_stage;
  $('ret').textContent=pct(j.metrics.strategy_return);$('ret').className='value '+(j.metrics.strategy_return>=0?'positive':'negative');
  $('dd').textContent=pct(-j.metrics.max_drawdown);$('win').textContent=j.metrics.win_rate.toFixed(1)+'%';$('trades').textContent='Completed trades: '+j.metrics.trades;
  $('summary').innerHTML='<tr><td>Benchmark return</td><td>'+pct(j.metrics.benchmark_return)+'</td></tr><tr><td>Market exposure</td><td>'+j.metrics.exposure.toFixed(1)+'%</td></tr><tr><td>Assets retrieved</td><td>'+j.assets.length+' / '+j.asset_count+'</td></tr><tr><td>Data window</td><td>'+j.start+' to '+j.end+'</td></tr>';
  $('factors').innerHTML=j.current.factors.map(f=>'<div style="margin:10px 0"><div>'+f.name+' <b style="float:right">'+f.score.toFixed(1)+'/100</b></div><div class="bar"><i style="width:'+f.score+'%"></i></div></div>').join('');
  $('assets').innerHTML=j.assets.map(a=>'<tr><td>'+a.symbol+'</td><td>$'+a.close.toLocaleString(undefined,{maximumFractionDigits:6})+'</td><td class="'+(a.change>=0?'positive':'negative')+'">'+pct(a.change)+'</td><td class="positive">OK</td></tr>').join('');
  $('comparison').innerHTML=j.comparison.map(m=>'<tr><td>'+m.name+'</td><td>'+pct(m.strategy_return)+'</td><td>'+pct(-m.max_drawdown)+'</td><td>'+m.win_rate.toFixed(1)+'%</td><td>'+m.trades+'</td></tr>').join('');
  $('oos').innerHTML=j.oos.map(m=>'<tr><td>'+m.name+'</td><td>'+pct(m.strategy_return)+'</td><td>'+pct(-m.max_drawdown)+'</td><td>'+m.win_rate.toFixed(1)+'%</td><td>'+m.trades+'</td></tr>').join('');$('oosNote').textContent=j.oos_note;
  $('wfNote').textContent='Walk-forward: '+(j.walk_forward||[]).map(f=>f.model+' F'+f.fold+' '+pct(f.strategy_return)+' / DD '+pct(-f.max_drawdown)).join(' | ')+'. BTC regime: '+j.btc_regime+'. 30D relative breadth: '+j.relative_breadth.toFixed(1)+'%; 30D positive-return breadth: '+j.absolute_breadth.toFixed(1)+'%; 14D relative persistence: '+j.relative_persistence_14d.toFixed(1)+'%; rotation quality: '+j.rotation_quality.toFixed(1)+'/100.';
  $('rotationState').textContent=j.rotation_state;
  $('rotation').innerHTML=j.rotation.map((a,i)=>'<tr><td>'+(i+1)+'</td><td>'+a.symbol+'</td><td class="'+(a.return_30d>=0?'positive':'negative')+'">'+pct(a.return_30d)+'</td><td class="'+(a.outperformance_30d>=0?'positive':'negative')+'">'+pct(a.outperformance_30d)+'</td><td>'+a.rsi.toFixed(1)+'</td><td>'+a.trend+'</td></tr>').join('');
  $('leaders').innerHTML=j.leaders.map((a,i)=>'<tr><td>'+(i+1)+'</td><td>'+a.symbol+'</td><td>'+a.stage+'</td><td>'+a.leadership_score.toFixed(1)+'</td><td class="'+(a.return_30d>=0?'positive':'negative')+'">'+pct(a.return_30d)+'</td><td class="'+(a.outperformance_30d>=0?'positive':'negative')+'">'+pct(a.outperformance_30d)+'</td><td>'+a.btc_dependency_label+' ('+a.btc_correlation.toFixed(2)+')</td></tr>').join('');
  const lv=j.leader_validation;$('leaderValidation').textContent='Signal windows: '+lv.windows+' | Selected leader observations: '+lv.observations+' | Average next-30D leader return: '+pct(lv.leader_return)+' | Equal-weight alt basket: '+pct(lv.basket_return)+' | Average excess vs basket: '+pct(lv.excess_vs_basket)+' | Positive leader hit rate: '+lv.positive_hit_rate.toFixed(1)+'% | Average excess vs BTC: '+pct(lv.excess_vs_btc)+'. '+lv.note;
  $('predictiveValidation').innerHTML=(j.predictive_validation||[]).map(v=>'<div style="padding:10px 0;border-bottom:1px solid #26364e"><b>Forward '+v.horizon+'D</b> · windows '+v.windows+'<br>6.0 leaders: '+pct(v.leader)+' · Alt basket: '+pct(v.basket)+' · Simple 30D momentum: '+pct(v.momentum_baseline)+' · BTC: '+pct(v.btc)+'<br>Excess vs basket: <b class="'+(v.excess_basket>=0?'positive':'negative')+'">'+pct(v.excess_basket)+'</b> · Excess vs simple baseline: <b class="'+(v.excess_baseline>=0?'positive':'negative')+'">'+pct(v.excess_baseline)+'</b> · Positive-window rate: '+v.positive_rate.toFixed(1)+'%</div>').join('')||'Insufficient history for forward validation.';
  $('accumulation').innerHTML=(j.accumulation||[]).map((a,i)=>'<tr><td>'+(i+1)+'</td><td>'+a.symbol+'</td><td><b>'+a.score.toFixed(1)+'</b></td><td>'+a.volume_ratio.toFixed(2)+'x</td><td>'+a.compression.toFixed(1)+'/100</td><td>'+a.higher_lows.toFixed(1)+'/100</td><td>'+a.relative_trend.toFixed(1)+'/100</td><td>'+a.assessment+'</td></tr>').join('');
  $('accumValidation').textContent=(j.accumulation_validation||[]).map(v=>'Forward '+v.horizon+'D · '+v.windows+' non-overlap windows · selected '+pct(v.selected)+' · basket '+pct(v.basket)+' · excess '+pct(v.excess)+' · positive excess '+v.positive_rate.toFixed(1)+'% · 95% CI '+pct(v.ci_low)+' to '+pct(v.ci_high)).join(' | ')||'Insufficient history for accumulation forward validation.';
  $('radar').innerHTML=(j.radar||[]).map((a,i)=>'<tr><td>'+(i+1)+'</td><td>'+a.symbol+'</td><td>'+pct(a.rel7)+'</td><td>'+pct(a.rel14)+'</td><td>'+pct(a.rel30)+'</td><td>'+pct(a.acceleration)+'</td><td>'+pct(a.return90)+'</td><td><b>'+a.score.toFixed(1)+'</b></td></tr>').join('');
  drawEquityCurve(j.equity_curve);
  loadPrePumpRadar();
  loadRelativeStrength();
  $('status').textContent='Backtest complete. '+j.assets.length+' of '+j.asset_count+' Binance-discovered assets retrieved. '+(j.universe_source||'')+'. Historical candles: Binance. Accumulation scores are price/volume proxies, not actual exchange flows or guaranteed predictions.'+(j.warnings&&j.warnings.length?' Warnings: '+j.warnings.slice(0,4).join(' | '):'');
 }catch(e){showError(e.message);}
});

checkHealth();setInterval(checkHealth,30000);
</script></body></html>"""


def fetch_json(url, timeout=25):
    request = Request(url, headers={"User-Agent": "ALTITUDE-AI/7.1"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))



STABLE_BASES = {"USDT", "USDC", "BUSD", "DAI", "FDUSD", "TUSD", "USDE", "USDD", "EUR", "BRZ"}
LEVERAGED_MARKERS = ("2L", "2S", "3L", "3S", "5L", "5S", "UP", "DOWN", "BULL", "BEAR")
BINANCE_MIN_TURNOVER_USD = 5_000_000.0
BINANCE_MAX_ASSETS = 40
BINANCE_CACHE = {"at": 0, "symbols": [], "turnover": {}, "error": None}

def _binance_public_json(path, timeout=20):
    """Try Binance public spot API hosts in order; never silently return bad data."""
    last_error = None
    for host in DATA_HOSTS:
        try:
            return fetch_json(host + path, timeout=timeout)
        except Exception as exc:
            last_error = f"{host}: {exc}"
    raise RuntimeError(f"Binance public endpoint unavailable: {last_error}")


def discover_binance_universe(force=False):
    """Discover liquid, actively trading Binance USDT spot pairs by 24h quote volume."""
    now = time.time()
    with CACHE_LOCK:
        if not force and BINANCE_CACHE["symbols"] and now - BINANCE_CACHE["at"] < 900:
            return list(BINANCE_CACHE["symbols"]), dict(BINANCE_CACHE["turnover"]), BINANCE_CACHE["error"]
    info = _binance_public_json("/api/v3/exchangeInfo", timeout=25)
    tickers = _binance_public_json("/api/v3/ticker/24hr", timeout=25)
    eligible = set()
    for item in info.get("symbols", []):
        base = str(item.get("baseAsset", "")).upper()
        if (item.get("status") == "TRADING" and item.get("quoteAsset") == "USDT"
            and item.get("isSpotTradingAllowed", True) and base and base not in STABLE_BASES
            and not any(base.endswith(x) for x in LEVERAGED_MARKERS)):
            eligible.add(base)
    turnover = {}
    for item in tickers if isinstance(tickers, list) else []:
        symbol = str(item.get("symbol", ""))
        if symbol.endswith("USDT"):
            base = symbol[:-4]
            if base in eligible:
                try: value = float(item.get("quoteVolume", 0) or 0)
                except (TypeError, ValueError): value = 0.0
                if value >= BINANCE_MIN_TURNOVER_USD:
                    turnover[base] = value
    ranked = sorted(turnover, key=turnover.get, reverse=True)[:BINANCE_MAX_ASSETS]
    symbols = list(dict.fromkeys(["BTC", "ETH"] + ranked))[:BINANCE_MAX_ASSETS]
    with CACHE_LOCK:
        BINANCE_CACHE.update({"at": now, "symbols": symbols, "turnover": turnover, "error": None})
    return symbols, turnover, None

def history(symbol, start_ts, end_ts):
    """Return {unix_seconds: close}; try Binance public data hosts."""
    cache_key = (symbol, start_ts, end_ts)
    with CACHE_LOCK:
        if cache_key in CACHE:
            return CACHE[cache_key].copy()

    pair = symbol + "USDT"
    output = {}
    cursor = int(start_ts * 1000)
    end_ms = int(end_ts * 1000)
    last_error = None

    while cursor <= end_ms:
        query = f"symbol={pair}&interval=1d&startTime={cursor}&endTime={end_ms}&limit=1000"
        rows = None
        for host in DATA_HOSTS:
            try:
                rows = fetch_json(host + "/api/v3/klines?" + query)
                break
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
                last_error = f"{host}: {exc}"
        if rows is None:
            raise RuntimeError(f"{pair}: Binance public data unavailable. {last_error}")
        if isinstance(rows, dict):
            raise RuntimeError(f"{pair}: Binance returned {rows}")
        if not rows:
            break

        for candle in rows:
            stamp = int(candle[0]) // 1000
            close = float(candle[4])
            volume = float(candle[5])
            if start_ts <= stamp <= end_ts and close > 0:
                output[stamp] = close
                VOLUME_CACHE[(symbol, stamp)] = volume

        next_cursor = int(rows[-1][0]) + 86400000
        if next_cursor <= cursor:
            break
        cursor = next_cursor
        if cursor <= end_ms:
            time.sleep(0.08)

    if not output:
        raise RuntimeError(f"{pair}: no daily candles returned")
    with CACHE_LOCK:
        CACHE[cache_key] = output.copy()
    return output


def sma(values, index, period):
    if index + 1 < period:
        return None
    return sum(values[index - period + 1:index + 1]) / period


def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))


def rsi(values, index, period=14):
    if index < period:
        return 50.0
    gains = losses = 0.0
    for k in range(index-period+1, index+1):
        change = values[k] - values[k-1]
        gains += max(change, 0.0)
        losses += max(-change, 0.0)
    if losses == 0:
        return 100.0 if gains else 50.0
    rs = (gains / period) / (losses / period)
    return 100.0 - 100.0 / (1.0 + rs)


def ema_at(values, index, period):
    if index + 1 < period:
        return None
    alpha = 2.0 / (period + 1.0)
    value = sum(values[:period]) / period
    for x in values[period:index+1]:
        value = alpha * x + (1-alpha) * value
    return value


def macd_hist(values, index):
    if index < 34:
        return 0.0
    macd = []
    for k in range(index+1):
        e12, e26 = ema_at(values, k, 12), ema_at(values, k, 26)
        if e12 is not None and e26 is not None:
            macd.append(e12-e26)
    if len(macd) < 9:
        return 0.0
    signal = sum(macd[:9])/9
    alpha = 2.0/10.0
    for x in macd[9:]:
        signal = alpha*x+(1-alpha)*signal
    return macd[-1]-signal


def macd_hist_series(values):
    """Return MACD histogram for every index in linear time."""
    out = [0.0] * len(values)
    if len(values) < 35:
        return out
    alpha12, alpha26, alpha9 = 2.0/13.0, 2.0/27.0, 2.0/10.0
    e12 = sum(values[:12]) / 12.0
    e26 = sum(values[:26]) / 26.0
    macd_values = []
    for i in range(26, len(values)):
        if i > 26:
            e12 = alpha12*values[i] + (1-alpha12)*e12
            e26 = alpha26*values[i] + (1-alpha26)*e26
        macd_values.append(e12-e26)
    if len(macd_values) < 9:
        return out
    signal = sum(macd_values[:9])/9.0
    for j, mv in enumerate(macd_values):
        if j >= 9:
            signal = alpha9*mv + (1-alpha9)*signal
        out[j+26] = mv-signal
    return out


def adx_proxy(values, index, period=14):
    # Close-only directional-strength proxy; not full OHLC ADX.
    if index < period:
        return 0.0
    moves = [abs(values[k]-values[k-1])/values[k-1] for k in range(index-period+1,index+1) if values[k-1] > 0]
    if not moves:
        return 0.0
    mean_move = sum(moves)/len(moves)
    direction = abs(values[index]/values[index-period]-1) if values[index-period] else 0.0
    efficiency = direction / max(sum(moves), 1e-12)
    return clamp(100.0 * efficiency * min(1.0, mean_move*100.0))


def calculate_model(price_data, entry_score, exit_score, fee=0.001):
    common_dates = sorted(set.intersection(*(set(v.keys()) for v in price_data.values())))
    if len(common_dates) < 65:
        raise RuntimeError(f"Not enough overlapping daily history ({len(common_dates)} days); at least 65 are required.")
    series = {s: [price_data[s][d] for d in common_dates] for s in price_data}
    volume_series = {s: [VOLUME_CACHE.get((s, d), 0.0) for d in common_dates] for s in price_data}
    alt_symbols = [s for s in series if s not in ("BTC", "ETH")]
    btc, eth = series["BTC"], series.get("ETH")
    if not alt_symbols or eth is None:
        raise RuntimeError("BTC and ETH data are required for the model.")

    scores, components, basket_returns = [], [], []
    breadth_values = []
    macd_cache = {sym: macd_hist_series(vals) for sym, vals in series.items()}
    latest_rotation = []
    for i, day in enumerate(common_dates):
        if i == 0:
            scores.append(50.0); components.append({}); breadth_values.append(50.0); basket_returns.append(0.0)
            continue
        daily_alt_returns = [series[s][i]/series[s][i-1]-1 for s in alt_symbols if series[s][i-1] > 0]
        breadth = 100*sum(x > 0 for x in daily_alt_returns)/max(1,len(daily_alt_returns))
        breadth_values.append(breadth)
        basket_returns.append(sum(daily_alt_returns)/max(1,len(daily_alt_returns)))

        trend_hits = rsi_hits = macd_hits = adx_hits = 0
        rotation_rows = []
        for sym in alt_symbols:
            vals = series[sym]
            ma20, ma50 = sma(vals,i,20), sma(vals,i,50)
            trend = bool(ma20 is not None and ma50 is not None and vals[i] > ma20 > ma50)
            rv = rsi(vals,i)
            mh = macd_cache[sym][i]
            ax = adx_proxy(vals,i)
            trend_hits += int(trend)
            rsi_hits += int(rv > 50)
            macd_hits += int(mh > 0)
            adx_hits += int(ax > 20 and ma20 is not None and vals[i] > ma20)
            lookback = min(30,i)
            ret30 = vals[i]/vals[i-lookback]-1 if lookback and vals[i-lookback] else 0.0
            btc_ret30=btc[i]/btc[i-lookback]-1 if lookback and btc[i-lookback] else 0.0
            rotation_rows.append({"symbol":sym,"return_30d":ret30,"outperformance_30d":ret30-btc_ret30,"rsi":rv,"trend":"Bullish" if trend else ("Above 20D" if ma20 and vals[i]>ma20 else "Weak")})
        n = max(1,len(alt_symbols))
        trend_score = 100*trend_hits/n
        rsi_score = 100*rsi_hits/n
        macd_score = 100*macd_hits/n
        adx_score = 100*adx_hits/n

        ratio = eth[i]/btc[i] if btc[i] else 0
        ratio_hist = [series["ETH"][k]/btc[k] for k in range(max(0,i-19),i+1) if btc[k] > 0]
        ethbtc_score = 75.0 if ratio_hist and ratio > sum(ratio_hist)/len(ratio_hist) else 25.0
        btc_ma20, btc_ma50 = sma(btc,i,20), sma(btc,i,50)
        btc_score = 100.0 if btc_ma20 and btc_ma50 and btc[i] > btc_ma20 > btc_ma50 else (25.0 if btc_ma20 and btc_ma50 and btc[i] < btc_ma20 < btc_ma50 else 50.0)
        persistence_window = breadth_values[max(1,i-6):i+1]
        persistence = sum(persistence_window)/len(persistence_window)
        # BTC leadership proxy compares BTC 30d performance with the alt basket; it is NOT market-cap dominance.
        lb = min(30,i)
        btc_ret = btc[i]/btc[i-lb]-1 if lb and btc[i-lb] else 0.0
        alt_ret = sum(series[s][i]/series[s][i-lb]-1 for s in alt_symbols if lb and series[s][i-lb])/n if lb else 0.0
        btc_leadership = 75.0 if btc_ret > alt_ret else 25.0
        factors = {"breadth":breadth,"altcoin_trend":trend_score,"ethbtc":ethbtc_score,"bitcoin_trend":btc_score,
                   "breadth_persistence":persistence,"rsi_momentum":rsi_score,"macd_momentum":macd_score,
                   "adx_trend_strength":adx_score,"btc_leadership_proxy":btc_leadership}
        score = (0.20*breadth + 0.18*trend_score + 0.12*ethbtc_score + 0.12*btc_score +
                 0.08*persistence + 0.10*rsi_score + 0.08*macd_score + 0.07*adx_score + 0.05*btc_leadership)
        scores.append(score); components.append(factors)
        if i == len(common_dates)-1:
            latest_rotation = sorted(rotation_rows,key=lambda x:x["return_30d"],reverse=True)

    # Exact 5.1 baseline reconstruction: original 5.1 included ETH in its alt basket.
    scores51=[]
    legacy_alts=[sym for sym in series if sym != "BTC"]
    legacy_breadth_values=[]
    for i in range(len(common_dates)):
        if i == 0:
            scores51.append(50.0); legacy_breadth_values.append(50.0); continue
        dr=[series[x][i]/series[x][i-1]-1 for x in legacy_alts if series[x][i-1]>0]
        br=100*sum(x>0 for x in dr)/max(1,len(dr)); legacy_breadth_values.append(br)
        hits=0
        for sym in legacy_alts:
            vals=series[sym]; ma20=sma(vals,i,20); ma50=sma(vals,i,50)
            if ma20 is not None and ma50 is not None and vals[i]>ma20>ma50: hits+=1
        tr=100*hits/max(1,len(legacy_alts))
        ratio=[series["ETH"][k]/btc[k] for k in range(i+1) if btc[k]>0]
        eb=50.0
        if len(ratio)>=20: eb=75.0 if ratio[-1]>sum(ratio[-20:])/20 else 25.0
        b20=sma(btc,i,20); b50=sma(btc,i,50); bt=50.0
        if b20 is not None and b50 is not None:
            bt=100.0 if btc[i]>b20>b50 else (25.0 if btc[i]<b20<b50 else 50.0)
        win=legacy_breadth_values[max(1,i-6):i+1]
        per=sum(win)/len(win)
        scores51.append(0.30*br+0.25*tr+0.20*eb+0.15*bt+0.10*per)

    # Rotation-aware 5.3: blend core market health with relative-strength breadth,
    # 7-day persistence and momentum confirmation. Penalize weak BTC trend.
    scores53=[]; relative_breadth=[]; relative_persistence=[]; absolute_breadth=[]
    for i, f in enumerate(components):
        if not f:
            scores53.append(50.0); relative_breadth.append(50.0); relative_persistence.append(50.0); absolute_breadth.append(50.0); continue
        lb=min(30,i)
        if lb:
            outperform=[]
            for sym in alt_symbols:
                av=series[sym]; outperform.append((av[i]/av[i-lb]-1) > (btc[i]/btc[i-lb]-1))
            rb=100*sum(outperform)/max(1,len(outperform))
        else: rb=50.0
        relative_breadth.append(rb)
        positive_returns=[]
        for sym in alt_symbols:
            av=series[sym]
            positive_returns.append((av[i]/av[i-lb]-1)>0 if lb and av[i-lb] else False)
        ab=100.0*sum(positive_returns)/max(1,len(positive_returns)) if lb else 50.0
        absolute_breadth.append(ab)
        win=relative_breadth[max(1,i-6):i+1]
        rp=sum(win)/len(win) if win else rb
        relative_persistence.append(rp)
        core=0.30*f["breadth"]+0.25*f["altcoin_trend"]+0.20*f["ethbtc"]+0.15*f["bitcoin_trend"]+0.10*f["breadth_persistence"]
        momentum=(f["rsi_momentum"]+f["macd_momentum"])/2
        score53=0.50*core+0.25*rb+0.15*rp+0.10*momentum
        if f["bitcoin_trend"] <= 25: score53-=5
        scores53.append(clamp(score53))

    # 5.4 requires relative strength AND broad participation/trend confirmation.
    scores54=[]; rotation_gates=[]
    for i,f in enumerate(components):
        if not f:
            scores54.append(50.0); rotation_gates.append(False); continue
        rb=relative_breadth[i]; rp=relative_persistence[i]
        gate=(rb>=60 and rp>=55 and f["breadth"]>=50 and
              f["altcoin_trend"]>=30 and f["bitcoin_trend"]>25)
        rotation_gates.append(gate)
        scores54.append(clamp(scores53[i] if gate else scores53[i]-12))

    # 5.5 adaptive rotation confirmation. Thresholds respond to BTC trend strength;
    # a short-lived burst is discounted unless participation and momentum persist.
    scores55=[]; gates55=[]; false_breakout_flags=[]; adaptive_thresholds=[]
    for i,f in enumerate(components):
        if not f:
            scores55.append(50.0); gates55.append(False); false_breakout_flags.append(False); adaptive_thresholds.append({"relative":60,"breadth":50}); continue
        rb=relative_breadth[i]; rp=relative_persistence[i]
        strong_btc=f["bitcoin_trend"]>=50
        rel_min=55 if strong_btc else 65
        breadth_min=45 if strong_btc else 55
        # Flag a one/two-day pop when recent breadth has not confirmed it.
        recent_rb=relative_breadth[max(0,i-2):i+1]
        recent_breadth=breadth_values[max(0,i-2):i+1]
        short_rs=sum(recent_rb)/len(recent_rb)
        short_breadth=sum(recent_breadth)/len(recent_breadth)
        momentum_ok=f["rsi_momentum"]>=45 and f["macd_momentum"]>=40
        false_breakout=(rb>=rel_min and (short_rs<rel_min-5 or short_breadth<breadth_min-5) and not momentum_ok)
        gate=(rb>=rel_min and rp>=52 and f["breadth"]>=breadth_min and
              f["altcoin_trend"]>=25 and f["bitcoin_trend"]>15 and momentum_ok and not false_breakout)
        score= scores53[i]
        if false_breakout: score-=10
        elif not gate: score-=6
        else: score+=3
        scores55.append(clamp(score)); gates55.append(gate)
        false_breakout_flags.append(false_breakout)
        adaptive_thresholds.append({"relative":rel_min,"breadth":breadth_min})

    # ALTITUDE 5.6: keep 5.3 as the core engine. Smooth relative strength
    # over 14 days, then apply a deliberately modest BTC regime adjustment.
    # There is no hard entry gate: the regime can temper a score, not veto it.
    relative_persistence14=[]
    btc_regimes=[]
    scores56=[]
    for i in range(len(common_dates)):
        win=relative_breadth[max(1,i-13):i+1]
        rp14=sum(win)/len(win) if win else 50.0
        relative_persistence14.append(rp14)
        ma50=sma(btc,i,50); ma200=sma(btc,i,200)
        ma50_prev=sma(btc,i-20,50) if i>=20 else None
        if ma50 is None or ma200 is None or ma50_prev is None:
            regime='INSUFFICIENT HISTORY'; adjustment=0.0
        elif btc[i]>ma50>ma200 and ma50>ma50_prev:
            regime='EXPANSION'; adjustment=2.0
        elif btc[i]>=ma50 and ma50<=ma200:
            regime='ACCUMULATION'; adjustment=0.0
        elif btc[i]<ma50 and ma50>ma200:
            regime='DISTRIBUTION'; adjustment=-3.0
        else:
            regime='DECLINE'; adjustment=-6.0
        btc_regimes.append(regime)
        # 90% of the original 5.3 signal + 10% of the 14-day RS persistence.
        # This keeps the established rotation logic dominant.
        score56=0.90*scores53[i]+0.10*rp14+adjustment
        scores56.append(clamp(score56))

    # ALTITUDE 5.7: keep 5.3 as the control and explicitly separate
    # relative outperformance from absolute positive altcoin performance.
    # Rotation quality rewards both, while a small BTC regime adjustment
    # avoids turning relative strength in a falling market into a buy signal.
    rotation_quality=[]
    scores57=[]
    regime_adjustments=[]
    for i in range(len(common_dates)):
        rp14=sum(relative_breadth[max(1,i-13):i+1])/len(relative_breadth[max(1,i-13):i+1]) if i else 50.0
        quality=0.45*relative_breadth[i]+0.35*absolute_breadth[i]+0.20*rp14
        rotation_quality.append(clamp(quality))
        regime=btc_regimes[i]
        adjustment57=2.0 if regime=='EXPANSION' else (0.0 if regime in ('ACCUMULATION','INSUFFICIENT HISTORY') else (-1.0 if regime=='DISTRIBUTION' else -2.0))
        regime_adjustments.append(adjustment57)
        # 80% of proven 5.3 score + 20% independent rotation-quality score.
        scores57.append(clamp(0.80*scores53[i]+0.20*quality+adjustment57))

    # ALTITUDE AI 5.8: keep the proven 5.3 score as the execution control.
    # Market health is calculated separately and excludes relative breadth, so
    # relative outperformance alone cannot manufacture a RISK-ON classification.
    market_health_scores=[]
    rotation_stages=[]
    previous_rp14=[]
    for i in range(len(common_dates)):
        f=components[i]
        if not f:
            market_health_scores.append(50.0)
            rotation_stages.append("INSUFFICIENT HISTORY")
            previous_rp14.append(50.0)
            continue
        # Health measures absolute participation, trend and broad market support.
        # Relative breadth is intentionally excluded from this score.
        health=(0.30*absolute_breadth[i] + 0.25*f["altcoin_trend"] +
                0.15*f["breadth"] + 0.10*f["bitcoin_trend"] +
                0.10*f["ethbtc"] + 0.05*f["rsi_momentum"] +
                0.05*f["macd_momentum"])
        market_health_scores.append(clamp(health))
        prior_window=relative_breadth[max(1,i-27):max(1,i-13)]
        prior_rp=sum(prior_window)/len(prior_window) if prior_window else 50.0
        previous_rp14.append(prior_rp)
        rp14=relative_persistence14[i]
        rb=relative_breadth[i]
        ab=absolute_breadth[i]
        trend=f["altcoin_trend"]
        breadth=f["breadth"]
        # Exhaustion requires broad positive participation followed by weakening
        # relative persistence; an elevated RSI alone is not enough.
        if ab>=60 and previous_rp14[i]-rp14>=10:
            stage="STAGE 4 — ROTATION EXHAUSTION WATCH"
        elif ab>=60 and trend>=50 and breadth>=50:
            stage="STAGE 3 — BROAD ALTCOIN EXPANSION"
        elif rb>=60 and ab>=40 and rp14>=60 and btc_regimes[i] != "DECLINE":
            stage="STAGE 2 — ACCUMULATION CONFIRMATION"
        elif rb>=60 and rp14>=55:
            stage="STAGE 1 — EARLY RELATIVE STRENGTH"
        else:
            stage="NO CONFIRMED ROTATION"
        rotation_stages.append(stage)

    # Strict market labels: RISK-ON requires positive absolute breadth and trend.
    latest_health=market_health_scores[-1]
    latest_f=components[-1]
    if (latest_health>=65 and absolute_breadth[-1]>=60 and
            latest_f.get("altcoin_trend",0)>=50 and
            btc_regimes[-1] in ("EXPANSION", "ACCUMULATION")):
        market_regime="RISK-ON"
    elif latest_health<40 or (btc_regimes[-1]=="DECLINE" and absolute_breadth[-1]<40):
        market_regime="RISK-OFF / DEFENSIVE"
    else:
        market_regime="NEUTRAL / TRANSITION"

    # ALTITUDE AI 5.9: asset-level leadership progression and BTC dependency.
    # Scores use information available at each signal date only. Historical validation
    # selects leaders first, then measures their subsequent 30-day performance.
    def corr_beta(asset_returns, btc_returns):
        if len(asset_returns) < 20 or len(btc_returns) != len(asset_returns):
            return 0.0, 0.0
        am=sum(asset_returns)/len(asset_returns); bm=sum(btc_returns)/len(btc_returns)
        cov=sum((a-am)*(b-bm) for a,b in zip(asset_returns,btc_returns))/len(asset_returns)
        av=sum((a-am)**2 for a in asset_returns)/len(asset_returns)
        bv=sum((b-bm)**2 for b in btc_returns)/len(btc_returns)
        corr=cov/math.sqrt(max(av*bv,1e-18)) if av>0 and bv>0 else 0.0
        beta=cov/bv if bv>1e-18 else 0.0
        return clamp(corr,-1.0,1.0), beta

    def asset_leadership_at(sym, idx):
        vals=series[sym]
        if idx < 30:
            return None
        ret30=vals[idx]/vals[idx-30]-1 if vals[idx-30] else 0.0
        btc30=btc[idx]/btc[idx-30]-1 if btc[idx-30] else 0.0
        excess=ret30-btc30
        rel_days=[]
        for q in range(max(1,idx-13),idx+1):
            ar=vals[q]/vals[q-1]-1 if vals[q-1] else 0.0
            br=btc[q]/btc[q-1]-1 if btc[q-1] else 0.0
            rel_days.append(ar>br)
        persistence=100.0*sum(rel_days)/max(1,len(rel_days))
        ma20=sma(vals,idx,20); ma50=sma(vals,idx,50)
        trend_score=100.0 if ma20 is not None and ma50 is not None and vals[idx]>ma20>ma50 else (65.0 if ma20 is not None and vals[idx]>ma20 else 25.0)
        rv=rsi(vals,idx)
        relative_score=clamp(50.0+excess*200.0)
        absolute_score=clamp(50.0+ret30*200.0)
        leadership=0.30*relative_score+0.25*absolute_score+0.20*persistence+0.10*rv+0.15*trend_score
        if excess < 0:
            stage='UNDERPERFORMING BTC'
        elif ret30 < 0:
            stage='RELATIVE LEADER — STILL FALLING'
        elif persistence>=65 and trend_score>=65:
            stage='SUSTAINED POSITIVE LEADER'
        else:
            stage='EARLY POSITIVE LEADER'
        lo=max(1,idx-59)
        ar=[vals[q]/vals[q-1]-1 for q in range(lo,idx+1) if vals[q-1]]
        br=[btc[q]/btc[q-1]-1 for q in range(lo,idx+1) if btc[q-1]]
        corr,beta=corr_beta(ar,br)
        dep='HIGH' if corr>=0.70 else ('MODERATE' if corr>=0.30 else ('LOW' if corr>=0 else 'NEGATIVE'))
        return {'symbol':sym,'return_30d':ret30,'outperformance_30d':excess,'persistence_14d':persistence,
                'rsi':rv,'trend_score':trend_score,'leadership_score':clamp(leadership),
                'stage':stage,'btc_correlation':corr,'btc_beta':beta,'btc_dependency_label':dep}

    leaders=[asset_leadership_at(sym,len(common_dates)-1) for sym in alt_symbols]
    leaders=sorted([x for x in leaders if x is not None],key=lambda x:x['leadership_score'],reverse=True)
    # Historical test: every 7 days in up to the last year, rank using data then
    # evaluate the next 30 days. This avoids using future returns in selection.
    validation_returns=[]; validation_baskets=[]; validation_btc=[]; validation_hits=[]
    validation_windows=0
    first_signal=max(60,len(common_dates)-365)
    for signal_idx in range(first_signal,len(common_dates)-30,7):
        candidates=[asset_leadership_at(sym,signal_idx) for sym in alt_symbols]
        candidates=sorted([x for x in candidates if x is not None],key=lambda x:x['leadership_score'],reverse=True)
        if not candidates: continue
        selected=candidates[:max(1,min(3,len(candidates)))]
        forward=[series[x['symbol']][signal_idx+30]/series[x['symbol']][signal_idx]-1 for x in selected if series[x['symbol']][signal_idx]>0]
        basket=[series[s][signal_idx+30]/series[s][signal_idx]-1 for s in alt_symbols if series[s][signal_idx]>0]
        btc_forward=btc[signal_idx+30]/btc[signal_idx]-1 if btc[signal_idx]>0 else 0.0
        if not forward or not basket: continue
        leader_ret=sum(forward)/len(forward); basket_ret=sum(basket)/len(basket)
        validation_returns.append(leader_ret); validation_baskets.append(basket_ret)
        validation_btc.append(btc_forward); validation_hits.append(leader_ret>0)
        validation_windows+=1
    if validation_returns:
        avg_leader=sum(validation_returns)/len(validation_returns)
        avg_basket=sum(validation_baskets)/len(validation_baskets)
        avg_btc=sum(validation_btc)/len(validation_btc)
        leader_validation={'windows':validation_windows,'observations':len(validation_returns)*min(3,len(alt_symbols)),
            'leader_return':avg_leader,'basket_return':avg_basket,'excess_vs_basket':avg_leader-avg_basket,
            'excess_vs_btc':avg_leader-avg_btc,'positive_hit_rate':100.0*sum(validation_hits)/len(validation_hits),
            'note':'Historical price-based test only; overlapping windows are not independent and do not prove predictive edge.'}
    else:
        leader_validation={'windows':0,'observations':0,'leader_return':0.0,'basket_return':0.0,
            'excess_vs_basket':0.0,'excess_vs_btc':0.0,'positive_hit_rate':0.0,
            'note':'Insufficient history to run the forward 30-day leader test.'}

    # ALTITUDE AI 6.0: multi-horizon leadership and acceleration laboratory.
    # All feature values are computed from prices at or before the signal index.
    def predictive_leadership_at(sym, idx):
        vals=series[sym]
        if idx < 90: return None
        def ret(arr, n):
            return arr[idx]/arr[idx-n]-1 if arr[idx-n] else 0.0
        r7, r14, r30, r60, r90 = (ret(vals,n) for n in (7,14,30,60,90))
        b7, b14, b30, b60, b90 = (ret(btc,n) for n in (7,14,30,60,90))
        x7,x14,x30,x60,x90 = r7-b7,r14-b14,r30-b30,r60-b60,r90-b90
        prev14=(vals[idx-14]/vals[idx-28]-1 if vals[idx-28] else 0.0) - (btc[idx-14]/btc[idx-28]-1 if btc[idx-28] else 0.0)
        acceleration=x14-prev14
        ma20=sma(vals,idx,20); ma50=sma(vals,idx,50); ma90=sma(vals,idx,90)
        trend=100 if ma20 and ma50 and ma90 and vals[idx]>ma20>ma50>ma90 else (70 if ma20 and ma50 and vals[idx]>ma20>ma50 else (45 if ma20 and vals[idx]>ma20 else 15))
        lo=max(1,idx-59)
        ar=[vals[q]/vals[q-1]-1 for q in range(lo,idx+1) if vals[q-1]]
        br=[btc[q]/btc[q-1]-1 for q in range(lo,idx+1) if btc[q-1]]
        corr,beta=corr_beta(ar,br)
        # Convert raw returns into bounded, interpretable component scores.
        rel_score=0.25*clamp(50+x7*250)+0.25*clamp(50+x14*220)+0.25*clamp(50+x30*180)+0.15*clamp(50+x60*120)+0.10*clamp(50+x90*90)
        accel_score=clamp(50+acceleration*350)
        absolute_score=clamp(50+r30*180)
        independence=clamp(50+(0.45-corr)*55)
        score=0.34*rel_score+0.22*accel_score+0.18*trend+0.16*absolute_score+0.10*independence
        return {'symbol':sym,'rel7':x7,'rel14':x14,'rel30':x30,'rel60':x60,'rel90':x90,'acceleration':acceleration,
                'return90':r90,'score':clamp(score),'trend':trend,'correlation':corr}

    radar=[predictive_leadership_at(sym,len(common_dates)-1) for sym in alt_symbols]
    radar=sorted([x for x in radar if x is not None],key=lambda x:x['score'],reverse=True)

    # ALTITUDE 6.3: early accumulation evidence from price structure and volume.
    # All features are causal: they use only candles at or before idx.
    def accumulation_at(sym, idx):
        vals=series[sym]; vols=volume_series.get(sym, [])
        if idx < 65 or len(vols) <= idx: return None
        def ret(n): return vals[idx]/vals[idx-n]-1 if vals[idx-n] else 0.0
        ma20=sma(vals,idx,20); ma50=sma(vals,idx,50)
        prior_ma20=sma(vals,idx-10,20) if idx>=30 else None
        # Range contraction: recent 10-day high-low range relative to preceding 20-day range.
        recent=vals[idx-9:idx+1]; prior=vals[idx-29:idx-9]
        recent_range=(max(recent)-min(recent))/max(sum(recent)/len(recent),1e-12)
        prior_range=(max(prior)-min(prior))/max(sum(prior)/len(prior),1e-12) if prior else recent_range
        compression=clamp(100*(1-min(1.5,recent_range/max(prior_range,1e-9))))
        # Higher-low structure: compare two consecutive swing windows, avoiding future pivots.
        old_low=min(vals[idx-30:idx-15]); new_low=min(vals[idx-14:idx+1])
        higher_lows=100.0 if new_low>old_low*1.005 else (60.0 if new_low>=old_low*0.995 else 10.0)
        recent_vol=sum(vols[idx-19:idx+1])/20.0
        prior_vol=sum(vols[idx-39:idx-19])/20.0 if idx>=39 else recent_vol
        volume_ratio=recent_vol/max(prior_vol,1e-12)
        volume_score=clamp(50+(volume_ratio-1)*45)
        btc_rel=(ret(14)-(btc[idx]/btc[idx-14]-1 if btc[idx-14] else 0.0))
        prev_rel=((vals[idx-14]/vals[idx-28]-1) - (btc[idx-14]/btc[idx-28]-1)) if idx>=28 and btc[idx-28] else 0.0
        relative_trend=clamp(50+btc_rel*250+(btc_rel-prev_rel)*120)
        abs_trend=clamp(50+ret(14)*220)
        ma_score=70.0 if ma20 and ma50 and vals[idx]>ma20>ma50 else (55.0 if ma20 and vals[idx]>ma20 else (40.0 if ma20 and prior_ma20 and ma20>prior_ma20 else 15.0))
        # Reward improving structure, not simply outperforming BTC while falling.
        score=0.22*volume_score+0.20*compression+0.20*higher_lows+0.20*relative_trend+0.18*abs_trend
        if ret(30)<0: score-=min(18,abs(ret(30))*100)
        if vals[idx]<ma20: score-=8
        score=clamp(score)
        if score>=68 and ret(30)>0 and volume_ratio>=1.10 and higher_lows>=60:
            assessment='CONFIRMED WATCH — multiple clues'
        elif score>=55 and ret(30)>=0:
            assessment='EARLY SETUP WATCH'
        elif relative_trend>=60 and ret(30)<0:
            assessment='RELATIVE STRENGTH — PRICE STILL WEAK'
        else:
            assessment='NO CLEAR ACCUMULATION'
        return {'symbol':sym,'score':score,'volume_ratio':volume_ratio,'compression':compression,
                'higher_lows':higher_lows,'relative_trend':relative_trend,'return30':ret(30),'assessment':assessment}

    accumulation=[accumulation_at(sym,len(common_dates)-1) for sym in alt_symbols]
    accumulation=sorted([x for x in accumulation if x is not None],key=lambda x:x['score'],reverse=True)
    accumulation_validation=[]
    # Strictly non-overlapping forward windows; score/rank is computed at signal time.
    for horizon in (14,30):
        selected_returns=[]; basket_returns_f=[]
        for signal_idx in range(100,len(common_dates)-horizon,horizon):
            ranked=[accumulation_at(sym,signal_idx) for sym in alt_symbols]
            ranked=sorted([x for x in ranked if x is not None],key=lambda x:x['score'],reverse=True)
            if not ranked: continue
            chosen=ranked[:3]
            selected_returns.append(sum(series[x['symbol']][signal_idx+horizon]/series[x['symbol']][signal_idx]-1 for x in chosen)/len(chosen))
            basket_returns_f.append(sum(series[z][signal_idx+horizon]/series[z][signal_idx]-1 for z in alt_symbols)/len(alt_symbols))
        if selected_returns:
            excesses=[a-b for a,b in zip(selected_returns,basket_returns_f)]
            mean_excess=sum(excesses)/len(excesses)
            if len(excesses)>1:
                variance=sum((x-mean_excess)**2 for x in excesses)/(len(excesses)-1)
                se=math.sqrt(variance/len(excesses))
            else: se=0.0
            accumulation_validation.append({'horizon':horizon,'windows':len(excesses),
                'selected':sum(selected_returns)/len(selected_returns),'basket':sum(basket_returns_f)/len(basket_returns_f),
                'excess':mean_excess,'positive_rate':100*sum(x>0 for x in excesses)/len(excesses),
                'ci_low':mean_excess-1.96*se,'ci_high':mean_excess+1.96*se})
    predictive_validation=[]
    # Use a fixed 7-day sampling grid and evaluate four forward horizons.
    max_h=60
    first_signal=100
    for horizon in (7,14,30,60):
        picked=[]; basket_vals=[]; baseline_vals=[]; btc_vals=[]
        for signal_idx in range(first_signal,len(common_dates)-max_h,7):
            ranked=[predictive_leadership_at(sym,signal_idx) for sym in alt_symbols]
            ranked=sorted([x for x in ranked if x is not None],key=lambda x:x['score'],reverse=True)
            if not ranked: continue
            selected=ranked[:3]
            selected_ret=[series[x['symbol']][signal_idx+horizon]/series[x['symbol']][signal_idx]-1 for x in selected if series[x['symbol']][signal_idx]>0]
            basket_ret=[series[s][signal_idx+horizon]/series[s][signal_idx]-1 for s in alt_symbols if series[s][signal_idx]>0]
            # Naive benchmark: top three by trailing 30-day absolute return, known at signal time.
            naive=sorted(alt_symbols,key=lambda z: series[z][signal_idx]/series[z][signal_idx-30] if series[z][signal_idx-30] else 0,reverse=True)[:3]
            naive_ret=[series[z][signal_idx+horizon]/series[z][signal_idx]-1 for z in naive if series[z][signal_idx]>0]
            if selected_ret and basket_ret and naive_ret:
                picked.append(sum(selected_ret)/len(selected_ret)); basket_vals.append(sum(basket_ret)/len(basket_ret))
                baseline_vals.append(sum(naive_ret)/len(naive_ret)); btc_vals.append(btc[signal_idx+horizon]/btc[signal_idx]-1)
        if picked:
            avg=lambda a:sum(a)/len(a)
            predictive_validation.append({'horizon':horizon,'windows':len(picked),'leader':avg(picked),'basket':avg(basket_vals),
                'momentum_baseline':avg(baseline_vals),'btc':avg(btc_vals),'excess_basket':avg(picked)-avg(basket_vals),
                'excess_baseline':avg(picked)-avg(baseline_vals),'positive_rate':100*sum(x>0 for x in picked)/len(picked)})

    def simulate(model_scores, start_index=0, end_index=None, gates=None):
        if end_index is None: end_index=len(common_dates)-1
        eq=peak=bench=1.0; dd=0.0; active=False; entry_eq=None
        trs=[]; exposure=0; curve=[{"date":datetime.fromtimestamp(common_dates[start_index],timezone.utc).date().isoformat(),"strategy":1.0,"benchmark":1.0}]
        for k in range(start_index+1,end_index+1):
            sig=model_scores[k-1]
            can_enter=(gates is None or gates[k-1])
            if not active and sig>=entry_score and can_enter:
                active=True; eq*=1-fee; entry_eq=eq
            elif active and sig<exit_score:
                eq*=1-fee
                if entry_eq: trs.append(eq/entry_eq-1)
                active=False; entry_eq=None
            if active: eq*=1+basket_returns[k]; exposure+=1
            bench*=1+basket_returns[k]
            peak=max(peak,eq); dd=max(dd,(peak-eq)/peak if peak else 0)
            curve.append({"date":datetime.fromtimestamp(common_dates[k],timezone.utc).date().isoformat(),"strategy":round(eq,6),"benchmark":round(bench,6)})
        if active and entry_eq: trs.append(eq/entry_eq-1)
        return {"strategy_return":eq-1,"benchmark_return":bench-1,"max_drawdown":dd,"win_rate":100*sum(x>0 for x in trs)/len(trs) if trs else 0,"trades":len(trs),"exposure":100*exposure/max(1,len(common_dates)-1)},curve

    m51,c51=simulate(scores51); m52,c52=simulate(scores); m53,c53=simulate(scores53)
    m54,c54=simulate(scores54,gates=rotation_gates)
    m55,c55=simulate(scores55,gates=gates55)
    m56,c56=simulate(scores56)
    m57,c57=simulate(scores57)
    # 5.8 intentionally retains 5.3 execution rules; the new layer is diagnostic, not an unvalidated trade filter.
    m58,c58=simulate(scores53)
    # 5.9 intentionally keeps 5.3 execution unchanged; leadership is diagnostic.
    m59,c59=simulate(scores53)
    metrics,equity_curve=m59,c59
    comparison=[{"name":"ALTITUDE 5.1 baseline",**m51},{"name":"ALTITUDE 5.2 expanded",**m52},
                {"name":"ALTITUDE 5.3 rotation-aware",**m53},{"name":"ALTITUDE 5.4 fixed gate",**m54},
                {"name":"ALTITUDE 5.5 adaptive gate",**m55},{"name":"ALTITUDE 5.6 regime-aware rotation",**m56},{"name":"ALTITUDE 5.7 rotation-quality model",**m57},
                {"name":"ALTITUDE 5.8 health-separated (5.3 execution)",**m58},
                {"name":"ALTITUDE 5.9 leadership (5.3 execution)",**m59}]
    split=max(65,int((len(common_dates)-1)*0.75))
    oos_rows=[]
    for label,model_scores,gate_series in [("5.3 rotation-aware",scores53,None),("5.4 fixed gate",scores54,rotation_gates),("5.5 adaptive gate",scores55,gates55),("5.6 regime-aware",scores56,None),("5.7 rotation-quality",scores57,None),("5.8 health-separated",scores53,None),("5.9 leadership",scores53,None)]:
        om,_=simulate(model_scores,start_index=split,end_index=len(common_dates)-1,gates=gate_series)
        oos_rows.append({"name":label,**om})

    # Three chronological expanding-window checks, shown for both the 5.3 baseline and 5.6.
    wf_rows=[]
    n=len(common_dates)
    for fold in range(1,4):
        fold_start=max(65,int(n*(0.25*fold)))
        fold_end=min(n-1,int(n*(0.25*(fold+1))))
        if fold_end-fold_start<20: continue
        for model_name,model_scores in [("5.3",scores53),("5.6",scores56),("5.7",scores57),("5.8",scores53),("5.9",scores53)]:
            fm,_=simulate(model_scores,start_index=fold_start,end_index=fold_end)
            wf_rows.append({"model":model_name,"fold":fold,"from":datetime.fromtimestamp(common_dates[fold_start],timezone.utc).date().isoformat(),
                            "to":datetime.fromtimestamp(common_dates[fold_end],timezone.utc).date().isoformat(),**fm})

    latest=components[-1]
    labels=[("Altcoin breadth","breadth"),("Altcoin trend","altcoin_trend"),("ETH/BTC strength","ethbtc"),
            ("Bitcoin trend","bitcoin_trend"),("Breadth persistence","breadth_persistence"),
            ("RSI momentum","rsi_momentum"),("MACD momentum","macd_momentum"),
            ("ADX trend strength (close-only proxy)","adx_trend_strength"),("BTC leadership proxy (not dominance)","btc_leadership_proxy"),("30D absolute altcoin breadth", "absolute_breadth"),("30D relative breadth vs BTC", "relative_breadth"),("Rotation quality", "rotation_quality")]
    latest_score=market_health_scores[-1]
    regime=market_regime
    current={"score":latest_score,"regime":regime,"factors":[{"name":name,"score":(absolute_breadth[-1] if key=="absolute_breadth" else (relative_breadth[-1] if key=="relative_breadth" else (rotation_quality[-1] if key=="rotation_quality" else latest.get(key,50))))} for name,key in labels]}
    latest_assets=[]
    for symbol,vals in series.items():
        change=vals[-1]/vals[-2]-1 if len(vals)>1 and vals[-2] else 0
        latest_assets.append({"symbol":symbol,"close":vals[-1],"change":change})
    rb=relative_breadth[-1]; rp=relative_persistence[-1]; ab=absolute_breadth[-1]; rq=rotation_quality[-1]
    breadth_now=latest.get("breadth",0); trend_now=latest.get("altcoin_trend",0); btc_now=latest.get("bitcoin_trend",50)
    confirmed=(rb>=60 and ab>=50 and relative_persistence14[-1]>=55 and breadth_now>=50 and trend_now>=30)
    if confirmed:
        rotation_state="ROTATION CONFIRMED — relative strength and broad participation are aligned"
    elif false_breakout_flags[-1]:
        rotation_state="POSSIBLE FALSE BREAKOUT — relative strength has not gained broad/momentum confirmation"
    elif rb<40:
        rotation_state="BTC LEADERSHIP / ALT OUTFLOW"
    elif rb>=50 and relative_persistence14[-1]>=50 and ab<50:
        rotation_state="RELATIVE OUTPERFORMANCE ONLY — altcoins are beating BTC, but most are not rising in absolute terms"
    elif rb>=50 and rp>=50:
        rotation_state="ROTATION WATCH — relative strength improving, but broad confirmation is missing"
    else:
        rotation_state="NO CLEAR ROTATION — wait for broader participation"
    rotation_state += " | BTC regime: " + btc_regimes[-1]
    oos_note=f"Holdout starts {datetime.fromtimestamp(common_dates[split],timezone.utc).date().isoformat()}; fixed rules, no parameter fitting."
    return {"current":current,"metrics":metrics,"comparison":comparison,"oos":oos_rows,"oos_note":oos_note,
            "walk_forward":wf_rows,"false_breakout":false_breakout_flags[-1],"adaptive_thresholds":adaptive_thresholds[-1],
            "btc_regime":btc_regimes[-1],"relative_breadth":rb,"absolute_breadth":ab,"relative_persistence_14d":relative_persistence14[-1],"rotation_quality":rq,"rotation_state":rotation_state,"rotation_stage":rotation_stages[-1],
            "market_health_score":latest_health,"market_regime":market_regime,"execution_model":"5.3 rotation-aware control (unchanged benchmark)",
            "leaders":leaders,"leader_validation":leader_validation,"radar":radar,"predictive_validation":predictive_validation,
            "accumulation":accumulation,"accumulation_validation":accumulation_validation,
            "assets":latest_assets,"rotation":latest_rotation,"equity_curve":equity_curve,"asset_count":len(ASSETS),
            "start":datetime.fromtimestamp(common_dates[0],timezone.utc).date().isoformat(),
            "end":datetime.fromtimestamp(common_dates[-1],timezone.utc).date().isoformat()}



PREPUMP_CACHE = {"at": 0, "result": None}
def binance_klines(symbol, interval="5m", limit=1000):
    """Fetch Binance spot OHLCV candles, oldest first, using public data hosts."""
    query = f"/api/v3/klines?symbol={symbol}USDT&interval={interval}&limit={int(limit)}"
    rows = _binance_public_json(query, timeout=20)
    if not isinstance(rows, list):
        raise RuntimeError(f"Binance kline response invalid: {rows}")
    return sorted([(int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5]))
                   for x in rows], key=lambda x: x[0])

def _mean(xs): return sum(xs)/len(xs) if xs else 0.0
def _fingerprint(candles):
    """Features from the 10 completed five-minute candles immediately before a reference time."""
    if len(candles)<10: return None
    w=candles[-10:]; closes=[x[4] for x in w]; highs=[x[2] for x in w]; lows=[x[3] for x in w]; vols=[x[5] for x in w]
    prev_vol=_mean(vols[:5]); recent_vol=_mean(vols[5:]); vr=recent_vol/max(prev_vol,1e-12)
    ranges=[(h-l)/max(c,1e-12) for h,l,c in zip(highs,lows,closes)]
    compression=clamp(100*(1-(max(highs)-min(lows))/max(_mean(closes),1e-12)/0.035))
    hl=sum(1 for i in range(1,len(lows)) if lows[i]>=lows[i-1])/9*100
    resistance=sum(1 for h in highs[-5:] if h>=max(highs[:-5] or highs)*0.995)/5*100
    net=closes[-1]/max(closes[0],1e-12)-1
    green=sum(1 for x in w if x[4]>x[1])/10*100
    # Capped/log-scaled volume ratio avoids one extreme print dominating.
    return {"volume_ratio":vr,"compression":compression,"higher_lows":hl,"resistance_pressure":resistance,
            "net_change":net,"green_share":green,"range_mean":_mean(ranges)}

def _similarity(a,b):
    # Distances are bounded feature comparisons, not calibrated probabilities.
    scales={"volume_ratio":3.0,"compression":100.0,"higher_lows":100.0,"resistance_pressure":100.0,"net_change":0.025,"green_share":100.0,"range_mean":0.025}
    dist=0.0
    for k,scale in scales.items():
        av=max(0.0,min(5.0,a[k])) if k=="volume_ratio" else a[k]
        bv=max(0.0,min(5.0,b[k])) if k=="volume_ratio" else b[k]
        dist += min(1.0,abs(av-bv)/scale)
    return max(0.0,100.0*(1.0-dist/len(scales)))

def build_prepump_radar(limit=20):
    now=time.time()
    if PREPUMP_CACHE["result"] and now-PREPUMP_CACHE["at"]<180:
        return PREPUMP_CACHE["result"]
    symbols,turnover,error=discover_binance_universe(force=False)
    scan=[x for x in symbols if x not in ("BTC","ETH")][:max(5,min(30,int(limit)))]
    rows=[]; event_count=0; scanned=0; errors=[]
    for base in scan:
        try:
            candles=binance_klines(base,"5m",1000)
            if len(candles)<300: continue
            scanned+=1
            # Detect 24-hour +40% expansions using only completed candles.
            event_fps=[]
            lookback=288
            # Sample at most every 3 candles to limit duplicate overlapping events.
            for i in range(10,len(candles)-lookback,3):
                start=candles[i-1][4]
                future=max(x[2] for x in candles[i:i+lookback])
                gain=future/max(start,1e-12)-1
                if gain>=0.40:
                    fp=_fingerprint(candles[i-10:i])
                    if fp:
                        event_fps.append(fp); event_count+=1
            current=_fingerprint(candles[-10:])
            if not current: continue
            sims=sorted((_similarity(current,x) for x in event_fps),reverse=True)
            # Similarity is only meaningful where at least one historical event exists.
            similarity=sims[0] if sims else 0.0
            if not sims: continue
            assessment=("HIGH PATTERN RESEMBLANCE" if similarity>=80 else "MODERATE RESEMBLANCE" if similarity>=65 else "WEAK RESEMBLANCE")
            # Avoid describing a match as bullish when the 50-minute price move is already extended.
            if current["net_change"]>0.035: assessment += " · ALREADY EXTENDED"
            rows.append({"symbol":base,"similarity":similarity,"volume_ratio":current["volume_ratio"],
                         "compression":current["compression"],"higher_lows":current["higher_lows"],
                         "resistance_pressure":current["resistance_pressure"],"examples":len(sims),"assessment":assessment})
        except Exception as exc:
            errors.append(base+": "+str(exc))
        time.sleep(0.08)
    rows.sort(key=lambda x:(x["similarity"],x["volume_ratio"]),reverse=True)
    result={"scanned":scanned,"events":event_count,"matches":rows[:15],
            "message":"Pattern matches are research candidates only; verify liquidity and price structure manually.",
            "limitations":"Historical events are detected from the latest 1,000 five-minute Binance spot candles per asset (roughly 3.5 days), so this is an initial sample, not a comprehensive multi-year pump database. A 40% move is measured as maximum high within the next 24 hours from the pre-event close; overlapping event windows may occur. Similarity is not a calibrated probability. This scan uses completed candles and no future data for current matches.",
            "warnings":errors[:8]}
    PREPUMP_CACHE.update({"at":now,"result":result})
    return result


RELATIVE_STRENGTH_CACHE = {"at": 0, "result": None}
RELATIVE_STRENGTH_LOCK = threading.Lock()

def discover_top100_altcoins():
    """Return up to 100 liquid Binance USDT spot altcoins, ranked by 24h quote volume."""
    info = _binance_public_json("/api/v3/exchangeInfo", timeout=25)
    tickers = _binance_public_json("/api/v3/ticker/24hr", timeout=25)
    eligible = set()
    for item in info.get("symbols", []):
        base = str(item.get("baseAsset", "")).upper()
        if (item.get("status") == "TRADING" and item.get("quoteAsset") == "USDT"
            and base and base != "BTC" and base not in STABLE_BASES
            and not any(base.endswith(x) for x in LEVERAGED_MARKERS)):
            eligible.add(base)
    turnover = {}
    for item in tickers if isinstance(tickers, list) else []:
        symbol = str(item.get("symbol", ""))
        if symbol.endswith("USDT"):
            base = symbol[:-4]
            if base in eligible:
                try: turnover[base] = float(item.get("quoteVolume", 0) or 0)
                except (TypeError, ValueError): pass
    return sorted(turnover, key=turnover.get, reverse=True)[:100]

def one_year_binance_return(base):
    candles = binance_klines(base, "1d", 370)
    if len(candles) < 350:
        raise RuntimeError("insufficient daily history")
    # Use the close about 365 calendar days ago and the latest completed daily close.
    closes = [x[4] for x in candles]
    old = closes[-366] if len(closes) >= 366 else closes[0]
    latest = closes[-1]
    if old <= 0: raise RuntimeError("invalid historical close")
    return latest / old - 1.0

def build_relative_strength():
    now = time.time()
    with RELATIVE_STRENGTH_LOCK:
        cached = RELATIVE_STRENGTH_CACHE.get("result")
        if cached and now - RELATIVE_STRENGTH_CACHE.get("at", 0) < 3600:
            return cached
    symbols = discover_top100_altcoins()
    if len(symbols) < 20:
        raise RuntimeError("Fewer than 20 eligible Binance USDT altcoins were discovered")
    # Fetch BTC and the altcoin universe in parallel, while keeping request concurrency modest.
    from concurrent.futures import ThreadPoolExecutor, as_completed
    returns, errors = {}, []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(one_year_binance_return, sym): sym for sym in ["BTC"] + symbols}
        for future in as_completed(futures):
            sym = futures[future]
            try: returns[sym] = future.result()
            except Exception as exc: errors.append(sym + ": " + str(exc))
    if "BTC" not in returns:
        raise RuntimeError("BTC one-year Binance daily history unavailable")
    btc = returns["BTC"]
    measured = [{"symbol": sym, "return_1y": ret, "excess_vs_btc": ret - btc}
                for sym, ret in returns.items() if sym != "BTC"]
    if len(measured) < 20:
        raise RuntimeError("Only " + str(len(measured)) + " altcoins had sufficient one-year history")
    beating = sum(1 for x in measured if x["return_1y"] > btc)
    positive = sum(1 for x in measured if x["return_1y"] > 0)
    breadth = beating / len(measured) * 100.0
    positive_breadth = positive / len(measured) * 100.0
    if breadth >= 57:
        signal = "STRONG RELATIVE BREADTH — 57%+"
    elif breadth >= 50:
        signal = "BROAD ALTCOIN LEADERSHIP — ABOVE 50%"
    elif breadth >= 45:
        signal = "IMPROVING — ABOVE 45% CEILING"
    else:
        signal = "WEAK — BELOW 45%"
    leaders = sorted(measured, key=lambda x: x["excess_vs_btc"], reverse=True)[:10]
    result = {"relative_breadth": breadth, "positive_breadth": positive_breadth,
              "beating_btc": beating, "measured": len(measured), "btc_return_1y": btc,
              "signal": signal, "leaders": leaders,
              "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
              "method": "Relative Altcoin Strength = share of the top 100 liquid Binance USDT spot altcoins with a 1-year return greater than BTC's 1-year return.",
              "note": "BTC-relative breadth can rise while altcoins are still falling if they fall less than BTC. Compare it with positive absolute breadth and BTC's return. 45% and 50% are reference thresholds from the supplied Telegram post, not validated buy/sell triggers.",
              "warnings": errors[:10]}
    with RELATIVE_STRENGTH_LOCK:
        RELATIVE_STRENGTH_CACHE.update({"at": now, "result": result})
    return result


# Multi-timeframe early-reversal divergence intelligence.
def _rsi_series(closes, period=14):
    out=[None]*len(closes)
    if len(closes)<=period:return out
    gains=[];losses=[]
    for i in range(1,len(closes)):
        d=closes[i]-closes[i-1];gains.append(max(d,0.0));losses.append(max(-d,0.0))
        if i>=period:
            ag=sum(gains[i-period:i])/period;al=sum(losses[i-period:i])/period
            out[i]=100.0 if al==0 and ag>0 else (50.0 if al==0 else 100.0-(100.0/(1.0+ag/al)))
    return out

def _macd_hist_series_fast(closes):
    n=len(closes);out=[None]*n
    if n<35:return out
    def ema(period):
        a=2.0/(period+1);vals=[None]*n;v=sum(closes[:period])/period;vals[period-1]=v
        for i in range(period,n):v=a*closes[i]+(1-a)*v;vals[i]=v
        return vals
    e12,e26=ema(12),ema(26);macd=[None]*n
    for i in range(25,n):macd[i]=e12[i]-e26[i]
    valid=[macd[i] for i in range(n) if macd[i] is not None]
    if len(valid)<9:return out
    sig=sum(valid[:9])/9;alpha=2/10;seen=0
    for i in range(n):
        if macd[i] is None:continue
        if seen>=9:sig=alpha*macd[i]+(1-alpha)*sig
        out[i]=macd[i]-sig;seen+=1
    return out

def _confirmed_lows(values,left=3,right=3):
    piv=[]
    for i in range(left,len(values)-right):
        v=values[i]
        if v is None:continue
        window=values[i-left:i+right+1]
        if all(x is not None for x in window) and v==min(window) and sum(1 for x in window if x==v)==1:piv.append(i)
    return piv

def _divergence_pair(lows,indicator,a,b,min_rise=0.0):
    if b-a<5 or lows[a]<=0 or indicator[a] is None or indicator[b] is None:return None
    price_change=lows[b]/lows[a]-1.0;indicator_change=indicator[b]-indicator[a]
    if price_change<=-0.001 and indicator_change>=min_rise:
        return {"signal":True,"first_low":a,"second_low":b,"price_change_pct":price_change*100,
                "indicator_first":indicator[a],"indicator_second":indicator[b],"indicator_change":indicator_change}
    return None

def _forming_pair(lows,indicator,confirmed_pivots,min_rise=0.0):
    # Candidate trough is deliberately provisional: it has fewer than 3 right-side candles.
    if len(lows)<45 or not confirmed_pivots:return None
    last=confirmed_pivots[-1];n=len(lows)
    candidates=[i for i in range(max(last+5,n-5),n-1)]
    if not candidates:return None
    b=min(candidates,key=lambda i:lows[i]);a=last
    if b-a<5 or lows[a]<=0 or indicator[a] is None or indicator[b] is None:return None
    price_change=lows[b]/lows[a]-1.0;indicator_change=indicator[b]-indicator[a]
    if price_change<=-0.001 and indicator_change>=min_rise:
        return {"signal":True,"first_low":a,"second_low":b,"price_change_pct":price_change*100,
                "indicator_first":indicator[a],"indicator_second":indicator[b],"indicator_change":indicator_change}
    return None

def divergence_for_market(base,timeframe):
    pair=base+"USDT"
    rows=_binance_public_json("/api/v3/klines?symbol="+pair+"&interval="+timeframe+"&limit=260",timeout=18)
    if not isinstance(rows,list) or len(rows)<50:raise RuntimeError("insufficient candles")
    rows=rows[:-1]  # Exclude the still-forming candle.
    opens=[float(x[1]) for x in rows];highs=[float(x[2]) for x in rows];lows=[float(x[3]) for x in rows]
    closes=[float(x[4]) for x in rows];volumes=[float(x[5]) for x in rows]
    rsi_values=_rsi_series(closes);macd_values=_macd_hist_series_fast(closes)
    pivots=_confirmed_lows(lows)
    rsi_sig=macd_sig=rsi_form=macd_form=None
    # If a later higher low has already formed, evaluate the preceding lower-low pair.
    div_a,div_b=(pivots[-3],pivots[-2]) if len(pivots)>=3 and lows[pivots[-1]]>lows[pivots[-2]] else ((pivots[-2],pivots[-1]) if len(pivots)>=2 else (None,None))
    if div_a is not None:
        rsi_sig=_divergence_pair(lows,rsi_values,div_a,div_b,2.0)
        macd_sig=_divergence_pair(lows,macd_values,div_a,div_b,0.0)
    if not (rsi_sig or macd_sig):
        rsi_form=_forming_pair(lows,rsi_values,pivots,2.0)
        macd_form=_forming_pair(lows,macd_values,pivots,0.0)
    confirmed=bool(rsi_sig or macd_sig);forming=bool(rsi_form or macd_form)
    idx=len(closes)-1;sma20=sum(closes[-20:])/20.0
    rsi_up=bool(rsi_values[idx] is not None and rsi_values[idx-3] is not None and rsi_values[idx]>rsi_values[idx-3])
    macd_up=bool(macd_values[idx] is not None and macd_values[idx-3] is not None and macd_values[idx]>macd_values[idx-3])
    momentum_count=int(rsi_up)+int(macd_up)
    momentum="RSI + MACD improving" if momentum_count==2 else "RSI improving" if rsi_up else "MACD improving" if macd_up else "Not improving"
    recent=_mean(volumes[-20:]);prior=_mean(volumes[-40:-20]);volume_ratio=recent/max(prior,1e-12)
    later=[i for i in pivots if confirmed and i>div_b]
    higher_low=bool(later and lows[later[-1]]>lows[div_b])
    falling=closes[-1]<closes[-6] and closes[-1]<sma20
    if confirmed:
        stage="REVERSAL DEVELOPING" if higher_low and momentum_count==2 and volume_ratio>=1.10 else "MOMENTUM SHIFT" if momentum_count==2 else "EARLY WARNING"
    elif forming:stage="FORMING"
    else:stage=None
    return {"signal":confirmed,"forming":forming,"rsi":bool(rsi_sig),"macd":bool(macd_sig),
            "rsi_forming":bool(rsi_form),"macd_forming":bool(macd_form),"stage":stage,
            "rsi_detail":rsi_sig,"macd_detail":macd_sig,"candles":len(closes),
            "momentum":momentum,"rsi_improving":rsi_up,"macd_improving":macd_up,
            "higher_low":higher_low,"volume_ratio":volume_ratio,"price_trend":"Falling" if falling else ("Above SMA20" if closes[-1]>=sma20 else "Below SMA20"),
            "below_sma20":closes[-1]<sma20,"last_close":closes[-1],
            "last_closed":datetime.fromtimestamp(int(rows[-1][0])/1000,timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}

def _mean(xs):return sum(xs)/len(xs) if xs else 0.0

def build_divergence_scan(force=False):
    now=time.time()
    with DIVERGENCE_LOCK:
        if not force and DIVERGENCE_CACHE["result"] and now-DIVERGENCE_CACHE["at"]<300:return DIVERGENCE_CACHE["result"]
    symbols,_,_=discover_binance_universe(force=False);symbols=[x for x in symbols if x not in ("USDT",)]
    from concurrent.futures import ThreadPoolExecutor,as_completed
    results={s:{} for s in symbols};warnings=[];completed=0
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures={pool.submit(divergence_for_market,s,t):(s,t) for s in symbols for t in DIVERGENCE_TIMEFRAMES}
        for future in as_completed(futures):
            sym,tf=futures[future]
            try:results[sym][tf]=future.result();completed+=1
            except Exception as exc:
                results[sym][tf]={"signal":False,"forming":False,"rsi":False,"macd":False,"error":str(exc)}
                if len(warnings)<20:warnings.append(sym+" "+tf+": "+str(exc))
    rows=[];discoveries=[];stage_counts={"FORMING":0,"EARLY WARNING":0,"MOMENTUM SHIFT":0,"REVERSAL DEVELOPING":0}
    for sym in symbols:
        tfs=results[sym];count=sum(1 for v in tfs.values() if v.get("signal"))
        rows.append({"symbol":sym,"count":count,"timeframes":tfs})
        for tf,v in tfs.items():
            if not (v.get("signal") or v.get("forming")):continue
            stage=v.get("stage") or "FORMING";stage_counts[stage]=stage_counts.get(stage,0)+1
            discoveries.append({"symbol":sym,"timeframe":tf,"stage":stage,"rsi":v.get("rsi") or v.get("rsi_forming"),
                "macd":v.get("macd") or v.get("macd_forming"),"momentum":v.get("momentum","Not improving"),
                "higher_low":v.get("higher_low",False),"volume_ratio":v.get("volume_ratio",0),
                "price_trend":v.get("price_trend","Unknown"),"below_sma20":v.get("below_sma20",False),
                "price_change_pct":((v.get("rsi_detail") or v.get("macd_detail") or {}).get("price_change_pct"))})
    stage_order={"REVERSAL DEVELOPING":0,"MOMENTUM SHIFT":1,"EARLY WARNING":2,"FORMING":3}
    discoveries.sort(key=lambda x:(stage_order.get(x["stage"],9),-(int(x["rsi"])+int(x["macd"])), -x["volume_ratio"],x["symbol"]))
    total=sum(x["count"] for x in rows);forming_count=sum(1 for a in discoveries if a["stage"]=="FORMING")
    result={"timeframes":DIVERGENCE_TIMEFRAMES,"rows":rows,"discoveries":discoveries,
        "discoveries_count":len(discoveries),"stage_counts":stage_counts,"scanned":len(symbols),
        "total_signals":total,"forming_signals":forming_count,
        "coins_with_signals":sum(1 for x in rows if x["count"]),"completed_checks":completed,
        "updated":datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "method":"FORMING = provisional trough with fewer than three right-side candles; it can disappear. CONFIRMED = lower price swing low with higher RSI low (+2 points) or higher MACD histogram low, using three-left/three-right pivots on completed candles. Momentum shift requires both RSI and MACD to improve over three bars. Reversal developing additionally requires a later confirmed higher price low and recent 20-bar volume at least 1.10x the prior 20-bar average. SMA20 is context only and never blocks discovery. Volume is base-volume activity proxy, not verified dollar flow.",
        "warnings":warnings}
    with DIVERGENCE_LOCK:DIVERGENCE_CACHE.update({"at":now,"result":result})
    return result


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/health":
            self.send_json(200, {"service": APP_NAME + " backend", "status": "ok", "modules": ["ALTITUDE AI 7.3", "One-year Relative Altcoin Strength breadth", "Binance USDT market discovery", "Early accumulation and capital rotation", "Pre-pump behaviour radar", "Multi-timeframe RSI/MACD bullish divergence radar"]})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        route = urlparse(self.path).path
        if route == "/api/relative-strength":
            try:
                self.send_json(200, build_relative_strength())
            except Exception as exc:
                self.send_json(503, {"error": str(exc)})
            return
        if route == "/api/divergence":
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length>10000: raise ValueError("Request too large")
                body=self.rfile.read(length) if length else b"{}"
                options=json.loads(body.decode("utf-8"))
                self.send_json(200,build_divergence_scan(force=bool(options.get("refresh",False))))
            except Exception as exc:
                self.send_json(503,{"error":str(exc)})
            return
        if route == "/api/prepump":
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length>10000: raise ValueError("Request too large")
                body=self.rfile.read(length) if length else b"{}"
                options=json.loads(body.decode("utf-8"))
                self.send_json(200, build_prepump_radar(options.get("limit",20)))
            except Exception as exc:
                self.send_json(400,{"error":str(exc)})
            return
        if route != "/api/backtest":
            self.send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 10000:
                raise ValueError("Request too large")
            body = self.rfile.read(length) if length else b"{}"
            options = json.loads(body.decode("utf-8"))
            days = int(options.get("days", 730))
            days = max(180, min(days, 1095))
            entry = float(options.get("entry", 65))
            exit_score = float(options.get("exit", 45))
            if not (0 <= exit_score < entry <= 100):
                raise ValueError("Entry score must be greater than exit score; both must be between 0 and 100.")

            end_ts = int(datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
            start_ts = end_ts - days * 86400
            price_data, errors = {}, []
            try:
                selected_assets, binance_turnover, binance_error = discover_binance_universe(force=True)
                universe_source = "Binance live USDT spot markets; 24h quote volume >= $5M"
            except Exception as exc:
                selected_assets, binance_turnover = list(ASSETS), {}
                binance_error = str(exc)
                universe_source = "STATIC FALLBACK — Binance discovery unavailable"
                errors.append("Binance discovery: " + binance_error)
            for symbol in selected_assets:
                try:
                    price_data[symbol] = history(symbol, start_ts, end_ts)
                except Exception as exc:
                    errors.append(f"{symbol}: historical Binance candles unavailable ({exc})")

            if len(price_data) < 8:
                detail = " | ".join(errors[:8])
                raise RuntimeError(f"Only {len(price_data)} assets retrieved; need at least 8. {detail}")

            # Require BTC and ETH; if either is missing, the composite model cannot be calculated.
            if "BTC" not in price_data or "ETH" not in price_data:
                raise RuntimeError("BTC and ETH history are required. " + " | ".join(errors[:6]))

            result = calculate_model(price_data, entry, exit_score)
            result["asset_count"] = len(selected_assets)
            result["universe_source"] = universe_source
            result["binance_min_turnover_usd"] = BINANCE_MIN_TURNOVER_USD
            result["binance_turnover"] = {k: binance_turnover.get(k, 0) for k in price_data}
            result["warnings"] = errors
            self.send_json(200, result)
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"{APP_NAME} listening on port {PORT}", flush=True)
    server.serve_forever()
