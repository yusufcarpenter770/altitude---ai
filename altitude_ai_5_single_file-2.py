import os
import json
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

PORT = int(os.environ.get("PORT", "8000"))

COINS = [
    "BTC", "ETH", "BNB", "XRP", "SOL", "ADA",
    "DOGE", "TRX", "AVAX", "LINK", "DOT", "LTC"
]

PAGE = """<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ALTITUDE AI 5.1</title>

<style>
body {
    margin: 0;
    background: #07111f;
    color: #edf4ff;
    font: 16px system-ui;
}
main {
    max-width: 760px;
    margin: auto;
    padding: 18px;
}
.card {
    background: #112136;
    border: 1px solid #2a4059;
    border-radius: 18px;
    padding: 18px;
    margin: 16px 0;
}
.grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}
label {
    display: block;
    color: #a9b9cc;
}
input {
    width: 100%;
    box-sizing: border-box;
    padding: 13px;
    background: #071526;
    color: white;
    border: 1px solid #344b65;
    border-radius: 10px;
}
.btn {
    width: 100%;
    padding: 17px;
    background: #50d7bd;
    border: 0;
    border-radius: 12px;
    font-weight: bold;
    margin-top: 18px;
    font-size: 16px;
}
.btn:disabled {
    opacity: .6;
}
.status {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    background: #071526;
    padding: 13px;
    border-radius: 10px;
    margin-top: 14px;
}
.metric {
    background: #071526;
    padding: 13px;
    border-radius: 10px;
}
.metric b {
    display: block;
    font-size: 24px;
    margin-top: 6px;
}
.muted {
    color: #a9b9cc;
    font-size: 13px;
    line-height: 1.5;
}
@media(max-width:450px) {
    main { padding: 12px; }
}
</style>
</head>

<body>
<main>

<h1>ALTITUDE AI 5.1</h1>

<p class="muted">
Server-backed altcoin market research and historical backtesting.
</p>

<section class="card">

<h2>Configure test</h2>

<div class="grid">

<div>
<label>Start date</label>
<input id="start" type="date" value="2023-01-01">
</div>

<div>
<label>Entry score</label>
<input id="entry" type="number" value="65">
</div>

<div>
<label>Exit score</label>
<input id="exit" type="number" value="45">
</div>

<div>
<label>Fee per side (%)</label>
<input id="fee" type="number" value="0.10" step="0.01">
</div>

</div>

<button class="btn" id="runButton" type="button">
FETCH DATA & RUN BACKTEST
</button>

<div id="status" class="status" aria-live="polite">
Connecting to ALTITUDE AI backend...
</div>

</section>

<section class="card">

<h2>Results</h2>

<div class="grid" id="metrics">

<div class="metric">
Strategy return
<b>—</b>
</div>

<div class="metric">
Buy & hold
<b>—</b>
</div>

<div class="metric">
Max drawdown
<b>—</b>
</div>

<div class="metric">
Win rate
<b>—</b>
</div>

</div>

<p id="meta" class="muted"></p>
<div id="diag" class="muted"></div>

<p class="muted">
Research prototype: fixed coin basket, no historical BTC dominance
or delisted-coin constituents. No leverage.
Results are not proof of a trading edge.
</p>

</section>

</main>

<script>

(function() {

"use strict";

const statusEl = document.getElementById("status");
const startEl = document.getElementById("start");
const entryEl = document.getElementById("entry");
const exitEl = document.getElementById("exit");
const feeEl = document.getElementById("fee");
const metricsEl = document.getElementById("metrics");
const metaEl = document.getElementById("meta");
const diagEl = document.getElementById("diag");
const runButton = document.getElementById("runButton");

function setStatus(message) {
    statusEl.textContent = message;
}

async function checkBackend() {

    setStatus("Checking backend...");

    try {

        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 15000);

        const response = await fetch("/api/health", {
            cache: "no-store",
            signal: controller.signal
        });

        clearTimeout(timer);

        if (!response.ok) {
            throw new Error("HTTP " + response.status);
        }

        const data = await response.json();

        if (data.status !== "ok") {
            throw new Error("Backend returned an unexpected response");
        }

        setStatus("Backend online: " + data.service);

    } catch (error) {

        setStatus(
            "Backend connection failed: " + error.message
        );

    }

}

async function runBacktest() {

    if (!startEl.value) {
        setStatus("Please select a start date.");
        return;
    }

    const entry = Number(entryEl.value);
    const exit = Number(exitEl.value);
    const fee = Number(feeEl.value);

    if (
        !Number.isFinite(entry) ||
        !Number.isFinite(exit) ||
        !Number.isFinite(fee) ||
        entry < 0 || entry > 100 ||
        exit < 0 || exit > 100 ||
        fee < 0
    ) {
        setStatus("Please enter valid backtest settings.");
        return;
    }

    if (exit >= entry) {
        setStatus("Exit score must be lower than entry score.");
        return;
    }

    runButton.disabled = true;
    runButton.textContent = "RUNNING...";

    setStatus(
        "Request sent. Collecting historical market data. " +
        "This may take a few minutes..."
    );

    try {

        const response = await fetch("/api/backtest", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                start_date: startEl.value,
                entry_score: entry,
                exit_score: exit,
                fee_pct: fee
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Backtest request failed");
        }

        metricsEl.innerHTML = [
            ["Strategy return", data.strategy + "%"],
            ["Buy & hold", data.hold + "%"],
            ["Max drawdown", data.dd + "%"],
            ["Win rate", data.win === null ? "N/A" : data.win + "%"]
        ].map(item =>
            '<div class="metric">' +
            item[0] +
            '<b>' + item[1] + '</b></div>'
        ).join("");

        metaEl.textContent =
            data.from + " to " + data.to +
            " | " + data.days + " aligned days" +
            " | " + data.assets.length + " assets" +
            " | " + data.trades + " closed trades";

        diagEl.textContent =
            "Assets: " + data.assets.join(", ") +
            " | Missing: " + data.missing.join("; ");

        setStatus(
            "Backtest completed. Review coverage limitations."
        );

    } catch (error) {

        setStatus(
            "Backtest failed: " + error.message +
            "\\nNo results generated."
        );

    } finally {

        runButton.disabled = false;
        runButton.textContent = "FETCH DATA & RUN BACKTEST";

    }

}

runButton.addEventListener("click", runBacktest);

checkBackend();

})();

</script>

</body>
</html>
"""


