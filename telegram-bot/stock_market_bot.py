# bot.py
# Telegram bot with three commands:
# 1) /screener
# 2) /stock_analyzer <TICKERS>
# 3) /market_overview
#
# Env:
#   TELEGRAM_BOT_TOKEN, OPENAI_API_KEY
#
# pip install:
#   python-telegram-bot==21.4 yfinance pandas pandas_ta numpy mplfinance feedparser requests openai

import os
from PIL import Image
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import io
import re
import time
import html
import json
import base64
import math
import urllib.parse
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta, timezone

import requests
import numpy as np
import pandas as pd
import pandas_ta as ta
import yfinance as yf
import mplfinance as mpf
from dataclasses import dataclass
from openai import OpenAI
from telegram import Update, InputFile
from telegram.ext import Application, CommandHandler, ContextTypes

# -----------------------------------------------------------------------------
# Global config
# -----------------------------------------------------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not OPENAI_API_KEY or not TELEGRAM_BOT_TOKEN:
    raise RuntimeError("Please set TELEGRAM_BOT_TOKEN and OPENAI_API_KEY environment variables.")

client = OpenAI(api_key=OPENAI_API_KEY)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bot")

MIN_ROWS_AFTER_INDICATORS = 120

# -----------------------------------------------------------------------------
# ========== Finviz Screener (Overview v=111) ==========
# -----------------------------------------------------------------------------
FINVIZ_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/118.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://finviz.com/screener.ashx?v=111",
}


def fetch_html(url: str, timeout: float = 12.0, retries: int = 2, sleep_between: float = 0.8) -> str:
    last_err = None
    for _ in range(1 + retries):
        try:
            resp = requests.get(url, headers=FINVIZ_HEADERS, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            last_err = e
            time.sleep(sleep_between)
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")

def parse_ts_block(html_text: str) -> List[str]:
    m = re.search(r"<!--\s*TS([\s\S]*?)TE\s*-->", html_text, re.IGNORECASE)
    tickers: List[str] = []
    if m:
        for line in m.group(1).splitlines():
            line = line.strip()
            if not line:
                continue
            symbol = line.split("|", 1)[0].strip()
            if re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,9}", symbol):
                tickers.append(symbol)
    return tickers

def parse_links_fallback(html_text: str) -> List[str]:
    tickers: List[str] = []
    seen = set()
    for m in re.finditer(r"quote\.ashx\?t=([A-Z0-9.\-]{1,10})", html_text):
        sym = m.group(1)
        if sym not in seen:
            seen.add(sym)
            tickers.append(sym)
    return tickers

def get_total_pages(html_text: str) -> int:
    m = re.search(r"Page\s+\d+\s*/\s*(\d+)", html_text)
    if m:
        try:
            return max(1, int(m.group(1)))
        except ValueError:
            return 1
    return 1

def add_row_offset(url: str, start_row: int) -> str:
    parsed = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    q["r"] = [str(start_row)]
    new_query = urllib.parse.urlencode(q, doseq=True)
    return urllib.parse.urlunparse(parsed._replace(query=new_query))

ROW_RE = re.compile(r'<tr\s+class="styled-row[^"]*"(?:[^>]*)>(.*?)</tr>', re.DOTALL | re.IGNORECASE)
TD_RE  = re.compile(r'<td\b[^>]*>(.*?)</td>', re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r'<[^>]+>')
WS_RE  = re.compile(r'\s+')

def _strip_tags(s: str) -> str:
    s = TAG_RE.sub('', s)
    s = html.unescape(s)
    s = WS_RE.sub(' ', s).strip()
    return s

def _to_float(s: Optional[str]) -> Optional[float]:
    if s is None: return None
    s = s.strip()
    if not s or s == '-': return None
    is_pct = s.endswith('%')
    s = s.replace(',', '').replace('%', '')
    try:
        val = float(s)
        return val if not is_pct else val
    except ValueError:
        return None

def _to_int(s: Optional[str]) -> Optional[int]:
    if s is None: return None
    s = s.replace(',', '').strip()
    if not s or s == '-': return None
    try:
        return int(float(s))
    except ValueError:
        return None

def _parse_market_cap(s: Optional[str]) -> Optional[float]:
    if not s or s == '-': return None
    s = s.strip().upper().replace(',', '')
    m = re.match(r'^(\d+(\.\d+)?)([KMBT])?$', s)
    if not m: return None
    val = float(m.group(1)); suf = m.group(3)
    mult = {'K': 1e3, 'M': 1e6, 'B': 1e9, 'T': 1e12}.get(suf, 1.0)
    return val * mult

def parse_finviz_overview_rows(html_text: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for row_html in ROW_RE.findall(html_text):
        tds = TD_RE.findall(row_html)
        if len(tds) < 11:
            continue
        cell = lambda idx: _strip_tags(tds[idx]) if idx < len(tds) else ''

        raw_ticker = cell(1)
        ticker = clean_ticker(raw_ticker)

        row = {
            "ticker":      ticker,
            "company":     cell(2),
            "sector":      cell(3),
            "industry":    cell(4),
            "country":     cell(5),
            "market_cap":  _parse_market_cap(cell(6)),
            "pe":          _to_float(cell(7)),
            "price":       _to_float(cell(8)),
            "change_pct":  _to_float(cell(9)),
            "volume":      _to_int(cell(10)),
        }
        if row["ticker"]:
            out.append(row)
    return out

def parse_finviz_screener(url: str, max_tickers: int = 10, sleep_each_page: float = 0.5) -> List[str]:
    all_syms: List[str] = []
    html_text = fetch_html(url)
    total_pages = get_total_pages(html_text)
    def harvest(page_html: str):
        nonlocal all_syms
        syms = parse_ts_block(page_html) or parse_links_fallback(page_html)
        for s in syms:
            if s not in all_syms:
                all_syms.append(s)
    harvest(html_text)
    if len(all_syms) >= max_tickers:
        return all_syms[:max_tickers]
    rows_per_page = 20
    for p in range(2, total_pages + 1):
        start_row = (p - 1) * rows_per_page + 1
        page_url = add_row_offset(url, start_row)
        page_html = fetch_html(page_url)
        harvest(page_html)
        if len(all_syms) >= max_tickers:
            break
        time.sleep(sleep_each_page)
    return all_syms[:max_tickers]

def parse_finviz_screener_rows(url: str, max_rows: int = 10, sleep_each_page: float = 0.5) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    html_text = fetch_html(url)
    total_pages = get_total_pages(html_text)
    def harvest(page_html: str):
        nonlocal rows
        page_rows = parse_finviz_overview_rows(page_html)
        for r in page_rows:
            if not any(x["ticker"] == r["ticker"] for x in rows):
                rows.append(r)
    harvest(html_text)
    if len(rows) >= max_rows:
        return rows[:max_rows]
    rows_per_page = 20
    for p in range(2, total_pages + 1):
        start_row = (p - 1) * rows_per_page + 1
        page_url = add_row_offset(url, start_row)
        page_html = fetch_html(page_url)
        harvest(page_html)
        if len(rows) >= max_rows:
            break
        time.sleep(sleep_each_page)
    return rows[:max_rows]

# -----------------------------------------------------------------------------
# ========== OpenAI helpers (JSON rating from rows; vision summary) ==========
# -----------------------------------------------------------------------------
SYSTEM_JSON = (
    "You are an expert swing-trading analyst. "
    "Return ONLY valid JSON (a list of objects). No prose, no code fences."
)

def rate_stocks_with_ai(stocks: List[dict], model: str = "gpt-4o-mini") -> List[dict]:
    """Given a list of Finviz rows, ask GPT to rate swing potential 0–10."""
    user_prompt = (
        "Evaluate the following stocks for the next 3–10 trading days using swing trading logic:\n"
        "- Price momentum (RSI/MACD trends, curling up), bollinger band zones, volume confirmation, not extended\n"
        "- Sector rotation & relative strength\n"
        "- Breakout/continuation patterns\n"
        "- Risk/reward & likely near-term upside.\n\n"
        "Rate each from 0–10 for bullish swing potential. Return only bullish ratings. Give your response in Russian with 3-4 sentence detailed explanation.\n"
        "Return ONLY a JSON array of objects like:\n"
        "[\n"
        '  {"ticker":"XYZ","score":8.4,"summary":"3-4 sentences reasoning"},\n'
        "  ...\n"
        "]\n\n"
        f"Stocks:\n{json.dumps(stocks, ensure_ascii=False)}"
    )
    resp = client.chat.completions.create(
        model=model,
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_JSON},
            {"role": "user", "content": user_prompt},
        ],
    )
    raw = resp.choices[0].message.content.strip()
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict) and "data" in obj and isinstance(obj["data"], list):
            return obj["data"]
        if isinstance(obj, list):
            return obj
        m = re.search(r"\[(.|\n|\r)*\]", raw)
        return json.loads(m.group(0)) if m else []
    except Exception:
        m = re.search(r"\[(.|\n|\r)*\]", raw)
        return json.loads(m.group(0)) if m else []

