#!/usr/bin/env python3
"""
ALTITUDE AI 5.1 — single-file research dashboard
Runs on Render with: python altitude_ai_5_single_file-2.py
Uses public Binance daily candles; no API key is required for public market data.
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

APP_NAME = "ALTITUDE AI 5.1"
PORT = int(os.environ.get("PORT", "10000"))
ASSETS = ["BTC", "ETH", "BNB", "XRP", "SOL", "ADA",
          "DOGE", "TRX", "AVAX", "LINK", "DOT", "LTC"]
DATA_HOSTS = [
    "https://data-api.binance.vision",
    "https://api.binance.com",
]
CACHE = {}
CACHE_LOCK = threading.Lock()

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ALTITUDE AI 5.1</title>
<style>
:root{color-scheme:dark;--bg:#080d18;--panel:#111b2c;--line:#26364e;--muted:#91a2bb;--text:#edf4ff;--cyan:#55d6e8;--green:#42d392;--red:#ff7185}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 15% 0,#142b43 0,transparent 36%),var(--bg);color:var(--text);font:15px system-ui,Arial}
main{max-width:1100px;margin:auto;padding:24px 16px 50px}.top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.brand{font-size:25px;font-weight:800;letter-spacing:1px}.brand span{color:var(--cyan)}.tag{color:var(--muted);font-size:12px;margin-top:4px}
.badge{border:1px solid var(--line);padding:8px 12px;border-radius:30px;color:var(--muted);font-size:12px}
.hero{margin:24px 0;padding:24px;border:1px solid var(--line);border-radius:20px;background:linear-gradient(120deg,#14253b,#101a2a)}
h1{font-size:clamp(25px,5vw,40px);margin:0 0 8px}.hero p{color:var(--muted);max-width:700px;line-height:1.6;margin:0}
.controls{display:flex;gap:12px;align-items:end;flex-wrap:wrap;margin-top:20px}.field label{display:block;color:var(--muted);font-size:12px;margin-bottom:7px}
select{background:#0b1422;color:var(--text);border:1px solid var(--line);padding:12px;border-radius:10px;min-width:145px}
button{background:var(--cyan);color:#06121b;border:0;border-radius:10px;padding:13px 20px;font-weight:800;cursor:pointer}
button:disabled{opacity:.55;cursor:wait}.status{margin-top:14px;color:var(--muted);white-space:pre-wrap;line-height:1.5}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:16px 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:15px;padding:17px;min-width:0}
.label{font-size:12px;color:var(--muted)}.value{font-size:25px;font-weight:800;margin-top:8px;overflow-wrap:anywhere}.sub{font-size:12px;color:var(--muted);margin-top:5px}
.section{font-size:17px;margin:25px 0 12px}.wide{display:grid;grid-template-columns:1.3fr 1fr;gap:12px}
.bar{height:12px;background:#25344a;border-radius:20px;overflow:hidden;margin:14px 0}.bar>i{display:block;height:100%;width:0;background:var(--cyan)}
table{width:100%;border-collapse:collapse;font-size:13px}td,th{text-align:left;padding:10px 6px;border-bottom:1px solid var(--line)}th{color:var(--muted);font-weight:600}
.positive{color:var(--green)}.negative{color:var(--red)}.foot{color:var(--muted);font-size:12px;line-height:1.6;margin-top:25px}
@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.wide{grid-template-columns:1fr}.value{font-size:21px}}
</style>
</head>
<body><main>
<div class="top"><div><div class="brand">ALTITUDE <span>AI</span> 5.1</div><div class="tag">CRYPTO MARKET REGIME & ROTATION RESEARCH</div></div><div class="badge" id="health">CONNECTING TO BACKEND…</div></div>
<section class="hero"><h1>Read the market climate.</h1><p>A multi-factor research model combining altcoin breadth, trend structure, ETH/BTC relative strength and BTC direction. Run a historical simulation on a fixed liquid-asset basket.</p>
<div class="controls"><div class="field"><label>HISTORY</label><select id="days"><option value="365">1 year</option><option value="730" selected>2 years</option><option value="1095">3 years</option></select></div><div class="field"><label>ENTRY SCORE</label><select id="entry"><option>55</option><option selected>65</option><option>70</option><option>75</option></select></div><div class="field"><label>EXIT SCORE</label><select id="exit"><option>35</option><option selected>45</option><option>50</option><option>55</option></select></div><button id="run">FETCH DATA & RUN BACKTEST</button></div>
<div class="status" id="status">Ready. Run the backtest to download historical daily prices.</div></section>
<div class="grid">
<div class="card"><div class="label">CURRENT MARKET SCORE</div><div class="value" id="score">—</div><div class="sub" id="regime">Awaiting data</div></div>
<div class="card"><div class="label">STRATEGY RETURN</div><div class="value" id="ret">—</div><div class="sub">After estimated trading fees</div></div>
<div class="card"><div class="label">MAX DRAWDOWN</div><div class="value" id="dd">—</div><div class="sub">Strategy equity curve</div></div>
<div class="card"><div class="label">WIN RATE</div><div class="value" id="win">—</div><div class="sub" id="trades">Completed trades: —</div></div>
</div>
<div class="wide">
<div class="card"><div class="label">MARKET FACTOR CONTRIBUTION</div><div id="factors" class="status">No analysis yet.</div></div>
<div class="card"><div class="label">BACKTEST SUMMARY</div><table><tbody id="summary"><tr><td>Benchmark return</td><td>—</td></tr><tr><td>Exposure</td><td>—</td></tr><tr><td>Assets retrieved</td><td>—</td></tr><tr><td>Data window</td><td>—</td></tr></tbody></table></div>
</div>
<h2 class="section">Strategy equity curve</h2>
<div class="card" style="padding:14px">
  <div class="label">GROWTH OF $1 — STRATEGY VS BUY-AND-HOLD BASKET</div>
  <canvas id="equityChart" height="260" style="display:block;width:100%;height:260px;margin-top:12px"></canvas>
  <div class="sub">Daily simulated portfolio value, starting at $1.00. This is historical research, not a forecast.</div>
</div>
<h2 class="section">Asset data status</h2><div class="card"><table><thead><tr><th>Asset</th><th>Latest close</th><th>1D change</th><th>Data</th></tr></thead><tbody id="assets"><tr><td colspan="4">Run backtest to load assets.</td></tr></tbody></table></div>
<div class="foot">Research prototype only. The basket is fixed to today's selected assets and does not account for delisted-coin survivorship, funding, slippage, taxes or all exchange restrictions. Historical results do not predict future returns. Not a trade signal or investment advice.</div>
</main>
<script>
const $=id=>document.getElementById(id);
async function checkHealth(){try{const r=await fetch('/api/health',{cache:'no-store'});const j=await r.json();$('health').textContent=j.status==='ok'?'BACKEND ONLINE':'BACKEND ISSUE';}catch(e){$('health').textContent='BACKEND OFFLINE';}}
function pct(v){return (v>=0?'+':'')+(v*100).toFixed(2)+'%'}
function showError(msg){$('status').textContent='Backtest failed: '+msg;$('run').disabled=false;$('run').textContent='FETCH DATA & RUN BACKTEST';}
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
$('run').addEventListener('click',async()=>{
 $('run').disabled=true;$('run').textContent='ANALYSING…';$('status').textContent='Downloading daily candles and calculating market factors. This may take a little while…';
 try{
  const r=await fetch('/api/backtest',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({days:+$('days').value,entry:+$('entry').value,exit:+$('exit').value})});
  const j=await r.json();if(!r.ok||j.error)throw new Error(j.error||('HTTP '+r.status));
  $('score').textContent=j.current.score.toFixed(1)+'/100';$('regime').textContent=j.current.regime;
  $('ret').textContent=pct(j.metrics.strategy_return);$('ret').className='value '+(j.metrics.strategy_return>=0?'positive':'negative');
  $('dd').textContent=pct(-j.metrics.max_drawdown);$('win').textContent=j.metrics.win_rate.toFixed(1)+'%';$('trades').textContent='Completed trades: '+j.metrics.trades;
  $('summary').innerHTML='<tr><td>Benchmark return</td><td>'+pct(j.metrics.benchmark_return)+'</td></tr><tr><td>Market exposure</td><td>'+j.metrics.exposure.toFixed(1)+'%</td></tr><tr><td>Assets retrieved</td><td>'+j.assets.length+' / '+j.asset_count+'</td></tr><tr><td>Data window</td><td>'+j.start+' to '+j.end+'</td></tr>';
  $('factors').innerHTML=j.current.factors.map(f=>'<div style="margin:10px 0"><div>'+f.name+' <b style="float:right">'+f.score.toFixed(1)+'/100</b></div><div class="bar"><i style="width:'+f.score+'%"></i></div></div>').join('');
  $('assets').innerHTML=j.assets.map(a=>'<tr><td>'+a.symbol+'</td><td>$'+a.close.toLocaleString(undefined,{maximumFractionDigits:6})+'</td><td class="'+(a.change>=0?'positive':'negative')+'">'+pct(a.change)+'</td><td class="positive">OK</td></tr>').join('');
  drawEquityCurve(j.equity_curve);
  $('status').textContent='Backtest complete. '+j.assets.length+' assets retrieved. Model is a research tool, not a prediction.';
 }catch(e){showError(e.message);}
});
checkHealth();setInterval(checkHealth,30000);
</script></body></html>"""


