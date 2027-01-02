"""One-off builder for output/results_2027-01-02.json (swing MCP server failed to
connect this run; agent/*.py modules called directly per ROUTINE_PROMPT.md's
documented fallback, same pattern as scripts/build_results_2027_01_01.py).

Context for this run: Jan 1, 2027 was a market holiday (New Year's Day,
observed Friday) and Jan 2, 2027 is a Saturday -- no new trading session
since the Dec 31, 2026 close. The screener, technicals and sector-rotation
pipeline all therefore read the same last-available (Dec 31, 2026) data as
Friday's routine run. Next session: Monday, Jan 4, 2027.
"""
from __future__ import annotations
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATE = "2027-01-02"


def read_csv_rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def to_float(v):
    if v is None or v == "" or v == "nan":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def build_theme_rotation() -> list[dict]:
    rows = read_csv_rows(ROOT / "sector-rotation" / "data" / f"report_{DATE}.csv")
    out = []
    for r in rows:
        out.append({
            "name": r["Name"], "kind": r["Kind"], "etf": r["ETF"],
            "srs": to_float(r["SRS"]), "d3d": to_float(r["D3D"]),
            "breadth_pct": to_float(r["Breadth%"]), "breadth_trend": r["BreadthTrend"],
            "ema_stack": r["EMAStack"], "ema_slope": r["EMASlope"],
            "rel_vol": to_float(r["RelVol"]), "vol_trend": r["VolTrend"],
            "streak_leaders": to_float(r["Streak3+"]), "avg_streak": to_float(r["AvgStreak"]),
            "breakouts_20d": to_float(r["Breakouts20d"]), "higher_lows": to_float(r["HigherLows"]),
            "universe": to_float(r["Universe"]), "accum_ratio": to_float(r["AccumRatio"]),
            "status": r["Status"],
        })
    return out


def build_rrg_points() -> list[dict]:
    out = []
    for r in read_csv_rows(ROOT / "sector-rotation" / "data" / f"rrg_{DATE}.csv"):
        out.append({"name": r["Name"], "kind": r["Kind"], "etf": r["ETF"],
                     "week_date": r["WeekDate"], "seq": int(r["Seq"]),
                     "rs_ratio": to_float(r["RSRatio"]), "rs_momentum": to_float(r["RSMomentum"]),
                     "period": "W"})
    for r in read_csv_rows(ROOT / "sector-rotation" / "data" / f"rrg_daily_{DATE}.csv"):
        out.append({"name": r["Name"], "kind": r["Kind"], "etf": r["ETF"],
                     "week_date": r["Date"], "seq": int(r["Seq"]),
                     "rs_ratio": to_float(r["RSRatio"]), "rs_momentum": to_float(r["RSMomentum"]),
                     "period": "D"})
    return out


SECTOR_BROAD = [
    {"rank": 1, "etf": "XLE", "sector": "Energy", "w1": 1.95, "w4": -0.76, "w12": -0.93, "weighted": 6},
    {"rank": 2, "etf": "XLV", "sector": "Health Care", "w1": -0.06, "w4": -1.88, "w12": 7.96, "weighted": 4},
    {"rank": 3, "etf": "XLP", "sector": "Consumer Staples", "w1": -0.55, "w4": -3.17, "w12": 8.52, "weighted": 4},
    {"rank": 4, "etf": "XLB", "sector": "Materials", "w1": -0.79, "w4": -4.34, "w12": -0.82, "weighted": 4},
    {"rank": 5, "etf": "XLF", "sector": "Financials", "w1": -1.12, "w4": -3.66, "w12": 2.04, "weighted": 4},
    {"rank": 6, "etf": "XLY", "sector": "Consumer Discretionary", "w1": -1.32, "w4": -3.51, "w12": 4.82, "weighted": 4},
    {"rank": 7, "etf": "XLRE", "sector": "Real Estate", "w1": -2.11, "w4": 0.77, "w12": 7.36, "weighted": 3},
    {"rank": 8, "etf": "XLC", "sector": "Communication Services", "w1": -2.32, "w4": 3.36, "w12": 2.36, "weighted": 3},
    {"rank": 9, "etf": "XLK", "sector": "Technology", "w1": -2.29, "w4": -0.51, "w12": -19.19, "weighted": 2},
    {"rank": 10, "etf": "XLU", "sector": "Utilities", "w1": -1.68, "w4": -3.44, "w12": 4.40, "weighted": 1},
    {"rank": 11, "etf": "XLI", "sector": "Industrials", "w1": -1.89, "w4": -2.89, "w12": -3.29, "weighted": 1},
]