def rank_top(ai_ratings: List[dict], n: int = 5) -> List[dict]:
    clean = []
    for r in ai_ratings:
        print(r)
        try:
            t = str(r["ticker"]).upper().strip()
            s = float(r["score"])
            summary = str(r.get("summary", "")).strip()
            clean.append({"ticker": t, "score": s, "summary": summary})
        except Exception:
            continue
    return sorted(clean, key=lambda x: x["score"], reverse=True)[:n]

def b64_image(path: str) -> str:
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")

def call_openai_for_one_chart(
    ticker: str,
    facts: dict,
    weekly_chart_path: str,
    daily_chart_path: str | None = None,
    model: str = "gpt-5-mini"
) -> dict:
    """
    Sends BOTH weekly and (optionally) daily chart images to the model,
    along with structured facts. Returns a single JSON object.
    """
    content_blocks = [
        {"type": "text", "text": """Evaluate the stocks below for the next 1-2 months using swing-trading logic:
- Consider RSI/MACD trend (curling up vs. down), EMA stack, volume confirmation, and not being over-extended.
- Use the candlestick charts (weekly ~2y AND daily ~6m) for structure/pivots and timing.
- Identify if structure roughly aligns with an Elliott wave (optional, brief).
- Sector rotation & relative strength
- Breakout/continuation patterns from the charts
- Risk/reward & likely near-term upside.
- Return your output in Russian.

Return ONLY a JSON array (Russian fields) like:
[
  {"ticker":"XYZ","score":8.4,"wave":"3 (предварительно)","summary":"До 90 слов, максимум 5 предложения"}
]

Data:
"""}
    ]

    # Attach facts JSON
    content_blocks.append({"type": "text", "text": json.dumps([facts], ensure_ascii=False)})

    # Attach weekly chart (required)
    weekly_b64 = b64_image(weekly_chart_path)
    content_blocks.append({"type": "image_url", "image_url": {"url": weekly_b64}})

    # Attach daily chart (optional)
    if daily_chart_path and os.path.exists(daily_chart_path):
        daily_b64 = b64_image(daily_chart_path)
        content_blocks.append({"type": "image_url", "image_url": {"url": daily_b64}})

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_JSON},
            {"role": "user", "content": content_blocks},
        ],
    )
    raw = resp.choices[0].message.content.strip()

    # Parse robustly
    try:
        arr = json.loads(raw)
        if isinstance(arr, list) and arr:
            obj = arr[0]
            obj["ticker"] = str(obj.get("ticker", ticker)).upper()
            obj["score"] = float(obj.get("score", 0))
            obj["summary"] = str(obj.get("summary", "")).strip()
            obj["wave"] = str(obj.get("wave", "")).strip() if "wave" in obj else None
            return obj
    except Exception:
        pass

    m = re.search(r"\[(.|\n|\r)*\]", raw)
    if m:
        try:
            obj = json.loads(m.group(0))[0]
            obj["ticker"] = str(obj.get("ticker", ticker)).upper()
            obj["score"] = float(obj.get("score", 0))
            obj["summary"] = str(obj.get("summary", "")).strip()
            obj["wave"] = str(obj.get("wave", "")).strip() if "wave" in obj else None
            return obj
        except Exception:
            return {}

    return {}


# -----------------------------------------------------------------------------
# ========== Weekly chart + Indicators (curling logic) ==========
# -----------------------------------------------------------------------------
def _normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        raise RuntimeError("Empty DataFrame from yfinance")
    needed_price_fields = {"Open", "High", "Low", "Close", "Adj Close", "Volume"}
    if isinstance(df.columns, pd.MultiIndex):
        lvl0 = set(map(str, df.columns.get_level_values(0)))
        lvl1 = set(map(str, df.columns.get_level_values(1)))
        if needed_price_fields & lvl0:
            df = df.copy().droplevel(1, axis=1)
        elif needed_price_fields & lvl1:
            df = df.copy().droplevel(0, axis=1)
        else:
            raise KeyError(f"Could not find OHLCV level in MultiIndex: {df.columns}")
    def std_name(c: str) -> str:
        key = c.strip().lower().replace(" ", "")
        if key == "open": return "Open"
        if key == "high": return "High"
        if key == "low": return "Low"
        if key == "close": return "Close"
        if key == "adjclose": return "Adj Close"
        if key == "volume": return "Volume"
        return c
    df = df.rename(columns=lambda c: std_name(str(c)))
    required = {"Open", "High", "Low", "Close", "Volume"}
    have = set(df.columns)
    if not required.issubset(have):
        raise KeyError(f"Missing OHLCV columns. Have: {sorted(have)}; Need: {sorted(required)}")
    return df[["Open", "High", "Low", "Close", "Volume"]].copy()

def _to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    df = _normalize_ohlcv(df)
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)
    if getattr(df.index, "tz", None) is not None:
        try:
            df.index = df.index.tz_convert(None)
        except Exception:
            df.index = df.index.tz_localize(None)
    weekly = (
        df.resample("W-FRI", label="right", closed="right")
          .agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"})
          .dropna()
    )
    return weekly

def save_weekly_chart(ticker: str, outfile: str | None = None, add_ema: tuple[int, int] = (20, 50)) -> str:
    raw = yf.download(ticker, period="2y", interval="1d", auto_adjust=False, progress=False)
    if raw is None or raw.empty:
        raise RuntimeError(f"No data for {ticker}")
    w = _to_weekly(raw)
    for length in add_ema:
        w[f"EMA{length}"] = w["Close"].ewm(span=length, adjust=False).mean()
    ap = [mpf.make_addplot(w[f"EMA{length}"]) for length in add_ema]
    if outfile is None:
        outfile = f"{ticker}_weekly_2y.png"
    mpf.plot(
        w[["Open", "High", "Low", "Close", "Volume"]],
        type="candle",
        volume=True,
        addplot=ap,
        style="yahoo",
        title=f"{ticker} — Weekly (Last 2 Years)",
        ylabel="Price",
        ylabel_lower="Volume",
        figratio=(16, 9),
        figscale=1.1,
        savefig=dict(fname=outfile, dpi=160, bbox_inches="tight"),
    )
    return outfile

def save_daily_chart(ticker: str, outfile: str | None = None, add_ema: tuple[int, int] = (20, 50)) -> str:
    """Generate daily chart for last 6 months"""
    raw = yf.download(ticker, period="6mo", interval="1d", auto_adjust=False, progress=False)
    if raw is None or raw.empty:
        raise RuntimeError(f"No data for {ticker}")
    df = _normalize_ohlcv(raw)
    for length in add_ema:
        df[f"EMA{length}"] = df["Close"].ewm(span=length, adjust=False).mean()
    ap = [mpf.make_addplot(df[f"EMA{length}"]) for length in add_ema]
    if outfile is None:
        outfile = f"{ticker}_daily_6m.png"
    mpf.plot(
        df[["Open", "High", "Low", "Close", "Volume"]],
        type="candle",
        volume=True,
        addplot=ap,
        style="yahoo",
        title=f"{ticker} — Daily (Last 6 Months)",
        ylabel="Price",
        ylabel_lower="Volume",
        figratio=(16, 9),
        figscale=1.1,
        savefig=dict(fname=outfile, dpi=160, bbox_inches="tight"),
    )
    return outfile