def fetch_json(url, timeout=25):
    request = Request(url, headers={"User-Agent": "ALTITUDE-AI/5.1"})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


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
            if start_ts <= stamp <= end_ts and close > 0:
                output[stamp] = close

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
    window = values[index - period + 1:index + 1]
    return sum(window) / period


def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))


def calculate_model(price_data, entry_score, exit_score, fee=0.001):
    # Use common dates so every factor is evaluated on the same observations.
    common_dates = sorted(set.intersection(*(set(v.keys()) for v in price_data.values())))
    if len(common_dates) < 65:
        raise RuntimeError(f"Not enough overlapping daily history ({len(common_dates)} days); at least 65 are required.")

    series = {s: [price_data[s][d] for d in common_dates] for s in price_data}
    alt_symbols = [s for s in series if s != "BTC"]
    btc = series["BTC"]
    eth = series.get("ETH")
    if not alt_symbols or eth is None:
        raise RuntimeError("BTC and ETH data are required for the model.")

    scores, components, basket_returns = [], [], []
    breadth_values = []
    for i, day in enumerate(common_dates):
        if i == 0:
            scores.append(50.0)
            components.append({})
            breadth_values.append(50.0)
            basket_returns.append(0.0)
            continue

        daily_alt_returns = [(series[s][i] / series[s][i-1] - 1) for s in alt_symbols
                             if series[s][i-1] > 0]
        breadth = 100 * sum(1 for x in daily_alt_returns if x > 0) / max(1, len(daily_alt_returns))
        breadth_values.append(breadth)
        basket_returns.append(sum(daily_alt_returns) / max(1, len(daily_alt_returns)))

        # Trend score: proportion of altcoins above both 20d and 50d averages.
        trend_hits = 0
        for s in alt_symbols:
            vals = series[s]
            ma20, ma50 = sma(vals, i, 20), sma(vals, i, 50)
            if ma20 is not None and ma50 is not None and vals[i] > ma20 and ma20 > ma50:
                trend_hits += 1
        trend_score = 100 * trend_hits / len(alt_symbols)

        # ETH/BTC ratio momentum relative to its 20-day average.
        ratio = [series["ETH"][k] / btc[k] for k in range(i + 1) if btc[k] > 0]
        ethbtc_score = 50.0
        if len(ratio) >= 20:
            ratio_ma = sum(ratio[-20:]) / 20
            ethbtc_score = 75.0 if ratio[-1] > ratio_ma else 25.0

        btc_ma20, btc_ma50 = sma(btc, i, 20), sma(btc, i, 50)
        btc_score = 50.0
        if btc_ma20 is not None and btc_ma50 is not None:
            btc_score = 100.0 if btc[i] > btc_ma20 > btc_ma50 else (25.0 if btc[i] < btc_ma20 < btc_ma50 else 50.0)

        persistence = sum(breadth_values[max(1, i-6):i+1]) / len(breadth_values[max(1, i-6):i+1])
        factors = {
            "breadth": breadth,
            "altcoin_trend": trend_score,
            "ethbtc": ethbtc_score,
            "bitcoin_trend": btc_score,
            "breadth_persistence": persistence,
        }
        score = (0.30 * breadth + 0.25 * trend_score + 0.20 * ethbtc_score +
                 0.15 * btc_score + 0.10 * persistence)
        scores.append(score)
        components.append(factors)

    # Long/flat simulation: signal uses yesterday's score; today's return follows.
    equity, peak, max_dd = 1.0, 1.0, 0.0
    benchmark = 1.0
    equity_curve = [{"date": datetime.fromtimestamp(common_dates[0], timezone.utc).date().isoformat(),
                     "strategy": 1.0, "benchmark": 1.0}]
    in_market = False
    entry_equity = None
    trade_returns, exposure_days = [], 0
    for i in range(1, len(common_dates)):
        signal = scores[i-1]
        if not in_market and signal >= entry_score:
            in_market = True
            equity *= (1 - fee)
            entry_equity = equity
        elif in_market and signal < exit_score:
            equity *= (1 - fee)
            if entry_equity:
                trade_returns.append(equity / entry_equity - 1)
            in_market = False
            entry_equity = None

        if in_market:
            equity *= (1 + basket_returns[i])
            exposure_days += 1
        benchmark *= (1 + basket_returns[i])
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak if peak else 0)
        equity_curve.append({
            "date": datetime.fromtimestamp(common_dates[i], timezone.utc).date().isoformat(),
            "strategy": round(equity, 6),
            "benchmark": round(benchmark, 6),
        })

    if in_market and entry_equity:
        trade_returns.append(equity / entry_equity - 1)

    latest_components = components[-1]
    factor_labels = [
        ("Altcoin breadth", latest_components.get("breadth", 50)),
        ("Altcoin trend", latest_components.get("altcoin_trend", 50)),
        ("ETH/BTC strength", latest_components.get("ethbtc", 50)),
        ("Bitcoin trend", latest_components.get("bitcoin_trend", 50)),
        ("Breadth persistence", latest_components.get("breadth_persistence", 50)),
    ]
    latest_score = scores[-1]
    regime = "RISK-ON" if latest_score >= 65 else ("RISK-OFF" if latest_score < 45 else "NEUTRAL")
    metrics = {
        "strategy_return": equity - 1,
        "benchmark_return": benchmark - 1,
        "max_drawdown": max_dd,
        "win_rate": 100 * sum(1 for x in trade_returns if x > 0) / len(trade_returns) if trade_returns else 0,
        "trades": len(trade_returns),
        "exposure": 100 * exposure_days / max(1, len(common_dates)-1),
    }
    current = {
        "score": latest_score,
        "regime": regime,
        "factors": [{"name": n, "score": v} for n, v in factor_labels],
    }
    latest_assets = []
    for symbol, vals in series.items():
        change = vals[-1] / vals[-2] - 1 if len(vals) > 1 and vals[-2] else 0
        latest_assets.append({"symbol": symbol, "close": vals[-1], "change": change})
    return {
        "current": current, "metrics": metrics, "assets": latest_assets,
        "equity_curve": equity_curve,
        "asset_count": len(ASSETS), "start": datetime.fromtimestamp(common_dates[0], timezone.utc).date().isoformat(),
        "end": datetime.fromtimestamp(common_dates[-1], timezone.utc).date().isoformat(),
    }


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
            self.send_json(200, {"service": APP_NAME + " backend", "status": "ok"})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/backtest":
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
            for symbol in ASSETS:
                try:
                    price_data[symbol] = history(symbol, start_ts, end_ts)
                except Exception as exc:
                    errors.append(f"{symbol}: {exc}")

            if len(price_data) < 8:
                detail = " | ".join(errors[:8])
                raise RuntimeError(f"Only {len(price_data)} assets retrieved; need at least 8. {detail}")

            # Require BTC and ETH; if either is missing, the composite model cannot be calculated.
            if "BTC" not in price_data or "ETH" not in price_data:
                raise RuntimeError("BTC and ETH history are required. " + " | ".join(errors[:6]))

            result = calculate_model(price_data, entry, exit_score)
            result["asset_count"] = len(ASSETS)
            if errors:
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