def history(sym, start, end):

    result = {}
    to = end

    while to > start:

        url = (
            "https://min-api.cryptocompare.com/data/v2/"
            f"histoday?fsym={sym}&tsym=USD&limit=2000&toTs={to}"
        )

        req = Request(
            url,
            headers={"User-Agent": "ALTITUDE-AI"}
        )

        with urlopen(req, timeout=40) as response:
            data = json.loads(response.read())

        if data.get("Response") != "Success":
            raise RuntimeError(
                data.get("Message", "Provider error")
            )

        rows = data.get("Data", {}).get("Data", [])

        if not rows:
            break

        for row in rows:

            ts = int(row["time"])
            close = float(row.get("close") or 0)

            if start <= ts <= end and close > 0:
                result[ts] = close

        oldest = int(rows[0]["time"])

        if oldest <= start or oldest >= to:
            break

        to = oldest - 86400

        time.sleep(.1)

    return result


def avg(a, n, i):

    if i < n - 1:
        return None

    return sum(a[i-n+1:i+1]) / n


def test(q):

    start_date = q.get("start_date", "2023-01-01")

    try:
        start_dt = datetime.strptime(
            start_date, "%Y-%m-%d"
        ).replace(tzinfo=timezone.utc)
    except ValueError:
        raise RuntimeError("Invalid start date.")

    start = int(start_dt.timestamp())
    end = int(datetime.now(timezone.utc).timestamp())

    if start >= end:
        raise RuntimeError("Start date must be in the past.")

    data = {}
    missing = []

    for coin in COINS:

        try:
            data[coin] = history(coin, start, end)

        except Exception as e:
            missing.append(
                coin + ": " + str(e)[:100]
            )

    assets = [
        c for c in COINS if c in data
    ]

    if len(assets) < 8:

        raise RuntimeError(
            "Only " + str(len(assets)) +
            " assets retrieved; need 8. " +
            " | ".join(missing)
        )

    dates = sorted(
        set.intersection(
            *(set(data[c]) for c in assets)
        )
    )

    if len(dates) < 250:
        raise RuntimeError(
            "Insufficient aligned daily observations."
        )

    p = {
        c: [data[c][d] for d in dates]
        for c in assets
    }

    alts = [
        c for c in assets if c != "BTC"
    ]

    basket = [100.0]

    for i in range(1, len(dates)):

        daily_return = sum(
            p[c][i] / p[c][i-1] - 1
            for c in alts
        ) / len(alts)

        basket.append(
            basket[-1] * (1 + daily_return)
        )

    eb = [
        p["ETH"][i] / p["BTC"][i]
        for i in range(len(dates))
    ]

    breadth = [0.0]

    for i in range(1, len(dates)):

        rising = sum(
            p[c][i] > p[c][i-1]
            for c in alts
        )

        breadth.append(
            100 * rising / len(alts)
        )

    scores = []

    for i in range(len(dates)):

        br = max(
            0,
            min(100, (breadth[i] - 25) * 2)
        )

        def trend(a):

            x = avg(a, 20, i)
            y = avg(a, 50, i)

            if x is None or y is None:
                return 50

            if a[i] > x > y:
                return 100

            if a[i] > x:
                return 70

            if a[i] < x < y:
                return 25

            return 40

        recent = breadth[max(0, i-6):i+1]

        persist = max(
            0,
            min(
                100,
                (sum(recent) / len(recent) - 25) * 2
            )
        )

        score = (
            .30 * br +
            .25 * trend(basket) +
            .20 * trend(eb) +
            .15 * trend(p["BTC"]) +
            .10 * persist
        )

        scores.append(score)

    entry = int(q.get("entry_score", 65))
    exitv = int(q.get("exit_score", 45))
    fee = float(q.get("fee_pct", .1)) / 100

    if not 0 <= entry <= 100:
        raise RuntimeError("Entry score must be 0–100.")

    if not 0 <= exitv < entry:
        raise RuntimeError(
            "Exit score must be lower than entry score."
        )

    if fee < 0:
        raise RuntimeError("Fee cannot be negative.")

    cash = 1.0
    units = 0.0
    basis = 0.0

    eq = []
    trades = []

    for i in range(1, len(dates)):

        if units == 0 and scores[i-1] >= entry:

            units = cash * (1-fee) / basket[i]
            basis = basket[i]
            cash = 0

        elif units and scores[i-1] < exitv:

            cash = units * basket[i] * (1-fee)

            trades.append(
                (basket[i] / basis - 1) * 100 -
                2 * fee * 100
            )

            units = 0

        eq.append(
            cash + units * basket[i]
        )

    if units:
        cash = units * basket[-1] * (1-fee)

    peak = 1.0
    dd = 0.0

    for value in eq:

        peak = max(peak, value)

        dd = min(
            dd,
            (value / peak - 1) * 100
        )

    return {
        "strategy": round((cash-1)*100, 2),
        "hold": round(
            (basket[-1]/basket[0]-1)*100, 2
        ),
        "dd": round(dd, 2),
        "win": (
            round(
                100 * sum(x > 0 for x in trades) /
                len(trades), 2
            )
            if trades else None
        ),
        "trades": len(trades),
        "days": len(dates),
        "assets": assets,
        "missing": missing,
        "from": datetime.fromtimestamp(
            dates[0], timezone.utc
        ).strftime("%Y-%m-%d"),
        "to": datetime.fromtimestamp(
            dates[-1], timezone.utc
        ).strftime("%Y-%m-%d")
    }


