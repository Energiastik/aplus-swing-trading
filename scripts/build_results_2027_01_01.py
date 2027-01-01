"""One-off builder for output/results_2027-01-01.json (swing MCP server failed to
connect this run; agent/*.py modules called directly per ROUTINE_PROMPT.md's
documented fallback, same pattern as scripts/build_results_2026_12_26.py)."""
from __future__ import annotations
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATE = "2027-01-01"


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
    {"rank": 1, "etf": "XLE", "sector": "Energy", "w1": 1.99, "w4": 0.95, "w12": 4.96, "weighted": 6},
    {"rank": 2, "etf": "XLV", "sector": "Health Care", "w1": 1.21, "w4": 1.31, "w12": 13.93, "weighted": 6},
    {"rank": 3, "etf": "XLI", "sector": "Industrials", "w1": 0.87, "w4": 0.03, "w12": 4.56, "weighted": 6},
    {"rank": 4, "etf": "XLK", "sector": "Technology", "w1": 0.31, "w4": 0.93, "w12": -12.10, "weighted": 5},
    {"rank": 5, "etf": "XLB", "sector": "Materials", "w1": 0.49, "w4": -3.23, "w12": 5.60, "weighted": 4},
    {"rank": 6, "etf": "XLF", "sector": "Financials", "w1": 0.33, "w4": -1.15, "w12": 8.81, "weighted": 4},
    {"rank": 7, "etf": "XLP", "sector": "Consumer Staples", "w1": 0.16, "w4": -0.74, "w12": 15.34, "weighted": 4},
    {"rank": 8, "etf": "XLRE", "sector": "Real Estate", "w1": -0.01, "w4": 3.62, "w12": 15.49, "weighted": 3},
    {"rank": 9, "etf": "XLC", "sector": "Communication Services", "w1": -1.61, "w4": 4.55, "w12": 8.45, "weighted": 3},
    {"rank": 10, "etf": "XLU", "sector": "Utilities", "w1": -0.33, "w4": -0.27, "w12": 13.99, "weighted": 1},
    {"rank": 11, "etf": "XLY", "sector": "Consumer Discretionary", "w1": -0.46, "w4": -1.89, "w12": 12.35, "weighted": 1},
]

ALL_CANDIDATES = [
    {"ticker": "YOU", "sector": "Technology"},
    {"ticker": "ZETA", "sector": "Technology"},
    {"ticker": "SEI", "sector": "Energy"},
    {"ticker": "U", "sector": "Technology"},
    {"ticker": "NLST", "sector": "Technology"},
    {"ticker": "LSCC", "sector": "Technology"},
    {"ticker": "APP", "sector": "Communication Services"},
    {"ticker": "ATEN", "sector": "Technology"},
]