ALL_CANDIDATES = [
    {"ticker": "ATEN", "sector": "Technology"},
    {"ticker": "APP", "sector": "Communication Services"},
    {"ticker": "NLST", "sector": "Technology"},
    {"ticker": "U", "sector": "Technology"},
    {"ticker": "LSCC", "sector": "Technology"},
    {"ticker": "ZETA", "sector": "Technology"},
    {"ticker": "SEI", "sector": "Energy"},
    {"ticker": "YOU", "sector": "Technology"},
]

TOP10 = [
    {"ticker": "ATEN", "composite_score": 76.2, "chart_grade": "C", "sector_stage": "Neutral",
     "rr": "2.3:1", "earnings_days": 32,
     "explanation": "Пробой на огромном объёме (7.4М за день), но +100% за 3 недели при RSI 75 — "
                     "параболический рост без текущей зоны консолидации. Чейз-риск слишком высок "
                     "для входа сейчас; A+ балл 6/9 — только наблюдение.",
     "explanation_en": "Breakout confirmed on huge volume (7.4M-share day), but +100% in 3 weeks "
                        "with RSI 75 -- parabolic, no current basing/pullback to enter. Chase risk "
                        "too high right now; A+ score 6/9 -- watchlist only."},
    {"ticker": "APP", "composite_score": 73.8, "chart_grade": "B", "sector_stage": "Neutral",
     "rr": "2.9:1", "earnings_days": 39,
     "explanation": "Восстановление после глубокого падения (600→245), сейчас у старой зоны "
                     "сопротивления 490–522 на сужающемся объёме (VDU). Слабая конфлюэнция (1 "
                     "сигнал), но R/R 2.9:1 и A+ 7/9 — единственный вердикт дня, половинный размер.",
     "explanation_en": "Recovering from a steep decline (600->245), now testing old 490-522 "
                         "resistance on shrinking volume (VDU). Confluence thin (1 signal) but R/R "
                         "2.9:1 and A+ 7/9 -- today's only verdict, half size."},
    {"ticker": "NLST", "composite_score": 70.6, "chart_grade": "C", "sector_stage": "Neutral",
     "rr": "2.2:1", "earnings_days": 59,
     "explanation": "Широкий 4-месячный флэт $4–7 с несколькими неудачными попытками пробоя; "
                     "риск охоты за стопами у уровней 6.3/6.5/7.0. Лучший RS в пуле (87.5 перц.), "
                     "но A+ 6/9 — не вход.",
     "explanation_en": "Wide 4-month $4-7 chop with several failed breakout attempts; stop-hunt "
                         "risk at the 6.3/6.5/7.0 equal-highs cluster. Best RS in the pool (87.5th "
                         "pctile) but A+ 6/9 -- not an entry."},
    {"ticker": "U", "composite_score": 63.1, "chart_grade": "B", "sector_stage": "Neutral",
     "rr": "2.4:1", "earnings_days": 39,
     "explanation": "Чистый многомесячный аптренд, пробой базы 38–48 подтверждён объёмом, сейчас "
                     "откат к EMA9/21. На текущей цене конфлюэнция = 0 (VWAP уже в 4.5% и т.д.) — "
                     "годный график, но нет защищённого уровня входа сегодня. A+ 6/9.",
     "explanation_en": "Clean multi-month uptrend, volume-confirmed breakout from the 38-48 base, "
                         "now pulling back toward EMA9/21. Confluence at today's price is 0 (VWAP "
                         "already 4.5% away, etc.) -- good chart, no defended entry level today. "
                         "A+ 6/9."},
    {"ticker": "LSCC", "composite_score": 58.9, "chart_grade": "C", "sector_stage": "Neutral",
     "rr": "2.2:1", "earnings_days": 37,
     "explanation": "Сильный тренд, но +70% за месяц и сейчас в неровном откате от пика 190 без "
                     "чёткой консолидации — не стаканный VDU, объём на откате непоследователен. "
                     "A+ 6/9 — наблюдение, ждать отката к EMA21 (~164) или Fib 38.2% (~152).",
     "explanation_en": "Strong trend, but +70% in a month and currently in a choppy pullback off "
                         "the 190 high with no clean consolidation -- no VDU, inconsistent pullback "
                         "volume. A+ 6/9 -- watch for a pullback to EMA21 (~164) or the 38.2% Fib "
                         "(~152)."},
    {"ticker": "ZETA", "composite_score": 54.5, "chart_grade": "C", "sector_stage": "Neutral",
     "rr": "2.2:1", "earnings_days": 52,
     "explanation": "Аккуратный восходящий тренд, но 2+ месяца флэта у хаёв 30–38 с повторными "
                     "тестами уровня 38–39 (equal-highs) и всплеском объёма на падении 23 дек "
                     "(10.1М) — похоже на распределение. A+ 6/9.",
     "explanation_en": "Orderly uptrend, but 2+ months chopping at highs (30-38) with repeated "
                         "tests of the 38-39 equal-highs level and a Dec-23 down-day volume spike "
                         "(10.1M) -- looks like distribution. A+ 6/9."},
    {"ticker": "YOU", "composite_score": 31.4, "chart_grade": "C", "sector_stage": "Neutral",
     "rr": "2.6:1", "earnings_days": 53,
     "explanation": "Постгэповый (после 4 ноя) откат точно к слиянию Fib 38.2% + EMA21 (~55), "
                     "но последние 3 сессии — неудачный мини-пробой к 62.8 с разворотом на "
                     "повышенном объёме — сигнал неопределённый, ждать подтверждения. A+ 6/9.",
     "explanation_en": "Post-gap (Nov 4) pullback sitting right at the Fib 38.2% + EMA21 "
                         "confluence (~55), but the last 3 sessions show a failed mini-breakout to "
                         "62.8 reversing on rising volume -- unresolved signal, wait for "
                         "confirmation. A+ 6/9."},
    {"ticker": "SEI", "composite_score": 40.0, "chart_grade": "F", "sector_stage": "Building",
     "rr": "1.8:1", "earnings_days": 52,
     "explanation": "Сектор Energy (XLE) — единственный в статусе Building сегодня, но сама акция "
                     "— широкий 9-месячный флэт $50–85 без чёткого тренда и худший RS в пуле "
                     "(0 перц.). Правильный сектор, но не годный график.",
     "explanation_en": "Energy (XLE) is the only sector in Building status today, but the stock "
                         "itself is a wide 9-month $50-85 chop with no clear trend and the weakest "
                         "RS in the pool (0th pctile). Right sector, wrong chart."},
]

