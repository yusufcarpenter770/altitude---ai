#!/usr/bin/env python3
"""ALTITUDE AI 7.4 — early sweep divergence and candle-behaviour radar.
Scans Binance USDT spot markets for regular bullish RSI/MACD divergence.
"""
import json
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

APP_NAME = "ALTITUDE AI 7.4"
DIVERGENCE_TIMEFRAMES = ["1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"]
DIVERGENCE_CACHE = {"at": 0, "result": None}
DIVERGENCE_LOCK = threading.Lock()
PORT = int(os.environ.get("PORT", "10000"))
DATA_HOSTS = ["https://data-api.binance.vision", "https://api.binance.com"]
CACHE_LOCK = threading.Lock()
STABLE_BASES = {"USDT", "USDC", "BUSD", "DAI", "FDUSD", "TUSD", "USDE", "USDD", "EUR", "BRZ"}
LEVERAGED_MARKERS = ("2L", "2S", "3L", "3S", "5L", "5S", "UP", "DOWN", "BULL", "BEAR")
BINANCE_PAGE_SIZE = 20
EXCLUDED_NONCRYPTO_BASES = {"NVDAB", "GOOGLB", "MSTRB", "INTCB", "SOXSB", "SOXLB", "MUB"}
BINANCE_CACHE = {"at": 0, "symbols": [], "turnover": {}, "error": None}

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#08111f"><title>ALTITUDE AI 7.4 — Early Sweep Radar</title>
<style>
:root{color-scheme:dark;--bg:#07101d;--panel:#101d2e;--panel2:#14243a;--line:#263b55;--muted:#91a5bd;--text:#f1f6fc;--cyan:#63e1ed;--mint:#5be0ae;--gold:#f5c96b;--red:#ff8585;--shadow:0 16px 42px #0005}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:radial-gradient(ellipse at 15% -10%,#15365a 0,transparent 36%),radial-gradient(ellipse at 100% 10%,#123a3d 0,transparent 28%),var(--bg);color:var(--text);font:14px/1.55 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Arial,sans-serif;min-height:100vh}
main{max-width:1380px;margin:auto;padding:26px 20px 60px}.top{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:24px}.brandline{display:flex;align-items:center;gap:13px}.logo{width:46px;height:46px;border-radius:15px;display:grid;place-items:center;background:linear-gradient(135deg,#64e4ef,#38a9b8);color:#06121e;font-size:23px;font-weight:950;box-shadow:0 8px 24px #40cddd33}.brand{font-size:25px;line-height:1.1;font-weight:900;letter-spacing:-.8px}.brand span{color:var(--cyan)}.tag{color:var(--muted);font-size:10px;letter-spacing:1.35px;font-weight:750;margin-top:6px}.health{display:flex;align-items:center;gap:9px;padding:9px 13px;border:1px solid #285047;background:#102a2b;border-radius:999px;color:#a4f2d1;font-size:11px;font-weight:850;letter-spacing:.5px}.dot{width:8px;height:8px;border-radius:50%;background:var(--mint);box-shadow:0 0 12px var(--mint)}
.hero{position:relative;overflow:hidden;border:1px solid #29435d;border-radius:22px;padding:24px;background:linear-gradient(120deg,#132b43 0%,#12243a 55%,#102b34 100%);box-shadow:var(--shadow);margin-bottom:16px}.hero:after{content:"";position:absolute;width:240px;height:240px;border-radius:50%;right:-80px;top:-135px;background:#5de1ed13;filter:blur(2px)}.eyebrow{font-size:10px;letter-spacing:1.5px;color:var(--cyan);font-weight:850}.hero h1{font-size:clamp(23px,4vw,34px);letter-spacing:-1px;line-height:1.12;margin:8px 0}.hero p{margin:0;color:#b6c7d9;max-width:720px;font-size:13px}.hero-actions{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:20px}.button{border:0;border-radius:12px;padding:13px 19px;background:linear-gradient(135deg,#72e7ef,#4cc7d5);color:#06131d;font-weight:900;font-size:12px;letter-spacing:.35px;cursor:pointer;box-shadow:0 8px 22px #4acbd633;transition:transform .15s,filter .15s}.button:hover{transform:translateY(-1px);filter:brightness(1.06)}.button:disabled{opacity:.6;cursor:wait;transform:none}.toggle{display:flex;align-items:center;gap:9px;color:#d2deeb;font-size:12px;padding:9px 12px;background:#ffffff09;border:1px solid #ffffff16;border-radius:11px}.toggle input{accent-color:var(--cyan);width:16px;height:16px}.status{margin-top:14px;color:#b8c8d9;font-size:12px;line-height:1.6}.status strong{color:var(--text)}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:0 0 16px}.stat{background:linear-gradient(145deg,#132238,#101b2b);border:1px solid var(--line);border-radius:16px;padding:15px 17px;min-width:0}.stat-label{color:var(--muted);font-size:10px;font-weight:800;letter-spacing:1px;text-transform:uppercase}.stat-value{font-size:25px;font-weight:900;letter-spacing:-.7px;margin-top:4px}.stat-hint{font-size:10px;color:#8196ad;margin-top:1px}
.card{background:linear-gradient(155deg,#122137,#0f1a2a);border:1px solid var(--line);border-radius:19px;padding:19px;margin:14px 0;box-shadow:0 10px 28px #0002}.section-head{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:14px}.title{font-size:17px;font-weight:850;letter-spacing:-.25px;margin:0}.desc{color:var(--muted);font-size:11px;margin-top:3px}.table-tools{display:flex;align-items:center;gap:9px;flex-wrap:wrap}.search{width:min(220px,55vw);background:#0a1524;color:var(--text);border:1px solid #2a405b;border-radius:10px;padding:9px 11px;outline:none;font:inherit;font-size:11px}.search:focus{border-color:var(--cyan);box-shadow:0 0 0 3px #63e1ed18}.table-wrap{overflow:auto;border:1px solid #263950;border-radius:12px;scrollbar-color:#3b5875 #101c2c;scrollbar-width:thin}table{width:100%;border-collapse:separate;border-spacing:0;font-size:11px;min-width:930px}td,th{text-align:center;padding:11px 9px;border-bottom:1px solid #22344a;white-space:nowrap}th{position:sticky;top:0;background:#17283e;color:#9fb3c9;font-size:10px;letter-spacing:.4px;z-index:2}td:first-child,th:first-child{position:sticky;left:0;text-align:left;background:#14243a;z-index:3;font-weight:850}th:first-child{background:#1a2d45}tbody tr:hover td{background-color:#1a2b40}tbody tr:last-child td{border-bottom:0}.positive{color:var(--mint);font-weight:750}.score{font-weight:900;color:var(--cyan)}.stage{color:var(--gold);font-weight:800}.pill{display:inline-block;padding:4px 8px;border-radius:7px;background:#1a3443;color:#8ee8d0;font-size:9px;font-weight:850}.muted-cell{color:#53677f}.foot{font-size:10px;color:#8195ad;line-height:1.7;margin:18px 4px 0}.legend{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 0}.legend span{border:1px solid #2b4058;background:#0d1928;border-radius:8px;padding:6px 9px;color:#a9bbce;font-size:10px}.legend b{color:var(--mint)}.empty{color:#8fa4ba;text-align:center;padding:25px!important}
@media(max-width:760px){main{padding:17px 11px 42px}.top{margin-bottom:16px}.logo{width:40px;height:40px}.brand{font-size:22px}.tag{font-size:9px;letter-spacing:.8px}.hero{padding:19px 16px;border-radius:17px}.hero-actions{align-items:stretch}.button{width:100%}.toggle{width:100%}.stats{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.stat{padding:12px}.stat-value{font-size:22px}.card{padding:13px 10px;border-radius:15px}.section-head{align-items:flex-start}.table-tools{width:100%}.search{width:100%}table{font-size:10px}td,th{padding:10px 8px}}
@media(min-width:761px){.hero{padding:29px 30px}.table-wrap{max-height:660px}.stage-wrap{max-height:700px}}
</style></head><body><main>
<header class="top"><div class="brandline"><div class="logo">A</div><div><div class="brand">ALTITUDE <span>AI</span> 7.4</div><div class="tag">MULTI-TIMEFRAME DIVERGENCE · EARLY REVERSAL RESEARCH</div></div></div><div class="health"><i class="dot"></i><span id="health">CONNECTING…</span></div></header>
<section class="hero"><div class="eyebrow">MARKET RESEARCH / LIVE RADAR</div><h1>Spot the shift before the move.</h1><p>Track early bullish divergence and dual-line MACD confirmation within 3–4 candles after a liquidity sweep, across 15 timeframes. Treat every result as research evidence—not an automatic trade signal.</p><div class="hero-actions"><button class="button" id="runDivergence">↻ &nbsp; RUN DIVERGENCE SCAN</button><label class="toggle"><input type="checkbox" id="onlyBullish" checked> Show only coins with bullish divergence</label></div><div class="status" id="divStatus">Ready when you are. Run a scan to check confirmed bullish divergence across 15 timeframes.</div></section>
<section class="stats"><div class="stat"><div class="stat-label">Markets scanned</div><div class="stat-value" id="statMarkets">—</div><div class="stat-hint">Binance USDT spot</div></div><div class="stat"><div class="stat-label">Bullish signals</div><div class="stat-value" id="statSignals">—</div><div class="stat-hint">Across all timeframes</div></div><div class="stat"><div class="stat-label">Coins with signals</div><div class="stat-value" id="statCoins">—</div><div class="stat-hint">At least one confirmed signal</div></div><div class="stat"><div class="stat-label">Timeframes</div><div class="stat-value" id="statTF">15</div><div class="stat-hint">From 1 minute to 1 month</div></div></section>
<section class="card"><div class="section-head"><div><h2 class="title">Divergence overview</h2><div class="desc">Cells show confirmed or forming RSI/MACD bullish divergence.</div></div><div class="table-tools"><input class="search" id="coinSearch" type="search" placeholder="Find a coin…" aria-label="Find a coin"></div></div><div class="table-wrap"><table><thead><tr><th>Coin</th><th>1m</th><th>3m</th><th>5m</th><th>15m</th><th>30m</th><th>1h</th><th>2h</th><th>4h</th><th>6h</th><th>8h</th><th>12h</th><th>1D</th><th>3D</th><th>1W</th><th>1M</th><th>TFs</th><th>Confluence</th></tr></thead><tbody id="divRows"><tr><td class="empty" colspan="18">Your scan results will appear here.</td></tr></tbody></table></div><div class="table-tools" style="justify-content:space-between;margin-top:12px"><button class="button" id="prevPage" disabled>← PREVIOUS 20</button><strong id="pageInfo" class="desc">Market page —</strong><button class="button" id="nextPage" disabled>NEXT 20 →</button></div><div class="legend"><span><b>RSI</b> · Relative strength divergence</span><span><b>MACD</b> · Momentum divergence</span><span>— · No confirmed signal</span></div><div class="desc" id="divNote" style="margin-top:13px">Regular bullish divergence: price makes a lower swing low while RSI or MACD histogram makes a higher low. Candle behaviour tracks lower-wick rejection, bearish candle frequency, range compression and volume shifts. Forming signals are provisional.</div></section>
<section class="card"><div class="section-head"><div><h2 class="title">Liquidity sweep + dual-line MACD divergence</h2><div class="desc">Price sweeps beneath a prior swing low and reclaims it, while both DIF and DEA hold higher lows.</div></div></div><div class="table-wrap"><table style="min-width:780px"><thead><tr><th>Coin</th><th>Timeframe</th><th>Prior low</th><th>Sweep low</th><th>Sweep %</th><th>DIF higher low</th><th>DEA higher low</th><th>Sweep candle</th></tr></thead><tbody id="dualMacdRows"><tr><td class="empty" colspan="8">Run a scan to find this exact pattern.</td></tr></tbody></table></div><div class="desc" style="margin-top:10px">This is a distinct high-priority research pattern. It requires a completed candle to wick below and close back above the prior confirmed low, plus higher DIF and DEA troughs. It is not a guarantee of reversal.</div></section>
<section class="card"><div class="section-head"><div><h2 class="title">Divergence stage classification</h2><div class="desc">See whether momentum is improving and whether price structure has started to confirm.</div></div></div><div class="table-wrap stage-wrap"><table style="min-width:850px"><thead><tr><th>Coin</th><th>Timeframe</th><th>Stage</th><th>Momentum</th><th>Higher low</th><th>Volume ratio</th><th>Price trend</th><th>Price vs SMA20</th><th>Candle behaviour</th></tr></thead><tbody id="divStages"><tr><td class="empty" colspan="9">Run a scan to classify divergence signals.</td></tr></tbody></table></div><div class="legend"><span><b>FORMING</b> · Provisional trough</span><span><b>EARLY WARNING</b> · Divergence detected</span><span><b>MOMENTUM SHIFT</b> · Momentum improving</span><span><b>REVERSAL DEVELOPING</b> · Structure and volume confirm</span></div></section>
<div class="foot">Research tool only. Confluence is an evidence score, not a reversal probability or trade instruction. Timeframe groups limit double-counting of correlated signals. Data: Binance USDT spot. Verify contract availability and liquidity before trading.</div>
</main><script>
const $=id=>document.getElementById(id);let currentPage=1;async function health(){try{let r=await fetch('/api/health',{cache:'no-store'}),j=await r.json();$('health').textContent=j.status==='ok'?'BACKEND ONLINE':'BACKEND ISSUE'}catch(e){$('health').textContent='BACKEND OFFLINE'}}
function render(j){let tfs=j.timeframes||[],query=($('coinSearch').value||'').trim().toUpperCase(),rows=(j.rows||[]).filter(a=>(!$('onlyBullish').checked||a.count>0||Object.values(a.timeframes||{}).some(x=>x&&x.forming))&&(!query||a.symbol.toUpperCase().includes(query)));$('statMarkets').textContent=(j.market_range_start||0)+'–'+(j.market_range_end||0)+' / '+(j.total_markets||j.scanned||'—');$('pageInfo').textContent='Page '+j.page+' of '+j.total_pages+' · markets '+j.market_range_start+'–'+j.market_range_end+' / '+j.total_markets;$('prevPage').disabled=j.page<=1;$('nextPage').disabled=j.page>=j.total_pages;$('statSignals').textContent=(j.total_signals??0)+' / '+(j.forming_signals??0)+' forming';$('statCoins').textContent=j.coins_with_signals??'—';$('statTF').textContent=tfs.length||15;$('divRows').innerHTML=rows.map(a=>'<tr><td><b>'+a.symbol+'</b></td>'+tfs.map(t=>{let x=a.timeframes[t],v=x&&(x.signal||x.forming)?(x.forming&&!x.signal?'FORMING':(x.liquidity_sweep_macd?'SWEEP + DIF/DEA':((x.rsi&&x.macd)?'RSI + MACD':x.rsi?'RSI':'MACD'))):'—';return '<td class="'+(x&&(x.signal||x.forming)?'positive':'muted-cell')+'">'+v+'</td>'}).join('')+'<td>'+a.count+'/'+tfs.length+'</td><td class="score">'+a.confluence_score+'/100</td></tr>').join('')||'<tr><td class="empty" colspan="18">No coins match this view.</td></tr>';
let dual=[];for(let a of rows)for(let t of tfs){let x=a.timeframes[t];if(x&&x.liquidity_sweep_macd&&x.sweep_detail){let d=x.sweep_detail;dual.push('<tr><td><b>'+a.symbol+'</b></td><td>'+t+'</td><td>'+Number(d.prior_low).toPrecision(7)+'</td><td>'+Number(d.sweep_low).toPrecision(7)+'</td><td class="positive">'+Number(d.sweep_pct).toFixed(2)+'%</td><td class="positive">'+Number(d.dif_higher_pct).toFixed(1)+'%</td><td class="positive">'+Number(d.dea_higher_pct).toFixed(1)+'%</td><td>'+x.last_closed+'</td></tr>')}}$('dualMacdRows').innerHTML=dual.join('')||'<tr><td class="empty" colspan="8">No confirmed dual-line liquidity sweeps found in this scan.</td></tr>';
let stages=[];for(let a of rows)for(let t of tfs){let x=a.timeframes[t];if(x&&(x.signal||x.forming)){let cb=x.candle_behavior||{};stages.push('<tr><td><b>'+a.symbol+'</b></td><td>'+t+'</td><td class="stage">'+(x.stage||'FORMING')+'</td><td>'+(x.momentum||'Not improving')+'</td><td>'+(x.higher_low?'Yes':'Not confirmed')+'</td><td>'+Number(x.volume_ratio||0).toFixed(2)+'x</td><td>'+(x.price_trend||'Unknown')+'</td><td>'+(x.below_sma20?'Below':'Above')+'</td><td>'+(cb.label||'—')+' · sell '+(cb.selling_pressure||'—')+'</td></tr>')}};$('divStages').innerHTML=stages.join('')||'<tr><td class="empty" colspan="9">No divergence stages match this view.</td></tr>';
$('divStatus').textContent='Scan complete · page '+j.page+' of '+j.total_pages+' · '+j.scanned+' markets on this page · '+tfs.length+' timeframes · '+j.total_signals+' confirmed bullish timeframe signals + '+(j.forming_signals||0)+' forming · '+j.coins_with_signals+' coins with signals · updated '+j.updated+'.';$('divNote').textContent=j.method+' '+j.score_note+(j.warnings&&j.warnings.length?' Warnings: '+j.warnings.slice(0,5).join(' | '):'')}
$('runDivergence').onclick=async()=>{let b=$('runDivergence');b.disabled=true;b.textContent='SCANNING…';$('divStatus').textContent='Checking completed Binance candles across all 15 timeframes. This can take several minutes.';try{let r=await fetch('/api/divergence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh:true,page:currentPage})}),j=await r.json();if(!r.ok||j.error)throw Error(j.error||r.status);window.divergenceResult=j;render(j)}catch(e){$('divStatus').textContent='Scan failed: '+e.message}finally{b.disabled=false;b.textContent='↻  RUN DIVERGENCE SCAN'}};
$('prevPage').onclick=()=>{if(currentPage>1){currentPage--;runPage()}};$('nextPage').onclick=()=>{currentPage++;runPage()};async function runPage(){let b=$('runDivergence');b.disabled=true;b.textContent='SCANNING PAGE '+currentPage+'…';$('divStatus').textContent='Scanning market page '+currentPage+' across 15 timeframes.';try{let r=await fetch('/api/divergence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh:true,page:currentPage})}),j=await r.json();if(!r.ok||j.error)throw Error(j.error||r.status);window.divergenceResult=j;render(j)}catch(e){$('divStatus').textContent='Scan failed: '+e.message}finally{b.disabled=false;b.textContent='↻  RUN DIVERGENCE SCAN'}}function rerender(){if(window.divergenceResult)render(window.divergenceResult)}$('onlyBullish').onchange=rerender;$('coinSearch').oninput=rerender;health();setInterval(health,30000);
</script></body></html>"""

def fetch_json(url, timeout=25):
    request = Request(url, headers={"User-Agent": "ALTITUDE-AI/7.1"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))



STABLE_BASES = {"USDT", "USDC", "BUSD", "DAI", "FDUSD", "TUSD", "USDE", "USDD", "EUR", "BRZ"}
LEVERAGED_MARKERS = ("2L", "2S", "3L", "3S", "5L", "5S", "UP", "DOWN", "BULL", "BEAR")
BINANCE_PAGE_SIZE = 20
EXCLUDED_NONCRYPTO_BASES = {"NVDAB", "GOOGLB", "MSTRB", "INTCB", "SOXSB", "SOXLB", "MUB"}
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
            and base not in EXCLUDED_NONCRYPTO_BASES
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
                if value > 0:
                    turnover[base] = value
    ranked = sorted(turnover, key=turnover.get, reverse=True)
    symbols = list(dict.fromkeys(ranked))
    with CACHE_LOCK:
        BINANCE_CACHE.update({"at": now, "symbols": symbols, "turnover": turnover, "error": None})
    return symbols, turnover, None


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

def _macd_components_fast(closes):
    """Return MACD DIF, DEA and histogram series using standard 12/26/9 EMAs."""
    n=len(closes); dif=[None]*n; dea=[None]*n; hist=[None]*n
    if n<35:return dif,dea,hist
    def ema(period):
        a=2.0/(period+1); vals=[None]*n; v=sum(closes[:period])/period; vals[period-1]=v
        for i in range(period,n): v=a*closes[i]+(1-a)*v; vals[i]=v
        return vals
    e12,e26=ema(12),ema(26)
    for i in range(25,n): dif[i]=e12[i]-e26[i]
    valid=[dif[i] for i in range(n) if dif[i] is not None]
    if len(valid)<9:return dif,dea,hist
    signal=sum(valid[:9])/9; alpha=2.0/10; seen=0
    for i in range(n):
        if dif[i] is None: continue
        if seen>=9: signal=alpha*dif[i]+(1-alpha)*signal
        dea[i]=signal; hist[i]=dif[i]-signal; seen+=1
    return dif,dea,hist

def _liquidity_sweep_dual_macd(lows, highs, closes, dif, dea, pivots):
    """Detect a reclaimed liquidity sweep followed by dual DIF/DEA higher lows
    within exactly 3 or 4 subsequent completed candles.
    """
    n=len(closes)
    if n<50 or not pivots:return None
    # A valid candidate must have 3-4 fully closed candles after the sweep.
    for sweep_idx in range(n-4, max(4,n-12)-1, -1):
        prior_candidates=[p for p in pivots if p<=sweep_idx-5]
        if not prior_candidates: continue
        prior_idx=prior_candidates[-1]
        level=lows[prior_idx]
        if not (lows[sweep_idx] < level and closes[sweep_idx] > level): continue
        post3=range(sweep_idx+1, min(sweep_idx+4,n))
        post4=range(sweep_idx+1, min(sweep_idx+5,n))
        def valid_window(indices):
            dv=[(i,dif[i]) for i in indices if dif[i] is not None]
            ev=[(i,dea[i]) for i in indices if dea[i] is not None]
            if not dv or not ev:return None
            d=min(dv,key=lambda z:z[1]);e=min(ev,key=lambda z:z[1])
            # Compare post-sweep troughs against the MACD trough around the prior swing low.
            a=max(0,prior_idx-2);b=min(n,prior_idx+3)
            pd=[v for v in dif[a:b] if v is not None];pe=[v for v in dea[a:b] if v is not None]
            if not pd or not pe:return None
            return (d,e,min(pd),min(pe))
        chosen=None;bars=None
        for count,window in ((3,post3),(4,post4)):
            vals=valid_window(window)
            if vals and vals[0][1]>vals[2] and vals[1][1]>vals[3]:
                chosen=vals;bars=count;break
        if not chosen:continue
        d,e,pd,pe=chosen
        sweep_pct=(level-lows[sweep_idx])/level*100.0
        if sweep_pct<0.05:continue
        return {"signal":True,"prior_low_index":prior_idx,"sweep_index":sweep_idx,
            "prior_low":level,"sweep_low":lows[sweep_idx],"sweep_close":closes[sweep_idx],
            "sweep_pct":sweep_pct,"dif_prior":pd,"dif_sweep":d[1],"dea_prior":pe,"dea_sweep":e[1],
            "dif_higher_pct":((d[1]-pd)/max(abs(pd),1e-12))*100.0,
            "dea_higher_pct":((e[1]-pe)/max(abs(pe),1e-12))*100.0,
            "bars_after_sweep":bars,"divergence_time_index":max(d[0],e[0])}
    return None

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

def _candle_behavior(opens, highs, lows, closes, volumes):
    """Describe recent completed-candle behaviour; contextual evidence, not a filter."""
    if len(closes) < 12:
        return {"label":"Insufficient candle history", "lower_wick_ratio":0.0,
                "body_ratio":0.0,"volume_ratio":0.0,"range_ratio":0.0,"selling_pressure":"Unknown"}
    def avg(xs): return sum(xs)/len(xs) if xs else 0.0
    recent=range(len(closes)-3,len(closes))
    prior=range(len(closes)-13,len(closes)-3)
    lower=[]; bodies=[]; ranges=[]
    for i in recent:
        span=max(highs[i]-lows[i],1e-15)
        lower.append(max(0.0,min(opens[i],closes[i])-lows[i])/span)
        bodies.append(abs(closes[i]-opens[i])/span)
        ranges.append(span/max(closes[i],1e-15))
    recent_vol=avg([volumes[i] for i in recent]); prior_vol=avg([volumes[i] for i in prior])
    recent_range=avg(ranges)
    prior_ranges=[max(highs[i]-lows[i],1e-15)/max(closes[i],1e-15) for i in prior]
    vr=recent_vol/max(prior_vol,1e-15); rr=recent_range/max(avg(prior_ranges),1e-15)
    down_recent=sum(1 for i in recent if closes[i]<opens[i]); down_prior=sum(1 for i in prior if closes[i]<opens[i])
    wick=avg(lower); body=avg(bodies)
    if wick>=0.38 and down_recent<=2: label="Lower-wick rejection"
    elif vr>=1.5 and down_recent>=2: label="High-volume selling pressure"
    elif rr<0.75 and down_recent<=2: label="Range compression / selling slowdown"
    elif down_recent<down_prior/3: label="Fewer bearish candles"
    else: label="No clear exhaustion pattern"
    pressure="Fading" if (down_recent<down_prior/3 or wick>=0.38 or rr<0.75) else "Persistent"
    return {"label":label,"lower_wick_ratio":round(wick,3),"body_ratio":round(body,3),
            "volume_ratio":round(vr,3),"range_ratio":round(rr,3),"selling_pressure":pressure}

def divergence_for_market(base,timeframe):
    pair=base+"USDT"
    rows=_binance_public_json("/api/v3/klines?symbol="+pair+"&interval="+timeframe+"&limit=260",timeout=18)
    if not isinstance(rows,list) or len(rows)<50:raise RuntimeError("insufficient candles")
    rows=rows[:-1]  # Exclude the still-forming candle.
    opens=[float(x[1]) for x in rows];highs=[float(x[2]) for x in rows];lows=[float(x[3]) for x in rows]
    closes=[float(x[4]) for x in rows];volumes=[float(x[5]) for x in rows]
    rsi_values=_rsi_series(closes);dif_values,dea_values,macd_values=_macd_components_fast(closes)
    pivots=_confirmed_lows(lows)
    sweep_signal=_liquidity_sweep_dual_macd(lows,highs,closes,dif_values,dea_values,pivots)
    if sweep_signal:
        sweep_signal["sweep_time"]=datetime.fromtimestamp(int(rows[sweep_signal["sweep_index"]][0])/1000,timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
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
    candle_behavior=_candle_behavior(opens,highs,lows,closes,volumes)
    later=[i for i in pivots if confirmed and i>div_b]
    higher_low=bool(later and lows[later[-1]]>lows[div_b])
    falling=closes[-1]<closes[-6] and closes[-1]<sma20
    if sweep_signal:
        stage="EARLY WARNING — LIQUIDITY SWEEP + DUAL MACD"
    elif confirmed:
        stage="REVERSAL DEVELOPING" if higher_low and momentum_count==2 and volume_ratio>=1.10 else "MOMENTUM SHIFT" if momentum_count==2 else "EARLY WARNING"
    elif forming:stage="FORMING"
    else:stage=None
    return {"signal":confirmed or bool(sweep_signal),"forming":forming,"rsi":bool(rsi_sig),"macd":bool(macd_sig),
            "liquidity_sweep_macd":bool(sweep_signal),"sweep_detail":sweep_signal,
            "rsi_forming":bool(rsi_form),"macd_forming":bool(macd_form),"stage":stage,
            "rsi_detail":rsi_sig,"macd_detail":macd_sig,"candles":len(closes),
            "momentum":momentum,"rsi_improving":rsi_up,"macd_improving":macd_up,
            "higher_low":higher_low,"volume_ratio":volume_ratio,"price_trend":"Rising" if closes[-1]>closes[-6] else ("Falling" if closes[-1]<closes[-6] else "Sideways"),
            "below_sma20":closes[-1]<sma20,"last_close":closes[-1],"candle_behavior":candle_behavior,
            "last_closed":datetime.fromtimestamp(int(rows[-1][0])/1000,timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}

def _mean(xs):return sum(xs)/len(xs) if xs else 0.0

def build_divergence_scan(force=False, page=1):
    now=time.time(); page=max(1,int(page));
    with DIVERGENCE_LOCK:
        cached=DIVERGENCE_CACHE.get("pages",{}).get(str(page))
        if not force and cached and now-cached["at"]<300:return cached["result"]
    universe,turnover,_=discover_binance_universe(force=False)
    total_markets=len(universe); total_pages=max(1,(total_markets+BINANCE_PAGE_SIZE-1)//BINANCE_PAGE_SIZE)
    page=min(page,total_pages); symbols=universe[(page-1)*BINANCE_PAGE_SIZE:page*BINANCE_PAGE_SIZE]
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
    group_weights={"micro":10,"intraday":20,"swing":30,"higher":25,"macro":15}
    group_map={"micro":["1m","3m","5m","15m"],"intraday":["30m","1h"],"swing":["2h","4h"],"higher":["6h","8h","12h"],"macro":["1d","3d","1w","1M"]}
    for sym in symbols:
        tfs=results[sym];count=sum(1 for v in tfs.values() if v.get("signal"))
        score=0;groups=[]
        for group,group_tfs in group_map.items():
            if any(tfs.get(tf,{}).get("signal") or tfs.get(tf,{}).get("forming") for tf in group_tfs): score+=group_weights[group];groups.append(group)
        sigs=[v for v in tfs.values() if v.get("signal") or v.get("forming")]
        if any(v.get("stage")=="MOMENTUM SHIFT" for v in sigs):score+=10
        if any(v.get("stage")=="REVERSAL DEVELOPING" for v in sigs):score+=10
        if any(v.get("volume_ratio",0)>=1.10 for v in sigs):score+=5
        if any(v.get("higher_low") for v in sigs):score+=5
        rows.append({"symbol":sym,"count":count,"timeframes":tfs,"confluence_score":min(100,score),"confluence_groups":groups})
        for tf,v in tfs.items():
            if not (v.get("signal") or v.get("forming")):continue
            stage=v.get("stage") or "FORMING";stage_counts[stage]=stage_counts.get(stage,0)+1
            discoveries.append({"symbol":sym,"timeframe":tf,"stage":stage,"rsi":v.get("rsi") or v.get("rsi_forming"),
                "macd":v.get("macd") or v.get("macd_forming"),"liquidity_sweep_macd":v.get("liquidity_sweep_macd",False),
                "sweep_detail":v.get("sweep_detail"),"momentum":v.get("momentum","Not improving"),
                "higher_low":v.get("higher_low",False),"volume_ratio":v.get("volume_ratio",0),
                "price_trend":v.get("price_trend","Unknown"),"below_sma20":v.get("below_sma20",False),
                "price_change_pct":((v.get("rsi_detail") or v.get("macd_detail") or {}).get("price_change_pct")),"candle_behavior":v.get("candle_behavior",{})})
    stage_order={"REVERSAL DEVELOPING":0,"MOMENTUM SHIFT":1,"EARLY WARNING":2,"FORMING":3}
    discoveries.sort(key=lambda x:(stage_order.get(x["stage"],9),-(int(x["rsi"])+int(x["macd"])), -x["volume_ratio"],x["symbol"]))
    rows.sort(key=lambda x:(x["confluence_score"],x["count"],x["symbol"]),reverse=True)
    total=sum(x["count"] for x in rows);forming_count=sum(1 for a in discoveries if a["stage"]=="FORMING")
    result={"timeframes":DIVERGENCE_TIMEFRAMES,"rows":rows,"discoveries":discoveries,
        "page":page,"page_size":BINANCE_PAGE_SIZE,"total_markets":total_markets,"total_pages":total_pages,
        "market_range_start":((page-1)*BINANCE_PAGE_SIZE+1 if symbols else 0),"market_range_end":((page-1)*BINANCE_PAGE_SIZE+len(symbols)),
        "discoveries_count":len(discoveries),"stage_counts":stage_counts,"scanned":len(symbols),
        "total_signals":total,"forming_signals":forming_count,
        "dual_macd_sweep_count":sum(1 for x in discoveries if x.get("liquidity_sweep_macd")),
        "dual_macd_sweep_coins":sorted(set(x["symbol"] for x in discoveries if x.get("liquidity_sweep_macd"))),
        "coins_with_signals":sum(1 for x in rows if x["count"]),"completed_checks":completed,
        "updated":datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "method":"SPECIAL SIGNAL: LIQUIDITY SWEEP + DUAL MACD = price wicks below a prior confirmed swing low and closes back above it, then both DIF and DEA form higher troughs within 3 or 4 subsequent completed candles. This is reported separately and does not require price to reclaim moving averages. FORMING = provisional trough with fewer than three right-side candles; it can disappear. CONFIRMED = lower price swing low with higher RSI low (+2 points) or higher MACD histogram low, using three-left/three-right pivots on completed candles. Momentum shift requires both RSI and MACD to improve over three bars. Reversal developing additionally requires a later confirmed higher price low and recent 20-bar volume at least 1.10x the prior 20-bar average. SMA20 is context only and never blocks discovery. Volume is base-volume activity proxy, not verified dollar flow.",
        "score_note":"Confluence is a grouped evidence score, not a reversal probability. Grouping limits correlated timeframe double-counting. Candle behaviour is descriptive context, not a required filter.","warnings":warnings}
    with DIVERGENCE_LOCK:
        DIVERGENCE_CACHE.setdefault("pages",{})[str(page)]={"at":now,"result":result}
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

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
            self.send_json(200, {"service": APP_NAME + " divergence backend", "status": "ok", "modules": ["Full Binance USDT spot universe with 20-market pages", "3–4 candle post-sweep dual MACD divergence", "15-timeframe regular bullish divergence", "RSI, MACD DIF/DEA and histogram", "liquidity sweep + dual-line MACD divergence", "confirmed pivots", "divergence stage classification", "confluence score"]})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/divergence":
            self.send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 10000:
                raise ValueError("Request too large")
            body = self.rfile.read(length) if length else b"{}"
            options = json.loads(body.decode("utf-8"))
            self.send_json(200, build_divergence_scan(force=bool(options.get("refresh", False)), page=int(options.get("page",1))))
        except Exception as exc:
            self.send_json(503, {"error": str(exc)})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