TOP10 = [
    {"ticker": "U", "composite_score": 67.0, "chart_grade": "B", "sector_stage": "Neutral (XLK)",
     "rr": 2.59, "earnings_days": 40,
     "explanation": "Лучший композитный балл и единственное имя, формально проходящее все жёсткие фильтры сегодня. Чистая многомесячная база (апр-окт, 25-46) со взрывным пробоем 21 дек. (объём 17.8М) и последующим затухающим откатом к зоне слияния EMA21/VWAP/колл-стены (~51.2). A+ чек-лист 7/9.",
     "explanation_en": "Best composite score and the only name formally clearing every hard gate today. A clean multi-month base (Apr-Oct, 25-46) with an explosive breakout on Dec 21 (17.8M volume), now pulling back on fading volume toward the EMA21/VWAP/call-wall confluence zone (~51.2). A+ checklist 7/9."},
    {"ticker": "LSCC", "composite_score": 65.8, "chart_grade": "B", "sector_stage": "Neutral (XLK) / Lagging (Semis XSD)",
     "rr": 1.91, "earnings_days": 38,
     "explanation": "Отличная многомесячная база (90-150) и мощный пробой 3 дек., но цена уже параболически выросла на ~65% за месяц (108→190) без консолидации справа — реальный R/R от структурного стопа ниже EMA21 (~1.9) слабее формульного (1.67 от капп-формулы тоже невысок). Вход сейчас — погоня.",
     "explanation_en": "An excellent multi-month base (90-150) and a powerful Dec 3 breakout, but price has already run ~65% in a month (108->190) with no right-side consolidation — the real R/R from a stop below EMA21 (~1.9) is weak. Entering now means chasing."},
    {"ticker": "YOU", "composite_score": 62.5, "chart_grade": "B", "sector_stage": "Neutral (XLK)",
     "rr": 2.80, "earnings_days": 54,
     "explanation": "Двойной отказ от сопротивления 58.66/62.8 два дня подряд (29-30 дек., большие верхние тени) — погоня по текущей цене (58.24) неоправданна. Реальный план требует отката к зоне EMA50/VWAP/поддержки (~50-53, слияние 3 сигналов) — R/R там приличный (2.8), но это ещё не произошло.",
     "explanation_en": "A double rejection at the 58.66/62.8 resistance zone on back-to-back days (Dec 29-30, long upper wicks) — chasing at the current price (58.24) isn't justified. The real plan needs a pullback to the EMA50/VWAP/support confluence zone (~50-53, 3 signals line up) where R/R is decent (2.8), but that hasn't happened yet."},
    {"ticker": "NLST", "composite_score": 57.1, "chart_grade": "C", "sector_stage": "Neutral (XLK)",
     "rr": 0.27, "earnings_days": 60,
     "explanation": "Лучший RS в пуле (88-й процентиль), но это тонкая <$7 акция с хаотичными объёмными всплесками (16М, 13М в прошлом) и сегодняшний пробой упирается прямо в многолетний уровень сопротивления ~7.0 (неоднократно протестирован) — риск ложного пробоя высок.",
     "explanation_en": "Best RS in the pool (88th percentile), but this is a thin sub-$7 stock with erratic volume spikes (16M, 13M historically), and today's breakout runs straight into a long-standing ~7.0 resistance level (tested repeatedly) — high false-breakout risk."},
    {"ticker": "ZETA", "composite_score": 53.9, "chart_grade": "C", "sector_stage": "Neutral (XLK)",
     "rr": 2.14, "earnings_days": 53,
     "explanation": "Чистый пробой 17-18 дек. на объёме, но разворотная свеча 23 дек. на объёме 10.1М (более чем вдвое выше среднего) при падении цены — классический признак распределения, понижаю оценку графика несмотря на приемлемый формальный R/R.",
     "explanation_en": "A clean breakout on Dec 17-18 volume, but the Dec 23 reversal candle came on 10.1M volume (more than 2x average) while price fell — a textbook distribution signal, downgrading the chart grade despite an otherwise acceptable formal R/R."},
    {"ticker": "APP", "composite_score": 53.2, "chart_grade": "C", "sector_stage": "Neutral (XLC)",
     "rr": 0.64, "earnings_days": 40,
     "explanation": "V-образное восстановление +100% от минимума (245, окт.) после обвала на 60% с пика (615, июнь) — сейчас упирается прямо в ту же зону 490-525, что ранее была вершиной/поддержкой. Не классическая база, высокий риск повторного отката.",
     "explanation_en": "A V-shaped recovery, +100% off the October low (245) after a 60% crash from the June peak (615) — now running straight into the same 490-525 zone that previously topped and based. Not a classic base; high risk of a repeat fade."},
    {"ticker": "ATEN", "composite_score": 44.1, "chart_grade": "C", "sector_stage": "Neutral (XLK)",
     "rr": 0.67, "earnings_days": 33,
     "explanation": "Параболический рост с 25 до почти 50 за 6 недель без консолидации справа, RSI 81 (перекуплен, выше порога 80). Режим сегодня АГРЕССИВНЫЙ, но график слишком растянут для реального структурного входа.",
     "explanation_en": "A parabolic run from 25 to almost 50 in six weeks with no right-side consolidation, RSI 81 (overbought, above the 80 threshold). Today's regime is AGGRESSIVE, but the chart is too extended for a real structural entry."},
    {"ticker": "SEI", "composite_score": 43.3, "chart_grade": "C", "sector_stage": "Building (XLE)",
     "rr": 0.40, "earnings_days": 53,
     "explanation": "Единственный кандидат из по-настоящему Building-сектора (Energy/XLE), но собственный график — широкий рваный диапазон весь год (50-85) без чистой базы, самый слабый RS в пуле (0-й процентиль), цена упирается в VAH (73.2) всего в 3.3% выше.",
     "explanation_en": "The only candidate from a genuinely Building sector (Energy/XLE), but the chart itself is a wide, choppy range all year (50-85) with no clean base, the weakest RS in the pool (0th percentile), and price runs into the VAH (73.2) just 3.3% overhead."},
]