VERDICTS = [
    {
        "ticker": "APP",
        "entry": 493.24, "stop": 475.00, "target": 546.06, "rr": "2.9:1 (2:1-2.9:1 band)",
        "expected_gain_pct": 10.7,
        "chart_path": str(ROOT / "output" / "charts" / "APP.png"),
        "reasoning": (
            "APPLovin (APP), Communication Services. После параболического пика ~615 в мае и "
            "жёсткого падения до 245 в октябре (Stage 3→4), акция восстановилась V-образно и "
            "сейчас консолидируется в узком \"хэндле\" 481.5–509.7 под старой зоной "
            "сопротивления/поддержки 490–522 (исторический S/R, касался 2 раза) на сужающемся "
            "объёме (VDU подтверждён: объём/50д = 0.54) — признак спокойного накопления, а не "
            "погони. EMA9/21/50/200 в правильном порядке (stacked), RSI 68 — не перекуплен. "
            "Confluence на входе 493.24: всего 1 сигнал (историческая поддержка 490.64, "
            "касалась 2 раза) — слабая конфлюэнция, честно отмечаем. Опционные стены "
            "(MarketData.app, экспирация 2027-01-15): call wall 560 (+13.5%, не давит на ближнюю "
            "цель), put wall 400 (−18.9%) — чисто информационно, не входят в подсчёт конфлюэнции "
            "(слишком далеко). Вход 493.24 (текущая цена, в зоне хэндла у EMA9). Стоп 475.00 "
            "(чуть ниже минимума 8-дневного хэндла 481.49, −3.7%, структурный, не на самой EMA). "
            "Цель 546.06 (следующая историческая зона сопротивления, касалась 2 раза, +10.7%). "
            "R/R 2.9:1 (почти на границе полосы 3:1+). A+ чек-лист: 7/9 (нет: режим 4–5, RS≥85; "
            "есть: сектор XLC +5.1% за 4нед против SPY, узнаваемый паттерн хэндла, VDU, чёткий "
            "пивот 509.68, логичный структурный стоп не на EMA, R/R≥2:1, заработок ≥10 торг. "
            "дней) → 7–8 = половинная позиция по STRATEGY.md. Режим CAUTIOUS (2/4, "
            "size_multiplier 0.5) требует A+ сетапов и половинного размера — комбинируем обе "
            "поправки. При риске 1% от депозита $10,000 ($100) и риске на акцию $18.24 — 5 "
            "акций на полный риск 1%, или ~3 акции при половинном размере режима (0.5%) × "
            "половинной позиции по A+ (ещё ×0.5) ≈ 1–2 акции практически (чек-лист и режим "
            "суммарно дают примерно четверть обычного размера) — консервативно берём 2–3 акции "
            "($986–1,480 на позицию) как разумный компромисс. Сектор Communication Services не "
            "входит в топ-3 широкого обзора (Energy/Health Care/Consumer Staples) и в "
            "гранулярной доске имеет статус Neutral — не попутный ветер, но и не встречный. "
            "Единственное имя дня, прошедшее все жёсткие гейты (EMA200 ✓, R/R≥2:1 ✓, график ≠F "
            "✓, отчёт ≥10 дней ✓) и A+ чек-лист >6."
        ),
        "reasoning_en": (
            "AppLovin (APP), Communication Services. After a parabolic ~615 peak in May and a "
            "hard decline to 245 by October (Stage 3->4), the stock V-reversed and is now "
            "consolidating in a tight handle (481.5-509.7) just under old 490-522 "
            "support/resistance (historical S/R, touched 2x) on shrinking volume (VDU confirmed: "
            "vol/50d = 0.54) -- quiet accumulation, not a chase. EMA9/21/50/200 properly stacked, "
            "RSI 68 -- not overbought. Confluence at entry 493.24: only 1 signal (historical "
            "support 490.64, touched 2x) -- thin confluence, noted honestly. Options walls "
            "(MarketData.app, 2027-01-15 expiry): call wall 560 (+13.5%, not pressuring the near "
            "target), put wall 400 (-18.9%) -- informational only, don't count toward confluence "
            "(too far). Entry 493.24 (current price, in the handle near EMA9). Stop 475.00 (just "
            "under the 8-day handle's 481.49 low, -3.7%, structural, not on the EMA itself). "
            "Target 546.06 (next historical resistance zone, touched 2x, +10.7%). R/R 2.9:1 "
            "(right at the edge of the 3:1+ band). A+ checklist: 7/9 (miss: regime 4-5, RS>=85; "
            "hit: sector XLC +5.1% 4W vs SPY, recognizable handle pattern, VDU, clear 509.68 "
            "pivot, logical structural stop not on the EMA, R/R>=2:1, earnings >=10 trading days) "
            "-> 7-8 = half position per STRATEGY.md. CAUTIOUS regime (2/4, size_multiplier 0.5) "
            "calls for A+ setups and half size -- both haircuts stack. At 1% risk on a $10,000 "
            "deposit ($100) and $18.24 risk/share -- 5 shares at full 1% risk, roughly 2-3 shares "
            "after combining the regime half-size and the A+ half-position haircut ($986-1,480 "
            "notional) as a reasonable compromise. Communication Services isn't in the broad "
            "top-3 (Energy/Health Care/Consumer Staples) and sits Neutral on the granular board -- "
            "no tailwind, but no headwind either. The only name today clearing every hard gate "
            "(EMA200, R/R>=2:1, chart grade != F, earnings >=10 days) and an A+ score above 6."
        ),
    },
]