class H(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def sendj(self, code, obj):

        body = json.dumps(obj).encode()

        self.send_response(code)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header(
            "Cache-Control",
            "no-store"
        )
        self.send_header(
            "Content-Length",
            str(len(body))
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):

        path = urlsplit(self.path).path

        if path == "/api/health":

            return self.sendj(
                200,
                {
                    "service": "ALTITUDE AI 5.1 backend",
                    "status": "ok"
                }
            )

        if path == "/":

            body = PAGE.encode()

            self.send_response(200)

            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )

            self.send_header(
                "Cache-Control",
                "no-store"
            )

            self.send_header(
                "Content-Length",
                str(len(body))
            )

            self.end_headers()
            self.wfile.write(body)

            return

        self.sendj(
            404,
            {"error": "Not found"}
        )

    def do_POST(self):

        path = urlsplit(self.path).path

        if path != "/api/backtest":

            return self.sendj(
                404,
                {"error": "Not found"}
            )

        try:

            length = int(
                self.headers.get("Content-Length", "0")
            )

            if length <= 0 or length > 10000:
                raise RuntimeError("Invalid request size.")

            q = json.loads(
                self.rfile.read(length)
            )

            result = test(q)

            self.sendj(200, result)

        except Exception as e:

            self.sendj(
                502,
                {"error": str(e)}
            )


if __name__ == "__main__":

    print("ALTITUDE AI 5.1 starting on port", PORT)

    server = ThreadingHTTPServer(
        ("0.0.0.0", PORT),
        H
    )

    server.serve_forever()