VERDICT_U_REASONING_RU = (
    "U (Unity Software) — единственное имя, формально прошедшее все жёсткие фильтры "
    "сегодня (EMA200, R/R≥2 от реальных уровней, график≠F, отчёт за 40 торговых дней), "
    "и чек-лист A+ даёт 7/9 — неплохой результат, но не полноценный 9/9, обращайтесь "
    "с умеренной осторожностью.\n\n"
    "Структура: после многомесячной базы (апр.-окт., диапазон 25-46) цена мощно "
    "пробила её в ноябре и продолжила рост. 21 дек. — взрывной день пробоя "
    "(мин.50.44→закр.54.13 на объёме 17.8М, втрое выше среднего). 22 дек. — откат на "
    "повышенном объёме 12.1М (осторожность: разворотная свеча после пробоя), но далее "
    "объём на откатных днях затухает (23 дек. 6.8М, 29 дек. 7.8М, 30 дек. 5.2М) — "
    "здоровая консолидация, не распределение. Цена сейчас 53.20, консолидируется в "
    "диапазоне 51-54 над EMA21 (51.24).\n\n"
    "Слияние сигналов (confluence_count=3 на входе 51.24): EMA21 (51.24, точное "
    "совпадение), заякоренный VWAP (50.33, якорь от 2026-11-05, дист. 1.8%), опционная "
    "колл-стена (52.00, откр. интерес 955 контрактов, MarketData.app, эксп. 2027-01-08 "
    "/ 7 дней — близкая к порогу ликвидности экспирация, относитесь как к менее "
    "надёжному сигналу). На стопе 47.80 тоже 3 сигнала: Fib 38.2% (47.53), "
    "историческая зона поддержки (48.35, сила 3, касание 3х), опционная пут-стена "
    "(48.00, откр. интерес 1078 контрактов, пут/колл 1.08).\n\n"
    "План: вход 51.20 (стандартный — откат к EMA21/VWAP/колл-стене, сейчас цена выше, "
    "53.20 — либо ждать отката, либо меньший размер на текущей цене), стоп 47.80 "
    "(под кластером Fib/поддержки/пут-стены), цель 60.00 (чистое небо выше недавнего "
    "максимума 55.34 — на графике нет розовой линии сопротивления вплоть до этого "
    "уровня). R/R = 2.59 — диапазон 2:1-2.9:1. Ожидаемый рост к цели ≈17.2% от "
    "планового входа.\n\n"
    "Риск: депозит $10,000, риск 1% ($100), риск/акция $3.40 → 29 акций на полный "
    "размер; режим сегодня АГРЕССИВНЫЙ (множитель ×1.0, без урезания), но чек-лист "
    "A+ 7/9 попадает в категорию 'половинная позиция' по правилам STRATEGY.md "
    "(7-8 баллов = half) — рекомендую 14-15 акций как разумный компромисс.\n\n"
    "Предостережения: RS всего 38-й процентиль в пуле (нужно ≥85 для полного A+); "
    "VDU не обнаружен; сектор Technology (XLK) формально опережает SPY за 4 недели "
    "(+0.93%, минимально), но гранулярный разбор держит XLK в статусе Neutral "
    "(широта 44.7%, смешанный EMA-стек) — не по-настоящему лидирующий сектор; "
    "опционные данные на грани порога ликвидности (экспирация всего 7 дней) — "
    "отнеситесь как к менее надёжному, чем обычно, сигналу; текущая цена (53.20) уже "
    "выше планового входа 51.20 — вход по лимитной заявке на откате либо меньшим "
    "размером по рынку. Подтвердите халяльность самостоятельно (Zoya)."
)
VERDICT_U_REASONING_EN = (
    "U (Unity Software) is the only name formally clearing every hard gate today "
    "(EMA200, R/R>=2 from real levels, chart grade != F, earnings 40 trading days "
    "out), and the A+ checklist scores 7/9 — a solid result, though not a full 9/9; "
    "treat it with moderate caution.\n\n"
    "Structure: after a multi-month base (Apr-Oct, 25-46 range) price broke out "
    "powerfully in November and kept climbing. Dec 21 was an explosive breakout day "
    "(low 50.44 -> close 54.13 on 17.8M volume, 3x average). Dec 22 pulled back on "
    "elevated 12.1M volume (a caution flag — a reversal candle right after the "
    "breakout), but volume on subsequent pullback days has faded (Dec 23: 6.8M, Dec "
    "29: 7.8M, Dec 30: 5.2M) — a healthy consolidation, not distribution. Price now "
    "sits at 53.20, consolidating in a 51-54 range above EMA21 (51.24).\n\n"
    "Confluence (confluence_count=3 at an entry of 51.24): EMA21 (51.24, an exact "
    "match), the anchored VWAP (50.33, anchor 2026-11-05, 1.8% away), and the options "
    "call wall (52.00, 955 contracts open interest, MarketData.app, 2027-01-08 expiry "
    "/ 7 days out — right at the liquidity threshold, so treat it as a less reliable "
    "signal than usual). The 47.80 stop also has 3 signals: the 38.2% Fib (47.53), a "
    "historical support zone (48.35, strength 3, touched 3x), and the options put wall "
    "(48.00, 1078 contracts open interest, put/call ratio 1.08).\n\n"
    "Plan: entry 51.20 (standard — EMA21/VWAP/call-wall pullback; price currently "
    "trades above it at 53.20, so either wait for the pullback or use a smaller size "
    "at the current price), stop 47.80 (below the Fib/support/put-wall cluster), "
    "target 60.00 (clear sky above the recent swing high of 55.34 — no resistance "
    "line on the chart up to that level). R/R = 2.59 — the 2:1-2.9:1 band. Expected "
    "gain to target ~17.2% from the planned entry.\n\n"
    "Risk: $10,000 deposit, 1% risk ($100), $3.40 risk/share -> 29 shares at full "
    "size; today's regime is AGGRESSIVE (x1.0 multiplier, no size cut), but the 7/9 "
    "A+ checklist result falls into STRATEGY.md's 'half position' bracket (7-8 points "
    "= half) — recommending 14-15 shares as the reasonable compromise.\n\n"
    "Caveats: RS is only the 38th percentile in this pool (A+ wants >=85); no VDU "
    "present; the Technology sector (XLK) formally beats SPY over 4 weeks (+0.93%, "
    "barely), but the granular read keeps XLK in Neutral status (44.7% breadth, mixed "
    "EMA stack) — not a genuinely leading sector; the options data sits right at the "
    "liquidity threshold (only 7 days to expiry) — treat it as a less reliable signal "
    "than usual; the current price (53.20) is already above the 51.20 planned entry — "
    "enter via a limit order on the pullback, or use a smaller size at market. Confirm "
    "halal compliance yourself (Zoya)."
)

