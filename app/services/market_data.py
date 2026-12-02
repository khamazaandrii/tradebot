"""Fresh market data from public APIs (no keys required).

Crypto: Binance public REST API (TICKER/USDT pair).
Stocks: Yahoo Finance chart API.
Everything is returned as plain text ready to be fed to the model.
"""
import datetime as dt
import logging

import httpx

logger = logging.getLogger(__name__)

BINANCE_API = "https://api.binance.com/api/v3"
YAHOO_CHART_API = "https://query1.finance.yahoo.com/v8/finance/chart"
# Yahoo rejects requests without a browser-like User-Agent.
YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}


async def fetch_market_context(ticker: str) -> str | None:
    """Return a text snapshot for the ticker, or None if nothing was found.

    Tries crypto first (Binance), then falls back to stocks (Yahoo).
    """
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            context = await _fetch_crypto(client, ticker)
            if context is None:
                context = await _fetch_stock(client, ticker)
            return context
        except httpx.HTTPError:
            logger.warning("market data fetch failed for %s", ticker, exc_info=True)
            return None


async def _fetch_crypto(client: httpx.AsyncClient, ticker: str) -> str | None:
    pair = f"{ticker}USDT"
    resp = await client.get(f"{BINANCE_API}/ticker/24hr", params={"symbol": pair})
    if resp.status_code != 200:
        return None
    stats = resp.json()

    lines = [
        f"Crypto {ticker}/USDT (Binance, live):",
        f"last price: {stats['lastPrice']}",
        f"24h change: {stats['priceChangePercent']}%",
        f"24h high/low: {stats['highPrice']} / {stats['lowPrice']}",
        f"24h volume: {stats['volume']} {ticker} ({stats['quoteVolume']} USDT)",
    ]

    klines = await client.get(
        f"{BINANCE_API}/klines",
        params={"symbol": pair, "interval": "1d", "limit": 14},
    )
    if klines.status_code == 200:
        lines.append("daily candles, last 14 days (date open close high low):")
        for k in klines.json():
            day = dt.datetime.fromtimestamp(k[0] / 1000, dt.timezone.utc).date()
            lines.append(f"{day} {k[1]} {k[4]} {k[2]} {k[3]}")
    return "\n".join(lines)


async def _fetch_stock(client: httpx.AsyncClient, ticker: str) -> str | None:
    resp = await client.get(
        f"{YAHOO_CHART_API}/{ticker}",
        params={"range": "1mo", "interval": "1d"},
        headers=YAHOO_HEADERS,
    )
    if resp.status_code != 200:
        return None
    results = resp.json().get("chart", {}).get("result")
    if not results:
        return None
    result = results[0]
    meta = result.get("meta", {})
    price = meta.get("regularMarketPrice")
    if price is None:
        return None

    lines = [
        f"Stock {ticker} ({meta.get('fullExchangeName') or meta.get('exchangeName', '?')}, "
        "Yahoo Finance, live):",
        f"last price: {price} {meta.get('currency', '')}".rstrip(),
    ]
    if meta.get("chartPreviousClose") is not None:
        lines.append(f"previous close: {meta['chartPreviousClose']}")
    if meta.get("fiftyTwoWeekHigh") is not None:
        lines.append(
            f"52-week high/low: {meta['fiftyTwoWeekHigh']} / {meta.get('fiftyTwoWeekLow')}"
        )

    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    closes = quote.get("close") or []
    if timestamps and closes:
        lines.append("daily closes, last month (date close):")
        for ts, close in zip(timestamps, closes):
            if close is None:
                continue
            day = dt.datetime.fromtimestamp(ts, dt.timezone.utc).date()
            lines.append(f"{day} {round(close, 4)}")
    return "\n".join(lines)