def rsi_curling_up(rsi: pd.Series, k: int = 5, need_at_least: int = 3):
    if rsi is None or len(rsi) < max(7, k + 2) or rsi.isna().tail(k + 2).any():
        return False, 0, {"reason": "insufficient data"}
    r = rsi.dropna()
    d1 = r.diff(); d2 = d1.diff()
    c1 = d1.iloc[-1] > 0
    recent_d1 = d1.tail(k - 1)
    c2 = (recent_d1 > 0).sum() >= ((k - 1) // 2 + 1)
    c3 = (recent_d1.iloc[:-1] <= 0).any() and (d1.iloc[-1] > 0)
    c4 = d2.tail(3).mean() > 0
    y = r.tail(k).to_numpy(); x = np.arange(len(y))
    slope = np.polyfit(x, y, 1)[0] if len(y) >= 2 else 0.0
    c5 = slope > 0
    short_mean = r.rolling(5).mean().iloc[-1]
    c6 = r.iloc[-1] > short_mean
    flags = {"d1>0": c1, "majority_up": c2, "turn_pos": c3, "accel_pos": c4, "reg_slope_pos": c5, "rsi>rsi_ma5": c6}
    score = int(sum(flags.values()))
    return score >= need_at_least, score, {**flags, "slope": float(slope)}

def macd_curling_up(df: pd.DataFrame, k: int = 5, need_at_least: int = 3,
                    macd_col: str = "MACD_12_26_9",
                    sig_col: str = "MACDs_12_26_9",
                    hist_col: str = "MACDh_12_26_9"):
    if hist_col not in df.columns or df[hist_col].isna().all():
        return False, 0, {"reason": "missing macd histogram"}
    h = df[hist_col].dropna()
    if len(h) < max(7, k + 2):
        return False, 0, {"reason": "insufficient data"}
    d1 = h.diff(); d2 = d1.diff()
    c1 = d1.iloc[-1] > 0
    recent_d1 = d1.tail(k - 1)
    c2 = (recent_d1 > 0).sum() >= ((k - 1) // 2 + 1)
    c3 = (recent_d1.iloc[:-1] <= 0).any() and (d1.iloc[-1] > 0)
    c4 = d2.tail(3).mean() > 0
    y = h.tail(k).to_numpy(); x = np.arange(len(y))
    lr_slope = np.polyfit(x, y, 1)[0] if len(y) >= 2 else 0.0
    c5 = lr_slope > 0
    hist_pos = h.iloc[-1] > 0
    flags = {"d1>0": c1, "majority_up": c2, "turn_pos": c3, "accel_pos": c4, "reg_slope_pos": c5, "hist>0": hist_pos}
    score = int(sum(flags.values()))
    return score >= need_at_least, score, {**flags, "slope": float(lr_slope)}

def clean_ticker(raw: str) -> str:
    """
    Извлекает тикер после символа '>'.
    Примеры:
      '...">AAPL' → 'AAPL'
      '...">WDC'  → 'WDC'
    """
    if not raw:
        return raw
    m = re.search(r'>([A-Za-z0-9\-\._]+)$', raw.strip())
    if m:
        return m.group(1).upper()

    # fallback: если нет '>', берём только первую "слово-подобную" часть
    m2 = re.search(r'\b([A-Za-z0-9\-\._]{1,10})\b', raw)
    return m2.group(1).upper() if m2 else raw.upper()


def enrich_rows_with_indicators(rows: List[Dict[str, Any]]) -> None:
    """
    Для каждого тикера в rows:
    - берёт df через get_stock_data(ticker)
    - из последней строки вытаскивает RSI (df['rsi']),
      MACD histogram (df['MACDh_12_26_9']),
    - считает Bollinger Bands и определяет зону: lower/middle/upper.

    Результат пишется прямо в словари rows:
      r["rsi_14"], r["macd_hist"], r["bb_zone"]
    """
    for r in rows:
        # print(r)
        raw = r.get("ticker")
        if not raw:
            continue
        
        ticker = clean_ticker(raw)
        if not ticker:
            continue

        try:
            df = get_stock_data(ticker)
            if df is None or df.empty:
                continue

            last = df.iloc[-1]
            close = float(last["Close"])

            # из get_stock_data уже есть:
            # - rsi
            # - MACDh_12_26_9 (гистограмма)
            rsi_val = last.get("rsi", None)
            macd_hist = last.get("MACDh_12_26_9", None)

            # приводим к float, если не NaN
            rsi_val = float(rsi_val) if pd.notna(rsi_val) else None
            macd_hist = float(macd_hist) if pd.notna(macd_hist) else None

            bb_zone = None
            try:
                bb = ta.bbands(df["Close"], length=20, std=2)
                if bb is not None and not bb.empty:
                    bb_last = bb.iloc[-1]

                    # находим колонки нижней и верхней полосы по имени
                    bbl_col = next(c for c in bb.columns if "BBL" in c)
                    bbu_col = next(c for c in bb.columns if "BBU" in c)

                    bbl = float(bb_last[bbl_col])
                    bbu = float(bb_last[bbu_col])
                    if close > bbu:
                        bb_zone = "above_upper_limit"
                    elif close < bbl:
                        bb_zone = "below_lower_limit"
                    elif close >= bbl and close <= bbu:
                        # Inside bands: lower/middle/upper zone
                        pos = (close - bbl) / (bbu - bbl)
                        if pos < 0.33:
                            bb_zone = "lower_zone"
                        elif pos < 0.66:
                            bb_zone = "middle_zone"
                        else:
                            bb_zone = "upper_zone"
            except Exception as e:
                log.warning(f"BBANDS failed for {ticker}: {e}")

            r['ticker_short'] = ticker
            r["rsi_14"] = round(rsi_val, 1) if rsi_val is not None else None
            r["macd_hist"] = round(macd_hist, 4) if macd_hist is not None else None
            r["bb_zone"] = bb_zone

        except Exception as e:
            log.warning(f"enrich_rows_with_indicators error for {ticker}: {e}")


def get_stock_data(ticker: str, periods=("6mo", "1y", "2y"), interval="1d") -> pd.DataFrame:
    last_err = None
    for p in periods:
        try:
            df = yf.Ticker(ticker).history(period=p, interval=interval, auto_adjust=False)
            if df is None or df.empty:
                continue
            df.rename(columns=str.title, inplace=True)
            df["rsi"] = ta.rsi(df["Close"], length=14)
            macd = ta.macd(df["Close"], fast=12, slow=26, signal=9)
            if macd is not None:
                df = pd.concat([df, macd], axis=1)
            df["ema20"]  = ta.ema(df["Close"], length=20)
            df["ema50"]  = ta.ema(df["Close"], length=50)
            df["ema200"] = ta.ema(df["Close"], length=200)
            df["avg_vol"] = df["Volume"].rolling(20, min_periods=1).mean()
            df["atr14"] = ta.atr(df["High"], df["Low"], df["Close"], length=14)
            df.dropna(inplace=True)
            if len(df) >= MIN_ROWS_AFTER_INDICATORS:
                return df
            last_ok_df = df.copy()
        except Exception as e:
            last_err = e
            continue
    if 'last_ok_df' in locals() and not last_ok_df.empty:
        return last_ok_df
    if last_err:
        log.warning(f"{ticker}: failed to fetch usable data: {last_err}")
    return pd.DataFrame()

def compute_bullish_factors(df: pd.DataFrame) -> dict:
    if df is None or df.empty or len(df) < 10:
        return {
            "rsi": None, "rsi_slope": None,
            "macd_hist": None, "macd_slope": None,
            "vol_ratio": None, "bullish_score": 0.0,
            "rsi_curl": False, "rsi_curl_score": 0, "rsi_lr_slope": 0.0,
            "macd_curl": False, "macd_curl_score": 0, "macd_lr_slope": 0.0,
            "price_gt_ema20": False, "ema20_gt_ema50": False, "ema50_gt_ema200": False,
            "ema_stack": None, "ema_stack_score": 0,
        }
    latest = df.iloc[-1]
    prev_n = 5 if len(df) > 5 else max(1, len(df) - 1)
    prev = df.iloc[-(prev_n + 1)]
    # RSI
    rsi = float(latest.get("rsi", np.nan))
    rsi_prev = float(prev.get("rsi", np.nan))
    rsi_slope = 0.0 if (np.isnan(rsi_prev) or rsi_prev == 0) else (rsi - rsi_prev) / rsi_prev * 100.0
    is_rsi_curl, rsi_curl_score, rsi_curl_details = rsi_curling_up(df["rsi"], k=5, need_at_least=3)
    rsi_lr_slope = float(rsi_curl_details.get("slope", 0.0))
    # MACD
    macd_hist = float(latest.get("MACDh_12_26_9", 0.0))
    macd_hist_prev = float(prev.get("MACDh_12_26_9", 0.0))
    macd_slope = macd_hist - macd_hist_prev
    is_macd_curl, macd_curl_score, macd_details = macd_curling_up(df, k=5, need_at_least=3)
    macd_lr_slope = float(macd_details.get("slope", 0.0))
    # Volume & EMAs
    avg_vol = float(latest.get("avg_vol", 0.0))
    vol_ratio = float(latest.get("Volume", 0.0)) / (avg_vol if avg_vol > 0 else 1.0)
    ema20 = float(latest.get("ema20", np.nan))
    ema50 = float(latest.get("ema50", np.nan))
    ema200 = float(latest.get("ema200", np.nan))
    close = float(latest.get("Close", np.nan))
    price_gt_ema20 = bool(close > ema20) if not np.isnan(ema20) and not np.isnan(close) else False
    ema20_gt_ema50 = bool(ema20 > ema50) if not np.isnan(ema20) and not np.isnan(ema50) else False
    ema50_gt_ema200 = bool(ema50 > ema200) if not np.isnan(ema50) and not np.isnan(ema200) else False
    def rel(a, b): return ">" if a > b else "<" if a < b else "="
    if not any(np.isnan(x) for x in [close, ema20, ema50, ema200]):
        ema_stack = f"P{rel(close, ema20)}20{rel(ema20, ema50)}50{rel(ema50, ema200)}200"
    else:
        ema_stack = None
    ema_stack_score = int(price_gt_ema20) + int(ema20_gt_ema50) + int(ema50_gt_ema200)
    # Score
    score = 0.0
    if not np.isnan(rsi) and rsi > 55: score += 1.5
    if rsi_slope > 0: score += 1.0
    if macd_hist > 0: score += 2.0
    if macd_slope > 0: score += 1.5
    if vol_ratio > 1.5: score += 1.5
    if ema_stack_score == 3: score += 2.0
    if is_rsi_curl: score += 0.8
    if is_macd_curl: score += 0.8
    score = min(round(score, 1), 10.0)
    return {
        "rsi": round(rsi, 2) if not np.isnan(rsi) else None,
        "rsi_slope": round(rsi_slope, 2),
        "rsi_curl": bool(is_rsi_curl),
        "rsi_curl_score": int(rsi_curl_score),
        "rsi_lr_slope": round(rsi_lr_slope, 4),
        "macd_hist": round(macd_hist, 4),
        "macd_slope": round(macd_slope, 4),
        "macd_curl": bool(is_macd_curl),
        "macd_curl_score": int(macd_curl_score),
        "macd_lr_slope": round(macd_lr_slope, 4),
        "vol_ratio": round(vol_ratio, 2),
        "price_gt_ema20": price_gt_ema20,
        "ema20_gt_ema50": ema20_gt_ema50,
        "ema50_gt_ema200": ema50_gt_ema200,
        "ema_stack": ema_stack,
        "ema_stack_score": ema_stack_score,
    }

def compute_sr_zones(df: pd.DataFrame, lookback: int = 5, history_days: int = 120,
                     cluster_tol_atr: float = 0.5, zone_width_atr: float = 0.5):
    if df is None or df.empty:
        return {"price": None, "atr": None, "resistances": [], "supports": []}
    recent_len = min(history_days, len(df))
    recent = df.iloc[-recent_len:].copy()
    price = float(df["Close"].iloc[-1])
    atr = float(df["atr14"].iloc[-1]) if "atr14" in df.columns else float(ta.atr(df["High"], df["Low"], df["Close"], length=14).iloc[-1])
    def find_swings(series: pd.Series, lookback: int = 5, kind: str = "high") -> pd.Index:
        if len(series) < (2 * lookback + 1):
            return pd.Index([])
        if kind == "high":
            roll = series.rolling(window=2 * lookback + 1, center=True).max()
            idx = series[(series == roll) & series.notna()].index
        else:
            roll = series.rolling(window=2 * lookback + 1, center=True).min()
            idx = series[(series == roll) & series.notna()].index
        return idx
    def cluster_levels(levels: np.ndarray, tolerance: float) -> List[float]:
        if levels is None or len(levels) == 0:
            return []
        levels = np.sort(levels.astype(float))
        clusters, current = [], [levels[0]]
        for x in levels[1:]:
            if abs(x - np.mean(current)) <= tolerance:
                current.append(x)
            else:
                clusters.append(float(np.mean(current)))
                current = [x]
        clusters.append(float(np.mean(current)))
        return clusters
    def nearest_zones(price: float, resistances: list[float], supports: list[float], n: int = 2):
        rs = sorted([r for r in resistances if r > price], key=lambda x: x - price)[:n]
        ss = sorted([s for s in supports if s < price], key=lambda x: price - x)[:n]
        return rs, ss
    swing_high_idx = find_swings(recent["High"], lookback=lookback, kind="high")
    swing_low_idx  = find_swings(recent["Low"],  lookback=lookback, kind="low")
    swing_highs = recent.loc[swing_high_idx, "High"].values if len(swing_high_idx) else np.array([])
    swing_lows  = recent.loc[swing_low_idx,  "Low" ].values if len(swing_low_idx)  else np.array([])
    tol = max(cluster_tol_atr * atr, 0.01)
    res_levels = cluster_levels(swing_highs, tolerance=tol)
    sup_levels = cluster_levels(swing_lows,  tolerance=tol)
    resistances, supports = nearest_zones(price, res_levels, sup_levels, n=2)
    half_width = max(zone_width_atr * atr, 0.01)
    res_zones = [{"center": round(r, 2), "low": round(r - half_width, 2), "high": round(r + half_width, 2)} for r in resistances]
    sup_zones = [{"center": round(s, 2), "low": round(s - half_width, 2), "high": round(s + half_width, 2)} for s in supports]
    return {"price": round(price, 2), "atr": round(atr, 2), "resistances": res_zones, "supports": sup_zones}

def analyze_tickers(tickers: List[str]) -> List[Dict[str, Any]]:
    out = []
    for t in tickers:
        try:
            df = get_stock_data(t)
            if df.empty:
                continue
            bull = compute_bullish_factors(df)
            sr = compute_sr_zones(df)
            row = {"ticker": t, **bull, **sr}
            out.append(row)
        except Exception as e:
            log.warning(f"analyze_tickers error for {t}: {e}")
    return out


# -----------------------------------------------------------------------------
# ========== Strategy analyzer: A+, B, C daily setups ==========
# -----------------------------------------------------------------------------
def _r2(x: float | None) -> float | None:
    if x is None or pd.isna(x):
        return None
    return round(float(x), 2)

def _pct(a: float, b: float) -> float:
    return (a / b - 1.0) * 100.0 if b else 0.0

def _recent_high(df: pd.DataFrame, n: int = 45) -> float:
    return float(df["High"].tail(n).max())

def _recent_low(df: pd.DataFrame, n: int = 45) -> float:
    return float(df["Low"].tail(n).min())

def _level_centers(zones: list[dict]) -> list[float]:
    out = []
    for z in zones or []:
        try:
            out.append(float(z.get("center")))
        except Exception:
            continue
    return out

def _nearest_resistance(row: dict, price: float) -> float | None:
    levels = [x for x in _level_centers(row.get("resistances", [])) if x > price * 1.01]
    return min(levels) if levels else None

def _company_profile(ticker: str) -> dict:
    try:
        info = yf.Ticker(ticker).info or {}
        return {
            "name": info.get("longName") or info.get("shortName") or ticker,
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "summary": info.get("longBusinessSummary"),
        }
    except Exception:
        return {"name": ticker, "sector": None, "industry": None, "summary": None}

def _company_text(profile: dict) -> str:
    summary = profile.get("summary")
    if summary:
        parts = [p.strip() for p in summary.split(". ") if p.strip()]
        return ". ".join(parts[:2]) + "."
    sector = profile.get("sector") or "сектор неизвестен"
    industry = profile.get("industry")
    return f"{sector}{', индустрия: ' + industry if industry else ''}."

def _strategy_label(name: str) -> str:
    return {
        "A+": "A+ — лидер с откатом к EMA 9/21",
        "B": "B — лидер после коррекции / база",
        "C": "C — новая Stage 2 после EMA200",
        "NONE": "Стратегия не пройдена",
    }.get(name, "Стратегия не пройдена")

def save_strategy_daily_chart(ticker: str, df: pd.DataFrame, outfile: str | None = None) -> str:
    chart_df = df.tail(190).copy()
    for length in (9, 21, 50, 200):
        chart_df[f"EMA{length}"] = chart_df["Close"].ewm(span=length, adjust=False).mean()
    ap = [
        mpf.make_addplot(chart_df["EMA9"], color="#1f77b4", width=0.9),
        mpf.make_addplot(chart_df["EMA21"], color="#ff7f0e", width=1.0),
        mpf.make_addplot(chart_df["EMA50"], color="#9467bd", width=1.0),
        mpf.make_addplot(chart_df["EMA200"], color="#d62728", width=1.1),
    ]
    if outfile is None:
        outfile = f"{ticker}_strategy_daily.png"
    mpf.plot(
        chart_df[["Open", "High", "Low", "Close", "Volume"]],
        type="candle",
        volume=True,
        addplot=ap,
        style="yahoo",
        title=f"{ticker} — Daily Strategy, EMA 9/21/50/200",
        ylabel="Price",
        ylabel_lower="Volume",
        figratio=(16, 9),
        figscale=1.15,
        savefig=dict(fname=outfile, dpi=160, bbox_inches="tight"),
    )
    return outfile

def analyze_strategy_setup(ticker: str) -> dict:
    df = get_stock_data(ticker, periods=("2y",), interval="1d")
    if df.empty:
        raise RuntimeError(f"No data for {ticker}")

    close = df["Close"]
    for length in (9, 21, 50, 200):
        df[f"ema{length}"] = close.ewm(span=length, adjust=False).mean()
    last = df.iloc[-1]
    price = float(last["Close"])
    ema9, ema21, ema50, ema200 = [float(last[f"ema{x}"]) for x in (9, 21, 50, 200)]
    atr = float(last.get("atr14", ta.atr(df["High"], df["Low"], df["Close"], length=14).iloc[-1]))
    vol_ma50 = df["Volume"].rolling(50, min_periods=1).mean().iloc[-1]
    vol_ratio50 = float(last["Volume"] / vol_ma50) if vol_ma50 else 0.0
    recent_vol_ratio = float((df["Volume"].tail(3) / df["Volume"].rolling(50, min_periods=1).mean().tail(3)).mean())
    recent_range = float(((df["High"] - df["Low"]) / df["Close"]).tail(3).mean())
    vdu = recent_vol_ratio <= 0.70 and recent_range <= 0.03
    stacked = price > ema9 > ema21 > ema50 > ema200
    near_fast_ema = abs(_pct(price, ema9)) <= 4 or abs(_pct(price, ema21)) <= 4

    sr = compute_sr_zones(df, history_days=180)
    row = {"resistances": sr.get("resistances", []), "supports": sr.get("supports", [])}
    box_high = _recent_high(df, 45)
    box_low = _recent_low(df, 45)
    box_depth = _pct(box_high, box_low)
    pivot_df = df.iloc[:-3] if len(df) > 63 else df
    pivot = _recent_high(pivot_df, 60)
    extended = _pct(price, pivot) > 5 if pivot else False
    under_sample = df.tail(120).head(100) if len(df) >= 220 else df.tail(120)
    was_under_200 = bool((under_sample["Close"] < under_sample["ema200"]).any()) if "ema200" in under_sample else False

    if stacked and near_fast_ema and (vdu or vol_ratio50 <= 0.85) and not extended:
        strategy = "A+"
    elif price > ema200 and price >= ema50 * 0.98 and price <= pivot * 1.03 and box_depth <= 35 and not stacked:
        strategy = "B"
    elif price > ema200 and (abs(_pct(price, ema200)) <= 12 or ema50 > ema200 * 0.98) and (was_under_200 or ema50 > ema200):
        strategy = "C"
    else:
        strategy = "NONE"

    resistance = _nearest_resistance(row, price)
    if strategy == "A+":
        entry = max(min(ema9, price), ema21)
        stop = min(ema21, _recent_low(df, 15)) - max(0.5 * atr, entry * 0.01)
        target1 = resistance or price * 1.08
        target2 = max(target1 * 1.06, entry + 2 * (entry - stop))
    elif strategy == "B":
        entry = min(box_high * 1.01, price * 1.03)
        stop = max(box_low * 0.99, entry * 0.90)
        target1 = entry + (box_high - box_low)
        target2 = entry + 1.5 * (box_high - box_low)
    elif strategy == "C":
        entry = max(ema50, ema200) * 1.01
        stop = min(ema200, _recent_low(df, 30)) * 0.98
        target1 = resistance or price * 1.12
        target2 = max(target1 * 1.08, entry + 2 * (entry - stop))
    else:
        entry, stop, target1, target2 = None, price - 1.7 * atr, resistance or price * 1.10, None

    profile = _company_profile(ticker)
    sup_txt = ", ".join([f"${z['center']:.2f}" for z in row["supports"][:3]]) or "рядом нет"
    res_txt = ", ".join([f"${z['center']:.2f}" for z in row["resistances"][:3]]) or "рядом нет"
    business = _company_text(profile)
    name = profile.get("name") or ticker

    if strategy == "A+":
        scenario = (
            f"*{name} ({ticker})*\nЧто делает компания: {business}\n\n"
            f"Стратегия: *{_strategy_label(strategy)}*. EMA выстроены правильно: цена > EMA9 > EMA21 > EMA50 > EMA200, "
            f"а откат идет около EMA 9/21 на легком объеме ({vol_ratio50:.2f}x от 50-дневного среднего). "
            f"Бычий сценарий: вход около ${entry:.2f} при удержании EMA9/EMA21, цели ${target1:.2f} и ${target2:.2f}, стоп около ${stop:.2f}. "
            f"Медвежий сценарий: закрытие ниже EMA21 или ближайшей поддержки ломает качество A+; поддержки: {sup_txt}; сопротивления: {res_txt}."
        )
    elif strategy == "B":
        scenario = (
            f"*{name} ({ticker})*\nЧто делает компания: {business}\n\n"
            f"Стратегия: *{_strategy_label(strategy)}*. Бумага восстановилась после коррекции и строит box-channel примерно ${box_low:.2f}-${box_high:.2f}. "
            f"Бычий сценарий: breakout выше ${box_high:.2f} на объеме выше среднего, вход около ${entry:.2f}, стоп ${stop:.2f}, цели ${target1:.2f} и ${target2:.2f}. "
            f"Внутри канала идея только от нижней границы при удержании поддержки; медвежий сценарий — закрытие ниже ${box_low:.2f}; поддержки: {sup_txt}; сопротивления: {res_txt}."
        )
    elif strategy == "C":
        scenario = (
            f"*{name} ({ticker})*\nЧто делает компания: {business}\n\n"
            f"Стратегия: *{_strategy_label(strategy)}*. Акция выходит из зоны под/около EMA200 и пытается перейти в новую Stage 2. "
            f"Бычий сценарий: вход после удержания EMA200/EMA50 около ${entry:.2f}, стоп ${stop:.2f}, цели ${target1:.2f} и ${target2:.2f}. "
            f"Медвежий сценарий: возврат ниже EMA200 отменяет ранний разворот; поддержки: {sup_txt}; сопротивления: {res_txt}."
        )
    else:
        scenario = (
            f"*{name} ({ticker})*\nЧто делает компания: {business}\n\n"
            f"Стратегия: *не пройдена*. Сейчас нет чистого A+, B или C сетапа по дневному графику: "
            f"цена ${price:.2f}, EMA9 ${ema9:.2f}, EMA21 ${ema21:.2f}, EMA50 ${ema50:.2f}, EMA200 ${ema200:.2f}, объем {vol_ratio50:.2f}x. "
            f"Для бычьего сценария нужно либо stacked EMA с легким откатом к EMA9/21, либо breakout из базы, либо подтвержденный reclaim EMA200. "
            f"Медвежий сценарий — потеря ближайшей поддержки; поддержки: {sup_txt}; сопротивления: {res_txt}."
        )

    return {"ticker": ticker, "strategy": strategy, "message": scenario, "df": df}

async def strategy_analyzer_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args or []
    if not args:
        await update.message.reply_text("Usage: /strategy_analyzer TICKER1 TICKER2 ...")
        return

    tickers = [a.upper() for a in args[:4]]
    await update.message.reply_text(f"Проверяю стратегии A+, B, C: {', '.join(tickers)} ...")

    outdir = "./charts"
    os.makedirs(outdir, exist_ok=True)
    for ticker in tickers:
        chart_path = None
        try:
            result = analyze_strategy_setup(ticker)
            chart_path = os.path.join(outdir, f"{ticker}_strategy_daily.png")
            save_strategy_daily_chart(ticker, result["df"], outfile=chart_path)
            with open(chart_path, "rb") as f:
                await update.message.reply_photo(
                    photo=InputFile(f),
                    caption=result["message"][:1024],
                    parse_mode="Markdown",
                )
        except Exception as e:
            log.error(f"strategy_analyzer_cmd error for {ticker}: {e}", exc_info=True)
            await update.message.reply_text(f"{ticker}: проверка не удалась - {e}")
        finally:
            try:
                if chart_path and os.path.exists(chart_path):
                    os.remove(chart_path)
            except Exception:
                pass# -----------------------------------------------------------------------------
# ========== Market overview: sectors + indices + crypto + headlines ==========
# -----------------------------------------------------------------------------
# ---- Sector rotation (exact daily module) ----
SECTORS = {
    "XLK": "Technology",
    "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples",
    "XLE": "Energy",
    "XLF": "Financials",
    "XLV": "Health Care",
    "XLI": "Industrials",
    "XLB": "Materials",
    "XLU": "Utilities",
    "XLRE": "Real Estate",
    "XLC": "Communication Services",
}
BENCH = "SPY"
HORIZONS = {"1D": 1, "5D": 5, "1M": 21, "3M": 63, "1Y": 252}
CYCLICAL = {"XLK", "XLY", "XLI", "XLB", "XLE", "XLF", "XLC"}
DEFENSIVE = {"XLP", "XLV", "XLU", "XLRE"}


def _pct_change(series: pd.Series, periods: int) -> float:
    if len(series) <= periods or periods <= 0: return np.nan
    last = float(series.iloc[-1]); prev = float(series.iloc[-1 - periods])
    if prev == 0 or math.isnan(prev): return np.nan
    return (last / prev - 1.0) * 100.0

def combine_charts(weekly_path: str, daily_path: str, out_path: str, mode: str = "vertical") -> str:
    """
    Combine weekly and daily chart images into one file.
    mode: "vertical" (stack) or "horizontal" (side-by-side).
    Returns out_path.
    """
    if not (weekly_path and os.path.exists(weekly_path)):
        raise FileNotFoundError("Weekly chart not found")
    if not (daily_path and os.path.exists(daily_path)):
        # If daily is missing, just copy weekly as combined
        Image.open(weekly_path).save(out_path)
        return out_path

    img_w = Image.open(weekly_path).convert("RGB")
    img_d = Image.open(daily_path).convert("RGB")

    # Normalize widths for a clean merge
    if mode == "vertical":
        target_w = max(img_w.width, img_d.width)
        # resize both to same width, keep aspect ratio
        def _rescale_to_width(im, w):
            if im.width == w: return im
            h = int(im.height * (w / im.width))
            return im.resize((w, h), Image.LANCZOS)
        img_w = _rescale_to_width(img_w, target_w)
        img_d = _rescale_to_width(img_d, target_w)

        combined = Image.new("RGB", (target_w, img_w.height + img_d.height), (255, 255, 255))
        combined.paste(img_w, (0, 0))
        combined.paste(img_d, (0, img_w.height))
    else:  # horizontal
        target_h = max(img_w.height, img_d.height)
        def _rescale_to_height(im, h):
            if im.height == h: return im
            w = int(im.width * (h / im.height))
            return im.resize((w, h), Image.LANCZOS)
        img_w = _rescale_to_height(img_w, target_h)
        img_d = _rescale_to_height(img_d, target_h)

        combined = Image.new("RGB", (img_w.width + img_d.width, target_h), (255, 255, 255))
        combined.paste(img_w, (0, 0))
        combined.paste(img_d, (img_w.width, 0))

    combined.save(out_path, format="PNG", optimize=True)
    return out_path

def _download_closes(tickers: List[str]) -> pd.DataFrame:
    raw = yf.download(tickers, period="5y", interval="1d", auto_adjust=False, progress=False, group_by="ticker")
    if isinstance(raw.columns, pd.MultiIndex):
        closes = {}
        for t in tickers:
            try:
                closes[t] = raw[(t, "Close")]
            except Exception:
                pass
        df = pd.DataFrame(closes).dropna(how="all")
    else:
        if "Close" in raw.columns:
            df = raw["Close"].copy()
        else:
            raise RuntimeError("Unexpected yfinance frame (no Close)")
    df = df.ffill().dropna(how="any")
    return df.tail(300)

def _relative_strength_slope(ratio: pd.Series, window: int) -> float:
    r = ratio.dropna().tail(window)
    if len(r) < 2: return 0.0
    x = np.arange(len(r))
    return float(np.polyfit(x, r.values, 1)[0])

def compute_sector_table() -> Tuple[pd.DataFrame, Dict]:
    tickers = list(SECTORS.keys()) + [BENCH]
    close = _download_closes(tickers)
    rows = []
    for t, name in SECTORS.items():
        s = close[t]
        row = {
            "sector_etf": t, "name": name,
            "1D": _pct_change(s, HORIZONS["1D"]),
            "5D": _pct_change(s, HORIZONS["5D"]),
            "1M": _pct_change(s, HORIZONS["1M"]),
            "3M": _pct_change(s, HORIZONS["3M"]),
            "1Y": _pct_change(s, HORIZONS["1Y"]),
        }
        ratio = (close[t] / close[BENCH]).dropna()
        row["RS_21d_slope"] = _relative_strength_slope(ratio, 21)
        row["RS_63d_slope"] = _relative_strength_slope(ratio, 63)
        rows.append(row)
    df = pd.DataFrame(rows)
    
    # Add rank columns BEFORE using them
    def _rank_series(values: pd.Series) -> pd.Series:
        return values.rank(ascending=False, method="min")
    
    for h in ("1D", "5D", "1M", "3M", "1Y"):
        df[f"rank_{h}"] = _rank_series(df[h])
    
    def _rot_flag(r):
        cond_in  = (pd.notna(r["1M"]) and r["1M"] < 0) and (pd.notna(r["5D"]) and r["5D"] > 0)
        cond_out = (pd.notna(r["1M"]) and r["1M"] > 0) and (pd.notna(r["5D"]) and r["5D"] < 0)
        if cond_in:  return "rotation_in"
        if cond_out: return "rotation_out"
        return "none"
    df["rotation_flag"] = df.apply(_rot_flag, axis=1)
    
    # theme
    top_n = 4
    leaders_1m = set(df.sort_values("1M", ascending=False).head(top_n)["sector_etf"])
    leaders_5d = set(df.sort_values("5D", ascending=False).head(top_n)["sector_etf"])
    leaders = leaders_1m.union(leaders_5d)
    cyc_count = len(leaders.intersection(CYCLICAL))
    def_count = len(leaders.intersection(DEFENSIVE))
    if cyc_count - def_count >= 2: theme = "cyclical_lead"
    elif def_count - cyc_count >= 2: theme = "defensive_lead"
    else: theme = "mixed"
    meta = {
        "theme": {"leaders": sorted(leaders), "cyclical": cyc_count, "defensive": def_count, "inferred": theme}
    }
    view = df.sort_values(["5D", "1M", "RS_21d_slope"], ascending=[False, False, False]).reset_index(drop=True)
    return view, meta

def to_json_payload(table: pd.DataFrame, meta: Dict) -> Dict:
    rows = []
    for _, r in table.iterrows():
        rows.append({
            "sector_etf": r["sector_etf"], "name": r["name"],
            "perf_1d": float(r["1D"]) if pd.notna(r["1D"]) else None,
            "perf_5d": float(r["5D"]) if pd.notna(r["5D"]) else None,
            "perf_1m": float(r["1M"]) if pd.notna(r["1M"]) else None,
            "perf_3m": float(r["3M"]) if pd.notna(r["3M"]) else None,
            "perf_1y": float(r["1Y"]) if pd.notna(r["1Y"]) else None,
            "rs_21d_slope": float(r["RS_21d_slope"]) if pd.notna(r["RS_21d_slope"]) else None,
            "rs_63d_slope": float(r["RS_63d_slope"]) if pd.notna(r["RS_63d_slope"]) else None,
            "rotation_flag": r["rotation_flag"],
            "rank": {"1D": int(r["rank_1D"]), "5D": int(r["rank_5D"]),
                     "1M": int(r["rank_1M"]), "3M": int(r["rank_3M"]), "1Y": int(r["rank_1Y"])}
        })
    return {
        "as_of": pd.Timestamp.utcnow().isoformat(),
        "bench": BENCH,
        "sectors": rows,
        "meta": meta,
    }

def brief_with_openai(sector_payload: Dict[str, Any]) -> str:
    """
    Sends ONLY sector rotation + macro proxies to GPT.
    All other info (indices, crypto, headlines) must be pulled by GPT via web_search.
    """
    prompt = (
        "Search and analyze in English sources, but write the final brief **entirely in Russian**.\n"
        "Use Markdown formatting suitable for Telegram.\n"
        "Each section header must be **bold**. \n"
        "Do NOT include code blocks, backticks, or links in brackets (write full domain instead).\n\n"
        "Format:\n"
        "**Индексы и VIX:** <short summary>\n"
        "**Криптовалюта:** <BTC, ETH, total cap, dominance>\n"
        "**Ключевые макроданные и выводы:** <concise takeaways>\n"
        "**Секторная ротация:** <summary from JSON with tickers.>\n"
        "**Топ 5 заголовков:** <5 bullets with brief sources>\n"
        "**Общий настрой рынка:** <bullish/neutral/bearish + fear gauge>\n"
        "**Рекомендации для свинг-трейдеров:** <3 actionable bullets>\n\n"
        "STRICT LIMITS:\n"
        "- <= 300 words total\n"
        "- Use concise sentences, no emojis\n"
        "- Sources in parentheses, e.g. (home.saxo)\n\n"
        "Data for sector rotation and macro proxies below (JSON):\n"
        f"{json.dumps(sector_payload, ensure_ascii=False)}"
    )

    # Use Responses API with the web_search tool
    resp = client.responses.create(
        model="gpt-4.1-mini",   # model that supports web_search
        input=[{"role": "user", "content": prompt}],
        tools=[{"type": "web_search"}],
    )
    
    return resp.output_text.strip()


# -----------------------------------------------------------------------------
# ========== Telegram command handlers ==========
# -----------------------------------------------------------------------------
DEFAULT_SCREENER_URL = (
    "https://finviz.com/screener.ashx"
    "?v=111&p=d"
    "&f=cap_smallover,fa_epsyoy_pos,fa_epsyoy1_pos,fa_roe_pos,geo_usa,ind_stocksonly,"
    "sh_avgvol_o500,sh_instown_o30,sh_price_o10,ta_highlow52w_a70h,ta_rsi_nob60,"
    "ta_sma50_pa,ta_volatility_wo4"
    "&ft=3&ta=0&o=-low52w"
)

def enrich_rows_with_curl(rows: List[Dict[str, Any]]) -> None:
    """
    Для каждого тикера в rows:
      - тянем df через get_stock_data
      - считаем rsi/macd curling
      - добавляем поля в row
    Меняет rows "на месте".
    """
    for r in rows:
        t = r.get("ticker")
        if not t:
            continue
        try:
            df = get_stock_data(t)
            if df.empty or "rsi" not in df.columns:
                continue

            # RSI curling
            is_rsi_curl, rsi_score, rsi_details = rsi_curling_up(df["rsi"])
            r["rsi_curl"] = bool(is_rsi_curl)
            r["rsi_curl_score"] = int(rsi_score)
            r["rsi_lr_slope"] = float(rsi_details.get("slope", 0.0))
            r["rsi_last"] = float(df["rsi"].iloc[-1])

            # MACD curling
            is_macd_curl, macd_score, macd_details = macd_curling_up(df)
            r["macd_curl"] = bool(is_macd_curl)
            r["macd_curl_score"] = int(macd_score)
            r["macd_lr_slope"] = float(macd_details.get("slope", 0.0))
            r["macd_hist_last"] = float(df.get("MACDh_12_26_9", pd.Series([0])).iloc[-1])

        except Exception as e:
            log.warning(f"enrich_rows_with_curl error for {t}: {e}")
            continue

async def screener_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Running screener…")
    try:
        url = DEFAULT_SCREENER_URL
        rows = parse_finviz_screener_rows(url, max_rows=12)
        if not rows:
            await update.message.reply_text("No rows returned.")
            return
        
        # 🔹 ДОБАВЛЯЕМ RSI / MACD / Bollinger для каждого тикера
        enrich_rows_with_indicators(rows)
        enrich_rows_with_curl(rows)

        print(rows)
        ai = rate_stocks_with_ai(rows)
        top = rank_top(ai, n=7)

        if not top:
            await update.message.reply_text("Я не смог найти ни одной нормальной бычьей установки")
            return
        msg = []
        for x in top:
            t = x["ticker"]
            row = next((r for r in rows if r["ticker"] == t), {})
            # extra = ""
            # if row:
            #     extra = (
            #         f"\nRSI: {row.get('rsi_last')} | RSI curl: {row.get('rsi_curl')} "
            #         f"(score {row.get('rsi_curl_score')})"
            #         f"\nMACD curl: {row.get('macd_curl')} "
            #         f"(score {row.get('macd_curl_score')}, "
            #         f"hist {row.get('macd_hist_last')})"
            #     )
            
            msg.append(
                f"📈 {t} — {x['score']:.1f}/10\n"
                f"{x['summary']}"
            )
            # msg.append(
            #     f"📈 {t} — {x['score']:.1f}/10\n"
            #     f"{x['summary']}{extra}"
            # )

        await update.message.reply_text("\n\n".join(msg))
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def stock_analyzer_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args or []
    if not args:
        await update.message.reply_text("Usage: /stock_analyzer TICKER1 TICKER2 ...")
        return

    tickers = [a.upper() for a in args[:6]]  # limit to 6
    await update.message.reply_text(f"📊 Analyzing: {', '.join(tickers)} …")

    try:
        rows = analyze_tickers(tickers)
        if not rows:
            await update.message.reply_text("No data for these tickers.")
            return

        for r in rows:
            t = r["ticker"]
            outdir = "./charts"
            os.makedirs(outdir, exist_ok=True)
            chart_path_weekly = None
            chart_path_daily  = None

            # --- Generate weekly chart ---
            try:
                chart_path_weekly = os.path.join(outdir, f"{t}_weekly_2y.png")
                save_weekly_chart(t, outfile=chart_path_weekly)
                log.info(f"Weekly chart saved: {chart_path_weekly}")
            except Exception as e:
                log.warning(f"Weekly chart generation failed for {t}: {e}")
                chart_path_weekly = None

            # --- Generate daily chart ---
            try:
                chart_path_daily = os.path.join(outdir, f"{t}_daily_6m.png")
                save_daily_chart(t, outfile=chart_path_daily)
                log.info(f"Daily chart saved: {chart_path_daily}")
            except Exception as e:
                log.warning(f"Daily chart generation failed for {t}: {e}")
                chart_path_daily = None

            # Facts for AI
            facts = {
                "ticker": t,
                "price": float(r.get("price", 0) or 0),
                "atr": float(r.get("atr", 0) or 0),
                "rsi": r.get("rsi"),
                "rsi_slope_pct": r.get("rsi_slope"),
                "rsi_curl": r.get("rsi_curl"),
                "rsi_curl_score": r.get("rsi_curl_score"),
                "macd_hist": r.get("macd_hist"),
                "macd_slope": r.get("macd_slope"),
                "macd_curl": r.get("macd_curl"),
                "macd_curl_score": r.get("macd_curl_score"),
                "ema_stack": r.get("ema_stack"),
                "ema_stack_score": r.get("ema_stack_score"),
                "vol_ratio_vs_20d": r.get("vol_ratio"),
                "sr": {"resistances": r.get("resistances", []), "supports": r.get("supports", [])},
                "internal_bullish_score": r.get("bullish_score"),
            }

            # --- AI analysis with BOTH charts if available ---
            ai = {}
            if chart_path_weekly and os.path.exists(chart_path_weekly):
                try:
                    log.info(f"Calling OpenAI for {t} with weekly and daily charts")
                    ai = call_openai_for_one_chart(
                        t, facts,
                        weekly_chart_path=chart_path_weekly,
                        daily_chart_path=chart_path_daily  # may be None
                    )
                    log.info(f"AI response for {t}: {ai}")
                except Exception as e:
                    log.error(f"AI vision call failed for {t}: {e}", exc_info=True)
            else:
                log.warning(f"No weekly chart available for {t}, skipping AI vision")

            # --- Compose message ---
            lines = [f"📌 {t}"]
            if ai and "score" in ai:
                lines.append(f"🤖 AI Score: {ai.get('score', 0):.1f}/10")
                if ai.get("wave"):
                    lines.append(f"   Волна Эллиотта: {ai['wave']}")
                if ai.get("summary"):
                    lines.append(f"   {ai['summary']}")
            else:
                lines.append("⚠️ AI analysis unavailable")

            lines.append("")
            lines.append("📊 Indicators:")
            lines.append(f"  RSI: {r.get('rsi')} | Скручивание: {r.get('rsi_curl')}")
            lines.append(f"  MACD Скручивание: {r.get('macd_curl')}")
            lines.append(f"  EMA: {r.get('ema_stack')} (score: {r.get('ema_stack_score')}/3)")
            lines.append(f"  Volume Ratio: {r.get('vol_ratio')}")
            lines.append("")
            lines.append("💰 Price Levels:")
            lines.append(f"  Price: ${r.get('price')} | ATR: ${r.get('atr')}")
            lines.append(f"  Resistance: {r.get('resistances')}")
            lines.append(f"  Support: {r.get('supports')}")
            text = "\n".join(lines)

            # --- Build a single combined chart for Telegram (vertical stack) ---
            combined_path = None
            try:
                if chart_path_weekly and os.path.exists(chart_path_weekly):
                    outdir = "./charts"
                    combined_path = os.path.join(outdir, f"{t}_combined.png")
                    combine_charts(chart_path_weekly, chart_path_daily, combined_path, mode="vertical")
            except Exception as e:
                log.warning(f"Combine charts failed for {t}: {e}")
                combined_path = None

            # - Send ONE image (combined) with caption; fallback to weekly/daily/text ---
            sent_any_photo = False
            if combined_path and os.path.exists(combined_path):
                try:
                    with open(combined_path, "rb") as f:
                        await update.message.reply_photo(photo=InputFile(f), caption=text[:1024])
                        sent_any_photo = True
                except Exception as e:
                    log.error(f"Failed to send combined photo for {t}: {e}")

            if not sent_any_photo and chart_path_weekly and os.path.exists(chart_path_weekly):
                try:
                    with open(chart_path_weekly, "rb") as f:
                        await update.message.reply_photo(photo=InputFile(f), caption=text[:1024])
                        sent_any_photo = True
                except Exception as e:
                    log.error(f"Failed to send weekly photo for {t}: {e}")

            if not sent_any_photo and chart_path_daily and os.path.exists(chart_path_daily):
                try:
                    with open(chart_path_daily, "rb") as f:
                        await update.message.reply_photo(photo=InputFile(f), caption=text[:1024])
                        sent_any_photo = True
                except Exception as e:
                    log.error(f"Failed to send daily photo for {t}: {e}")

            if not sent_any_photo:
                await update.message.reply_text(text[:4096])

            # --- Cleanup: delete weekly, daily, and combined ---
            for p in (chart_path_weekly, chart_path_daily, combined_path):
                try:
                    if p and os.path.exists(p):
                        os.remove(p)
                        log.info(f"Deleted chart: {p}")
                except Exception as e:
                    log.warning(f"Failed to delete chart {p}: {e}")

    except Exception as e:
        log.error(f"stock_analyzer_cmd error: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error: {e}")


async def market_overview_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Market overview: sector rotation + web-sourced indices/crypto/headlines/macro
    """
    msg = await update.message.reply_text("📈 Stage 1/3: Computing sector rotation…")
    try:
        sectors_df, meta = compute_sector_table()
        sector_payload = to_json_payload(sectors_df, meta)
        await context.bot.edit_message_text(
            chat_id=msg.chat_id,
            message_id=msg.message_id,
            text="✅ Stage 1/3: Sector rotation computed.\n"
                 "🔍 Stage 2/3: Fetching indices, crypto, macro data via web…"
        )
    except Exception as e:
        await msg.edit_text(f"❌ Stage 1 failed: {e}")
        return

    # Stage 2: Ask GPT for full brief
    try:
        brief = brief_with_openai(sector_payload)
        await context.bot.edit_message_text(
            chat_id=msg.chat_id,
            message_id=msg.message_id,
            text="✅ Stage 1/3: Sector rotation computed.\n"
                 "✅ Stage 2/3: Web data fetched.\n"
                 "📝 Stage 3/3: Formatting output…"
        )
    except Exception as e:
        await msg.edit_text(f"❌ Stage 2 (GPT brief) failed: {e}")
        return

    # Stage 3: Format and send final output
    try:
        top_sect = sectors_df[["sector_etf", "name", "5D", "1M"]].head(5).copy()
        top_sect["5D"] = pd.to_numeric(top_sect["5D"], errors="coerce").round(2)
        top_sect["1M"] = pd.to_numeric(top_sect["1M"], errors="coerce").round(2)
        table_txt = top_sect.to_string(index=False)

        # Delete progress message
        await context.bot.delete_message(chat_id=msg.chat_id, message_id=msg.message_id)
        
        # Send brief WITHOUT markdown parsing (raw HTML entities can break it)
        await update.message.reply_text(
            brief,
            parse_mode="Markdown"  # Send as plain text to avoid entity parsing errors
        )
        
        # # Send sector table with markdown
        # await update.message.reply_text(
        #     f"📊 *Top Sectors (Ranked by 5D Momentum)*\n"
        #     f"```\n{table_txt}\n```",
        #     parse_mode="Markdown"
        # )
        

    except Exception as e:
        log.error(f"market_overview_cmd stage 3 error: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Stage 3 (formatting) failed: {e}")

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Start command: show available commands with descriptions in Russian.
    """
    message = (
        "👋 *Добро пожаловать!*\n\n"
        "Доступные команды:\n\n"
        "1️⃣ */screener*\n"
        "   🔍 Сканирует акции по критериям роста и находит лучшие кандидаты для swing-трейдинга на ближайшие дни.\n\n"
        "2️⃣ */stock_analyzer* `TICKER1 TICKER2 ...`\n"
        "   📊 Анализирует выбранные акции: RSI, MACD, EMA-стек, поддержку/сопротивление и генерирует AI-оценку с графиком.\n\n"
        "3️⃣ */market_overview*\n"
        "   📈 Ежедневный обзор рынка: ротация секторов, индексы, крипто, макроэкономика и новости с AI-анализом.\n\n"
        "4️⃣ */weekly_overview*\n"
        "   🗓️ Недельный макро-обзор: ключевые события, экономический календарь, бычьи/медвежьи сценарии и торговые идеи.\n\n"
        "💡 *Примеры использования:*\n"
        "`/stock_analyzer AAPL NVDA AMD`\n"
        "`/screener`\n"
        "`/market_overview`\n"
        "`/weekly_overview`"
    )
    await update.message.reply_text(message, parse_mode="Markdown")

# -----------------------------
# Weekly macro outlook (web-search + scenarios)
# -----------------------------
def _tg_escape_mdv2(text: str) -> str:
    # Minimal escaping for MarkdownV2
    for ch in ("\\", "_", "*", "[", "]", "(", ")", "~", "`", ">", "#", "+", "-", "=", "|", "{", "}", ".", "!"):
        text = text.replace(ch, "\\" + ch)
    return text

def _split_for_telegram(s: str, hard_limit: int = 3900) -> list[str]:
    s = s.strip()
    if len(s) <= hard_limit:
        return [s]
    parts, buf = [], []
    count = 0
    for line in s.splitlines(True):  # keep newlines
        if count + len(line) > hard_limit:
            parts.append("".join(buf).rstrip())
            buf, count = [line], len(line)
        else:
            buf.append(line); count += len(line)
    if buf:
        parts.append("".join(buf).rstrip())
    return parts

def brief_weekly_outlook() -> str:
    """
    Ask GPT (with web_search) to fetch next week's macro calendar and build
    bullish/bearish scenarios. Output: Russian, MarkdownV2-safe bold headers.
    """
    today = datetime.now(timezone.utc).date()
    end_date = today + timedelta(days=7)

    today_str = today.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")
    prompt = (
        f"Today is **{today_str} UTC**.\n\n"
        f"Search the web (English sources), but WRITE the entire final brief in Russian.\n"
        "Используй простой Markdown с **жирными заголовками**, без экранирования символов.\n"
        "Each section header must be **bold**. \n"
        f"Goal: Create a weekly macro outlook for the NEXT 7–10 DAYS, "
        f"covering the period **{today_str} → {end_str}**.\n\n"
        "Use web search to find the MOST IMPORTANT scheduled events in this window: CPI/Core CPI, PPI/Core PPI, "
        "NFP, unemployment rate, JOLTS, ISM/PMI, Retail Sales, GDP, FOMC/ECB/BoE/BoJ meetings and minutes, "
        "OPEC+ meetings, major Treasury auctions, key China/EU macro prints, etc.\n\n"
        "For КАЖДОЕ событие пиши строго в этой структуре:\n"
        "1) **Дата (UTC)**\n"
        "2) **Консенсус-прогноз** (цифра + единицы)\n"
        "3) **Короткое объяснение в 1 предложении, что это за показатель**\n"
        "4) Сразу после этого — три сценария в коротком формате:\n"
        "   • **Если совпадает с прогнозом:** кратко, нейтрально/слегка бычий/слегка медвежий; влияние на акции, доходности, USD, нефть, золото, крипто, сектора.\n"
        "   • **Если ВЫШЕ прогноза:** 1–2 фразы, почему это бычье/медвежье именно для этого индикатора, и кому лучше/хуже среди активов и секторов.\n"
        "   • **Если НИЖЕ прогноза:** то же самое — коротко, по активам и секторам.\n\n"
        "После всех событий — сделай короткий общий вывод по неделе.\n\n"
        "В конце добавь **3 очень короткие, практичные идеи** для свинг-трейдеров: уровни, тайминг, риск-менеджмент.\n\n"
        "STRICT LIMITS:\n"
        "- <= 300 words total\n"
        "- Use concise sentences, no emojis\n"
    )

    resp = client.responses.create(
        model="gpt-4.1-mini",             # supports web_search gpt-4.1-mini
        input=[{"role": "user", "content": prompt}],
        tools=[{"type": "web_search"}],
    )
    raw = resp.output_text.strip()
    # ✅ просто подрежем на всякий случай и вернём как есть
    if len(raw) > 4500:
        raw = raw[:4500].rsplit("\n", 1)[0]
    return raw

# -----------------------------
# /weekly_overview command
# -----------------------------
async def weekly_overview_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("🗓️ Формирую недельный макро-обзор…")
    try:
        brief = brief_weekly_outlook()
        # delete progress
        try:
            await context.bot.delete_message(chat_id=msg.chat_id, message_id=msg.message_id)
        except Exception:
            pass

        # split & send with MarkdownV2
        for part in _split_for_telegram(brief):
            await update.message.reply_text(part, parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка weekly_overview: {e}")

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("screener", screener_cmd))
    app.add_handler(CommandHandler("stock_analyzer", stock_analyzer_cmd))
    app.add_handler(CommandHandler("strategy_analyzer", strategy_analyzer_cmd))
    app.add_handler(CommandHandler("strategy", strategy_analyzer_cmd))
    app.add_handler(CommandHandler("stock_analyzer_strategy", strategy_analyzer_cmd))
    app.add_handler(CommandHandler("market_overview", market_overview_cmd))
    app.add_handler(CommandHandler("weekly_overview", weekly_overview_cmd))
    log.info("Bot started.")
    app.run_polling()

if __name__ == "__main__":
    main()