def main():
    regime = {
        "score": 2, "mode": "CAUTIOUS", "vix": 17.69,
        "vix_note": "VIX 15–28: держим тренд, мониторим.",
        "vix_note_en": "VIX 15-28: hold with the trend, monitor.",
        "size_multiplier": 0.5,
        "checks": {
            "SPY > EMA200": False,
            "Ширина рынка: RSP не отстаёт от SPY (20д)": True,
            "VIX < 20": True,
            "SPY закрылась выше прошлой недели": False,
        },
    }

    macro = {
        "available": True,
        "source": "web_search",
        "inflation_cpi_yoy_pct": {"actual": 3.7, "actual_date": "2026-11", "previous": 3.7, "previous_date": "2026-09"},
        "fed_funds_rate_pct": {"actual": 4.125, "actual_date": "2026-12-09", "previous": 3.875, "previous_date": "2026-10-28"},
        "nonfarm_payrolls_change_k": {"actual": -6, "actual_date": "2026-11", "previous": 141, "previous_date": "2026-10"},
        "jobless_claims_k": {"actual": 181, "actual_date": "2026-12-19", "previous": 181, "previous_date": "2026-12-12"},
        "gdp_growth_pct": {"actual": 4.3, "actual_date": "2026-Q3", "previous": 2.2, "previous_date": "2026-Q2"},
    }

    geopolitical = [
        {
            "headline": "Напряжённость вокруг Ирана резко обострилась, нефть выросла на ~6%",
            "summary": "Сообщения о том, что США рассматривают новые удары по Ирану, подтолкнули "
                        "нефть Brent вверх примерно на 6% 31 декабря; Иран заявил о готовности к "
                        "возобновлению конфликта, хуситы атаковали саудовскую энергетическую "
                        "инфраструктуру.",
            "headline_en": "Iran tensions spike, oil jumps ~6%",
            "summary_en": "Reports that the US is weighing renewed strikes on Iran sent Brent oil "
                           "up roughly 6% on Dec 31; Iran signaled readiness for renewed conflict, "
                           "and Houthi attacks hit Saudi energy infrastructure.",
        },
        {
            "headline": "ФРС снова повысила ставку до 4,00–4,25%, сигнализирует о ещё двух "
                         "повышениях в 2027",
            "summary": "FOMC 9 декабря 2026 года повысил целевой диапазон на 25 б.п. до 4,00–4,25% "
                        "— второе повышение за год; точечный прогноз указывает на медиану 4,6% к "
                        "концу 2027 года — более жёсткая и продолжительная политика давит на "
                        "чувствительные к ставкам акции роста.",
            "headline_en": "Fed hikes again to 4.00-4.25%, signals two more 2027 hikes",
            "summary_en": "The FOMC raised its target range 25bp on Dec 9, 2026 to 4.00-4.25% -- "
                           "its second hike of the year -- with the dot plot pointing to a 4.6% "
                           "median by end-2027, a tighter-for-longer headwind for rate-sensitive "
                           "growth names.",
        },
        {
            "headline": "Торговая напряжённость США–Китай усиливается: новые пошлины на медь, "
                         "ограничения экспорта чипов",
            "summary": "30 декабря США объявили о новых пошлинах в 15% на импорт рафинированной "
                        "меди (рост до 30% в 2028 году), а Конгресс принял Закон о модернизации "
                        "экспортного контроля, ужесточающий ограничения на экспорт чипов — оба "
                        "фактора давят на полупроводниковый и сырьевой секторы, на фоне 22-го "
                        "пакета санкций ЕС против России и временного праздничного перемирия на "
                        "Украине.",
            "headline_en": "US-China trade friction escalates: new copper tariffs, chip export "
                            "curbs",
            "summary_en": "On Dec 30 the US announced new 15% tariffs on refined copper imports "
                           "(rising to 30% in 2028), and Congress passed the Export Controls "
                           "Modernization Act tightening chip export restrictions -- both weighing "
                           "on semiconductor and materials names, alongside a 22nd EU sanctions "
                           "package on Russia and a tested holiday Russia-Ukraine ceasefire.",
        },
    ]

    sector_rotation_highlights = (
        "Широкий обзор (1Н/4Н/12Н): топ-3 — Energy, Health Care, Consumer Staples. Но "
        "гранулярная доска (sector-rotation/pipeline.py) рисует другую картину: статус "
        "Building сегодня только у Energy (XLE, AccumRatio 0.785, 4 пробоя за 20д, Breadth "
        "растёт) и у темы Software & Services (XSW, самый высокий D3D momentum 0.324, 12 "
        "имён в серии 3+ дня, 8 пробоев). Health Care и Consumer Staples из широкого топ-3 "
        "на гранулярном уровне — просто Neutral (ширина падает, EMA вниз) — их лидерство "
        "держится на старом 12-недельном импульсе, а не на текущих внутренних данных, "
        "классический случай \"широкий сигнал врёт, смотри на доску\". Cybersecurity (CIBR) и "
        "Tech-Software (IGV) показывают самый высокий SRS (1.0 и 0.609), но статус Fading — "
        "классическая ловушка \"все уже набились, поздно\". В отстающих — Materials, Drones, "
        "Oil & Gas, Photonics, Bitcoin Miners."
    )
    sector_rotation_highlights_en = (
        "Broad check (1W/4W/12W): top-3 are Energy, Health Care, Consumer Staples. But the "
        "granular board (sector-rotation/pipeline.py) tells a different story: only Energy "
        "(XLE, AccumRatio 0.785, 4 breakouts in 20d, breadth rising) and the Software & "
        "Services theme (XSW, highest D3D momentum at 0.324, 12 names on a 3+ day streak, 8 "
        "breakouts) are Building today. Health Care and Consumer Staples from the broad "
        "top-3 are just Neutral at the granular level (breadth falling, EMA sloping down) -- "
        "their leadership rests on stale 12-week momentum, not current internals -- a "
        "textbook case of 'the broad signal lies, read the board.' Cybersecurity (CIBR) and "
        "Tech-Software (IGV) show the highest SRS (1.0 and 0.609) but are tagged Fading -- "
        "the classic 'everyone already piled in, too late' trap. Lagging: Materials, Drones, "
        "Oil & Gas, Photonics, Bitcoin Miners."
    )

    footer_note = (
        "Рынок был закрыт 1 января (Новый год) и 2 января — суббота; данные по состоянию "
        "на закрытие 31 декабря 2026, следующая сессия — понедельник, 4 января 2027. "
        "Скринер вернул всего 8 кандидатов (лимит 40) через Finviz — честно отражаем "
        "фактический результат, не дополняем списком. Halal-скрин пропущен по решению "
        "пользователя — подтвердите соответствие самостоятельно (напр. в Zoya). Это "
        "образовательный инструмент, не финансовая консультация."
    )
    footer_note_en = (
        "Markets were closed Jan 1 (New Year's Day) and Jan 2 is a Saturday; data reflects "
        "the Dec 31, 2026 close, next session is Monday, Jan 4, 2027. The screener returned "
        "only 8 candidates (limit 40) via Finviz -- reporting the honest result, not padding "
        "the list. Halal screen skipped per user instruction -- confirm compliance yourself "
        "(e.g. in Zoya). Educational tool, not financial advice."
    )

    results = {
        "date": DATE,
        "macro": macro,
        "geopolitical": geopolitical,
        "regime": regime,
        "sector_table": SECTOR_BROAD,
        "sector_rotation_highlights": sector_rotation_highlights,
        "sector_rotation_highlights_en": sector_rotation_highlights_en,
        "all_candidates": ALL_CANDIDATES,
        "top10": TOP10,
        "verdicts": VERDICTS,
        "footer_note": footer_note,
        "footer_note_en": footer_note_en,
        "theme_rotation": build_theme_rotation(),
        "rrg_points": build_rrg_points(),
    }

    out = ROOT / "output" / f"results_{DATE}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