data = {
    "date": DATE,
    "macro": {
        "available": True,
        "source": "web_search",
        "error": None,
        "inflation_cpi_yoy_pct": {"actual": 3.7, "actual_date": "ноябрь 2026",
                                    "previous": 3.7, "previous_date": "сентябрь 2026 (посл. сопоставимый г/г; октябрь 2026 не публиковался из-за провала в данных после шатдауна 2025 г.)"},
        "fed_funds_rate_pct": {"actual": 4.125, "actual_date": "2026-12-09 (диапазон 4.00-4.25%, единогласно 12-0)",
                                 "previous": 3.875, "previous_date": "до 2026-12-09 (диапазон 3.75-4.00%)"},
        "nonfarm_payrolls_change_k": {"actual": -6, "actual_date": "ноябрь 2026 (безработица 4.0%)",
                                        "previous": None, "previous_date": "октябрь 2026 — пересмотренная цифра в источниках расходится (от +3К до +144К), однозначного значения не нашлось"},
        "jobless_claims_k": {"actual": 181, "actual_date": "неделя до 2026-12-19",
                               "previous": 181, "previous_date": "неделя до 2026-12-12 (без изменений)"},
        "gdp_growth_pct": {"actual": 4.3, "actual_date": "3кв2026 (третья оценка, 23 дек.)",
                             "previous": 2.2, "previous_date": "2кв2026"},
    },
    "geopolitical": [
        {"headline": "ФРС повысила ставку до 4.00-4.25% 9 декабря, сигнализирует новые повышения в 2027",
         "headline_en": "Fed hikes to 4.00-4.25% on Dec 9, signals further 2027 increases",
         "summary": "FOMC единогласно (12-0) поднял целевой диапазон на 25 б.п. — второе повышение подряд. Декабрьский dot plot закладывает медианную ставку 4.6% к концу 2027 года; рынок воспринял решение как ястребиное.",
         "summary_en": "The FOMC unanimously (12-0) raised the target range by 25bp — the second consecutive hike. The December dot plot pencils in a median 4.6% rate by end-2027; markets read the decision as hawkish."},
        {"headline": "Напряжённость вокруг Ормузского пролива остаётся высокой на стыке года",
         "headline_en": "Strait of Hormuz tensions remain elevated into the new year",
         "summary": "В декабре бои вокруг пролива достигли максимальной интенсивности с лета: Иран отверг прямые переговоры, США сообщили об уничтожении иранского морского дрона, поток нефти через пролив снизился с 11.8 до ~10.5 млн барр/сутки (оценки расходятся). Риск-премия в нефти сохраняется.",
         "summary_en": "December fighting around the strait reached its highest intensity since summer: Iran rejected direct talks, the US reported destroying an Iranian sea drone, and oil flow through the strait fell from 11.8M to roughly 10.5M barrels/day (estimates vary). A geopolitical risk premium in oil persists."},
        {"headline": "Рождественское перемирие России и Украины держится неустойчиво, стороны обвиняют друг друга",
         "headline_en": "Russia-Ukraine Christmas truce holds shakily, both sides trade blame",
         "summary": "Перемирие с 24 дек. сопровождалось взаимными обвинениями в нарушениях; Москва отклонила призыв Киева продлить его. Объявлено о дальнейшей паузе на православное Рождество (6-8 янв.), но наблюдатели отмечают, что прошлые перемирия (Пасха, майские) также нарушались.",
         "summary_en": "The truce beginning Dec 24 came with mutual accusations of violations; Moscow rebuffed Kyiv's call to extend it. A further pause is planned for Orthodox Christmas (Jan 6-8), but observers note past truces (Easter, May) were also violated."},
    ],
    "regime": {
        "score": 4, "mode": "AGGRESSIVE", "vix": 17.69,
        "vix_note": "VIX 15-28: удерживайте тренд, наблюдайте.",
        "vix_note_en": "VIX 15-28: hold with the trend, monitor.",
        "size_multiplier": 1.0,
        "checks": {"SPY > EMA200": True, "Breadth: RSP keeping pace with SPY (20d)": True,
                   "VIX < 20": True, "SPY up on week": True},
    },
    "sector_table": SECTOR_BROAD,
    "sector_rotation_highlights": (
        "Широкий расчёт сегодня даёт полный дом 4/4 по режиму и топ-3 Energy/Health "
        "Care/Industrials (все трое со взвешенным баллом 6 — максимум). Technology "
        "(XLK) лишь 4-й, с резко отрицательным 12-недельным результатом (-12.1% "
        "против SPY) несмотря на положительные 1Н/4Н. Гранулярный разбор подтверждает "
        "расхождение: только Energy (XLE) реально в статусе Building (широта 40.9%, "
        "ускоряющийся D3D +0.233, относительный объём 1.18x), при этом XLK остаётся "
        "Neutral (широта 44.7%, смешанный EMA-стек, объём ниже среднего и падает). "
        "Из тем отдельно: Cibersecurity (CIBR) в статусе Fading — SRS=1.0 (максимум "
        "шкалы) при нулевом D3D, классическая ловушка 'все уже зашли, поздно'; "
        "Tech-Software (IGV) и Software & Services (XSW) — Neutral, без явного "
        "лидерства. Semiconductors (XSD) — Lagging (SRS 0.348, D3D отрицательный "
        "-0.204, EMA-стек уже вниз). Почти весь пул скринера (7 из 8 имён) всё равно "
        "идёт из Technology — сектора, который и по широкому, и по гранулярному "
        "разбору не входит в сегодняшние лидеры; единственное исключение — SEI "
        "(Energy, единственный подлинно Building кандидат, но слабый график и RS)."
    ),
    "sector_rotation_highlights_en": (
        "The broad check shows a full 4/4 regime and a top-3 of Energy/Health Care/"
        "Industrials (all three with the maximum weighted score of 6). Technology "
        "(XLK) ranks only 4th, with a sharply negative 12-week result (-12.1% vs SPY) "
        "despite positive 1W/4W. The granular read confirms the divergence: only "
        "Energy (XLE) is genuinely in Building status (40.9% breadth, accelerating "
        "D3D +0.233, 1.18x relative volume), while XLK stays Neutral (44.7% breadth, "
        "mixed EMA stack, below-average and falling volume). Among themes: "
        "Cybersecurity (CIBR) is Fading — SRS at the scale's maximum (1.0) with zero "
        "D3D, the classic 'everyone's already in, too late' trap; Tech-Software (IGV) "
        "and Software & Services (XSW) are Neutral with no clear leadership. "
        "Semiconductors (XSD) is Lagging (SRS 0.348, negative D3D -0.204, EMA stack "
        "already down). Almost the entire screener pool (7 of 8 names) still comes "
        "from Technology — a sector that neither the broad nor the granular read "
        "places among today's leaders; the one exception is SEI (Energy, the only "
        "genuinely Building candidate, but with a weak chart and weak RS)."
    ),
    "all_candidates": ALL_CANDIDATES,
    "top10": TOP10,
    "verdicts": [
        {"ticker": "U", "entry": 51.20, "stop": 47.80, "target": 60.00, "rr": 2.59,
         "expected_gain_pct": 17.2, "chart_path": str(ROOT / "output" / "charts" / "U.png"),
         "reasoning": VERDICT_U_REASONING_RU, "reasoning_en": VERDICT_U_REASONING_EN},
    ],
    "theme_rotation": build_theme_rotation(),
    "rrg_points": build_rrg_points(),
    "footer_note": (
        "Скринер вернул только 8 имён (из лимита 40), 7 из них — Technology, сектор, "
        "который сегодня не входит в лидеры ни по широкому, ни по гранулярному "
        "разбору (XLK: Neutral). Только одно имя (U) формально прошло все жёсткие "
        "фильтры с реальным R/R≥2:1 (2.59, диапазон 2:1-2.9:1) — чек-лист A+ 7/9, "
        "рекомендуется половинная позиция независимо от того, что режим сегодня "
        "АГРЕССИВНЫЙ (множитель ×1.0). Два других B-графика (YOU, LSCC) не прошли: "
        "YOU дважды отвергнут сопротивлением 58.66-62.8 подряд (29-30 дек.) — нужен "
        "откат, которого ещё не было; LSCC параболически вырос на ~65% за месяц без "
        "консолидации — реальный R/R от структурного стопа ниже 2:1. Опционные данные "
        "по U использовали экспирацию всего 7 дней — на грани порога ликвидности, "
        "относитесь как к менее надёжному сигналу. Подтвердите халяльность каждого "
        "тикера самостоятельно (Zoya) — скрининг AAOIFI в этом прогоне не выполнялся "
        "по явному указанию пользователя. Скринер — это фильтр, а не сигнал; решение "
        "— вручную. Капитал — на первом месте."
    ),
    "footer_note_en": (
        "The screener returned only 8 names (of a 40 limit), 7 of them Technology — "
        "a sector that isn't among today's leaders by either the broad or the "
        "granular read (XLK: Neutral). Only one name (U) formally clears every hard "
        "gate with a real R/R>=2:1 (2.59, the 2:1-2.9:1 band) — the A+ checklist "
        "scores 7/9, so a half position is recommended regardless of today's "
        "AGGRESSIVE regime (x1.0 multiplier). Two other B-grade charts (YOU, LSCC) "
        "didn't make it: YOU was rejected twice in a row at the 58.66-62.8 resistance "
        "zone (Dec 29-30) — it needs a pullback that hasn't happened yet; LSCC has "
        "run ~65% in a month with no consolidation — the real R/R from a structural "
        "stop falls short of 2:1. The options data for U used a 7-day expiry — right "
        "at the liquidity threshold, treat it as a less reliable signal. Confirm halal "
        "compliance for each ticker yourself (Zoya) — the AAOIFI screen was skipped "
        "this run per standing instruction. The screener is a filter, not a signal; "
        "the decision is manual. Capital comes first."
    ),
}

out = ROOT / "output" / f"results_{DATE}.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Wrote {out} ({out.stat().st_size} bytes)")
print("theme_rotation rows:", len(data["theme_rotation"]))
print("rrg_points rows:", len(data["rrg_points"]))
