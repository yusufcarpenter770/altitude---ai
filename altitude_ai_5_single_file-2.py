def history(sym, start, end):
    result = {}

    symbol = sym + "USDT"
    start_ms = start * 1000
    end_ms = end * 1000

    while start_ms < end_ms:

        params = urlencode({
            "symbol": symbol,
            "interval": "1d",
            "startTime": start_ms,
            "endTime": end_ms,
            "limit": 1000
        })

        url = (
            "https://api.binance.com/api/v3/klines?"
            + params
        )

        req = Request(
            url,
            headers={"User-Agent": "ALTITUDE-AI"}
        )

        with urlopen(req, timeout=40) as response:
            rows = json.loads(response.read())

        if not isinstance(rows, list):
            raise RuntimeError(
                "Unexpected Binance response: " + str(rows)[:200]
            )

        if not rows:
            break

        for row in rows:
            timestamp = int(row[0]) // 1000
            close = float(row[4])

            if start <= timestamp <= end and close > 0:
                result[timestamp] = close

        last_timestamp = int(rows[-1][0])

        next_timestamp = last_timestamp + 86400000

        if next_timestamp <= start_ms:
            break

        start_ms = next_timestamp

        time.sleep(0.15)

    if not result:
        raise RuntimeError(
            "No Binance historical data returned for " + symbol
        )

    return result
