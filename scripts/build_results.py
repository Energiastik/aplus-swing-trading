"""One-off builder for output/results_2026-12-25.json — assembles the day's
scan output (already analyzed by hand in the orchestrating session) with the
programmatic CSV data (theme_rotation, rrg_points, sector_table)."""
from __future__ import annotations
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATE = "2026-12-25"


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
    {"rank": 1, "etf": "XLC", "sector": "Communication Services", "w1": 1.69, "w4": 9.50, "w12": 8.54, "weighted": 6},
    {"rank": 2, "etf": "XLK", "sector": "Technology", "w1": 0.88, "w4": 3.84, "w12": -10.52, "weighted": 5},
    {"rank": 3, "etf": "XLE", "sector": "Energy", "w1": 2.48, "w4": -0.03, "w12": 4.25, "weighted": 4},
    {"rank": 4, "etf": "XLI", "sector": "Industrials", "w1": -0.22, "w4": 2.14, "w12": 3.58, "weighted": 3},
    {"rank": 5, "etf": "XLRE", "sector": "Real Estate", "w1": -2.84, "w4": 1.20, "w12": 12.61, "weighted": 3},
    {"rank": 6, "etf": "XLF", "sector": "Financials", "w1": -1.02, "w4": -3.18, "w12": 6.78, "weighted": 1},
    {"rank": 7, "etf": "XLY", "sector": "Consumer Discretionary", "w1": -1.14, "w4": -1.71, "w12": 12.30, "weighted": 1},
    {"rank": 8, "etf": "XLU", "sector": "Utilities", "w1": -1.68, "w4": -1.81, "w12": 13.64, "weighted": 1},
    {"rank": 9, "etf": "XLB", "sector": "Materials", "w1": -2.14, "w4": -3.41, "w12": 4.84, "weighted": 1},
    {"rank": 10, "etf": "XLV", "sector": "Health Care", "w1": -3.49, "w4": -4.81, "w12": 9.29, "weighted": 1},
    {"rank": 11, "etf": "XLP", "sector": "Consumer Staples", "w1": -4.09, "w4": -5.36, "w12": 12.64, "weighted": 1},
]

ALL_CANDIDATES = [
    {"ticker": "MPWR", "sector": "Technology"},
    {"ticker": "PTRN", "sector": "Consumer Cyclical"},
    {"ticker": "SEI", "sector": "Energy"},
    {"ticker": "ZETA", "sector": "Technology"},
    {"ticker": "U", "sector": "Technology"},
    {"ticker": "MWH", "sector": "Utilities"},
    {"ticker": "AVEX", "sector": "Industrials"},
    {"ticker": "P", "sector": "Technology"},
    {"ticker": "APP", "sector": "Communication Services"},
    {"ticker": "LSCC", "sector": "Technology"},
    {"ticker": "ATEN", "sector": "Technology"},
]

TOP10 = [
    {"ticker": "LSCC", "composite_score": 67.5, "chart_grade": "B", "sector_stage": "Lagging (XLK)",
     "rr": 1.37, "earnings_days": 45,
     "explanation": "Чистая база (авг-ноя ~100-130) и сильный пробой, но цена уже на ~36% выше EMA50 — вход сегодня означает погоню без реальной структуры рядом. A+ 4/9.",
     "explanation_en": "Clean base (Aug-Nov ~100-130) and a strong breakout, but price is already ~36% above EMA50 — entering now means chasing with no real structure nearby. A+ 4/9."},
    {"ticker": "U", "composite_score": 66.0, "chart_grade": "B", "sector_stage": "Lagging (XLK)",
     "rr": 2.57, "earnings_days": 47,
     "explanation": "Единственное имя с рабочим R/R от реальных уровней (откат к EMA9/21+VWAP ~50-51, стоп под EMA50/put-wall 48). Но RS лишь 54-й процентиль, A+ 5/9 — не полноценный A+ сетап.",
     "explanation_en": "Only name with a workable R/R from real levels (pullback to EMA9/21+VWAP ~50-51, stop below EMA50/put-wall 48). But RS is only the 54th percentile, A+ 5/9 — not a full A+ setup."},
    {"ticker": "ZETA", "composite_score": 65.8, "chart_grade": "B", "sector_stage": "Lagging (XLK)",
     "rr": 1.67, "earnings_days": 60,
     "explanation": "Сильный RS (82-й процентиль), но после пробоя к новым хаям (39.3) сегодня откат на повышенном объёме (10.1М) — возможна фиксация прибыли. Формального входа без отката к EMA21/50 нет.",
     "explanation_en": "Strong RS (82nd percentile), but after breaking to new highs (39.3) today's pullback came on elevated volume (10.1M) — possible profit-taking. No valid entry without a pullback to EMA21/50."},
    {"ticker": "P", "composite_score": 64.0, "chart_grade": "B", "sector_stage": "Lagging (XLK)",
     "rr": 2.45, "earnings_days": 61,
     "explanation": "Отскочил от базы (окт-нояб ~100-125), уже +30% за 5 сессий. Пробой состоялся, но вход сейчас далеко от любого реального уровня поддержки (ближайший ~120, -14%). A+ 4/9.",
     "explanation_en": "Bounced off its base (Oct-Nov ~100-125), already +30% in 5 sessions. The breakout happened, but entering now sits far from any real support level (nearest ~120, -14%). A+ 4/9."},
    {"ticker": "ATEN", "composite_score": 57.2, "chart_grade": "C", "sector_stage": "Lagging (XLK)",
     "rr": 1.50, "earnings_days": 40,
     "explanation": "Лучший RS в выборке (91-й процентиль), но график параболический — почти вертикальный рост без консолидации справа. В режиме ОСТОРОЖНО C-график — только наблюдение.",
     "explanation_en": "Best RS in the pool (91st percentile), but the chart is parabolic — a near-vertical run with no right-side consolidation. In a CAUTIOUS regime a C-grade chart is context only."},
    {"ticker": "MPWR", "composite_score": 47.4, "chart_grade": "C", "sector_stage": "Lagging (XLK)",
     "rr": 1.73, "earnings_days": 41,
     "explanation": "Широкий рваный диапазон с июня (1150-1700) без чёткой базы, RS слабый (27-й процентиль).",
     "explanation_en": "A wide, choppy range since June (1150-1700) with no clean base; weak RS (27th percentile)."},
    {"ticker": "SEI", "composite_score": 45.5, "chart_grade": "C", "sector_stage": "Lagging (XLE)",
     "rr": 2.41, "earnings_days": 60,
     "explanation": "Весь год в широком боковике (50-80), RS очень слабый (9-й процентиль) — не тренд, а диапазон.",
     "explanation_en": "Range-bound all year (50-80), very weak RS (9th percentile) — a range, not a trend."},
    {"ticker": "APP", "composite_score": 43.95, "chart_grade": "C", "sector_stage": "Building (XLC)",
     "rr": 1.00, "earnings_days": 47,
     "explanation": "Резкое V-образное восстановление после падения (615→250), только что перепрыгнуло EMA200 — неподтверждённая 2-я стадия, высокий риск отката.",
     "explanation_en": "A sharp V-shaped recovery after a steep decline (615→250), just jumped above EMA200 — an unconfirmed Stage 2, high risk of a fade."},
    {"ticker": "PTRN", "composite_score": 41.8, "chart_grade": "C", "sector_stage": "n/a (Consumer Cyclical)",
     "rr": 2.67, "earnings_days": 69,
     "explanation": "Отскок после многомесячного падения упирается прямо в историческое сопротивление (~22.3) — потенциал ограничен, сектор не в топ-3.",
     "explanation_en": "The bounce after a months-long decline runs straight into historical resistance (~22.3) — upside capped, sector not in the top 3."},
    {"ticker": "MWH", "composite_score": 17.2, "chart_grade": "F", "sector_stage": "n/a (Utilities)",
     "rr": 1.83, "earnings_days": 83,
     "explanation": "Слабая структура — EMA не выстроены по порядку, цена застряла в нижней части диапазона после падения с майских хаёв. Не для входа.",
     "explanation_en": "Weak structure — EMAs aren't stacked in order, price is stuck low in its range after falling from May highs. Not tradable."},
]

VERDICT_U_REASONING_RU = (
    "U (Unity Software) — единственное имя, формально прошедшее все жёсткие фильтры "
    "сегодня (EMA200, R/R≥2 от реальных уровней, график ≠F, отчёт ≥10 торговых дней), "
    "но это пограничный, НЕ полноценный A+ сетап — отнеситесь с осторожностью.\n\n"
    "Структура: после отката цена закрылась на 51.38, рядом сходятся EMA9 (50.77), "
    "EMA21 (50.20) и заякоренный VWAP (50.12, якорь от 2026-11-05). На входе 51.00 "
    "confluence_count даёт 2 совпадения (EMA21 + заякоренный VWAP). Чуть ниже, у 48.0, "
    "сходятся EMA50 (48.02), историческая зона поддержки (48.35, сила 3) и опционный "
    "put wall (48.0, открытый интерес 1073 контрактов, MarketData.app, экспирация "
    "2027-01-08 / 14 дней) — это и есть структурный стоп.\n\n"
    "План: вход 51.00 (стандартный — отскок EMA9-21/VWAP), стоп 47.50 (под кластером "
    "EMA50/зоны поддержки/put wall, не на самой EMA), цель 60.00 (реалистичная "
    "ATR-проекция). R/R = 2.6 — диапазон 2:1-2.9:1 (не 3:1+). Ожидаемый рост к цели "
    "≈17.6%.\n\n"
    "Риск: депозит $10,000, риск 1% ($100), риск/акция $3.50 → 28 акций на полный "
    "размер; с коэффициентом режима ОСТОРОЖНО (×0.5) — 14 акций.\n\n"
    "Предостережения: RS всего 54-й процентиль (нужно ≥80 для A+); VDU не обнаружен; "
    "цена всё ещё ниже последнего пивота (56.21) — это возврат в диапазон, а не пробой; "
    "по 9-пунктовому чек-листу результат всего 5/9 (ниже порога 'полноценный A+'); "
    "call wall на 52.00 (открытый интерес 976) всего в ~2% выше входа — возможна пауза "
    "до выхода к цели. Режим дня ОСТОРОЖНО (3/4) требует именно A+ сетапов — это имя "
    "не дотягивает до стандарта, поэтому разумно либо пропустить, либо брать заметно "
    "меньше расчётного размера. Подтвердите халяльность самостоятельно (Zoya)."
)
VERDICT_U_REASONING_EN = (
    "U (Unity Software) is the only name that formally clears every hard gate today "
    "(EMA200, R/R>=2 from real levels, chart grade != F, earnings >=10 trading days), "
    "but it's a borderline, NOT a full A+ setup — treat it with caution.\n\n"
    "Structure: after a pullback price closed at 51.38, with EMA9 (50.77), EMA21 "
    "(50.20) and the anchored VWAP (50.12, anchor 2026-11-05) all clustering nearby. "
    "At an entry of 51.00, confluence_count returns 2 hits (EMA21 + anchored VWAP). "
    "Just below, at 48.0, EMA50 (48.02), a historical support zone (48.35, strength 3) "
    "and the options put wall (48.0, 1073 contracts open interest, MarketData.app, "
    "2027-01-08 expiry / 14 days) all line up — that's the real structural stop.\n\n"
    "Plan: entry 51.00 (standard — EMA9-21/VWAP bounce), stop 47.50 (below the "
    "EMA50/support/put-wall cluster, not on the EMA itself), target 60.00 (a realistic "
    "ATR-based projection). R/R = 2.6 — the 2:1-2.9:1 band (not 3:1+). Expected gain to "
    "target ~17.6%.\n\n"
    "Risk: $10,000 deposit, 1% risk ($100), $3.50 risk/share -> 28 shares at full size; "
    "with the CAUTIOUS-regime multiplier (x0.5) -> 14 shares.\n\n"
    "Caveats: RS is only the 54th percentile (A+ wants >=80); no VDU present; price is "
    "still below the last pivot (56.21) — this is a reclaim back into range, not a "
    "breakout; the 9-point checklist scores only 5/9 (below the 'full A+' bar); the "
    "call wall at 52.00 (976 OI) sits only ~2% above entry — expect a pause before any "
    "run to target. The day's CAUTIOUS regime (3/4) calls for A+ setups only — this "
    "name doesn't meet that bar, so skipping it or sizing well below the calculated "
    "amount is the reasonable call. Confirm halal compliance yourself (Zoya)."
)

data = {
    "date": DATE,
    "macro": {
        "available": True,
        "source": "web_search",
        "error": None,
        "inflation_cpi_yoy_pct": {"actual": 3.7, "actual_date": "ноябрь 2026",
                                    "previous": 3.7, "previous_date": "сентябрь 2026 (посл. сопоставимый г/г; за октябрь 2026 г/г не публиковался из-за провала в данных после шатдауна)"},
        "fed_funds_rate_pct": {"actual": 4.125, "actual_date": "2026-12-09 (диапазон 4.00-4.25%)",
                                 "previous": 3.875, "previous_date": "до 2026-12-09 (диапазон 3.75-4.00%)"},
        "nonfarm_payrolls_change_k": {"actual": -6, "actual_date": "ноябрь 2026",
                                        "previous": 141, "previous_date": "октябрь 2026 (пересмотрено)"},
        "jobless_claims_k": {"actual": 181, "actual_date": "неделя до 2026-12-12",
                               "previous": 195, "previous_date": "неделя до 2026-12-05"},
        "gdp_growth_pct": {"actual": 4.3, "actual_date": "3кв2026 (вторая оценка)",
                             "previous": None, "previous_date": None},
    },
    "geopolitical": [
        {"headline": "ФРС повысила ставку до 4.00-4.25% — второе повышение в 2026 году",
         "headline_en": "Fed hikes to 4.00-4.25% — second rate increase of 2026",
         "summary": "9 декабря FOMC поднял целевой диапазон на 25 б.п. на фоне инфляции 3.7% г/г. Рынок расценил решение как ястребиное, что добавляет неопределённости в начале 2027 года.",
         "summary_en": "On Dec 9 the FOMC raised the target range by 25bp against 3.7% YoY inflation. Markets read the move as hawkish, adding uncertainty heading into early 2027."},
        {"headline": "Рынок труда США слабеет третий раз за год при рекордно низких заявках",
         "headline_en": "US labor market cools for the third time this year even as claims hit multi-decade lows",
         "summary": "Ноябрьский отчёт NFP показал потерю 6 тыс. рабочих мест против ожиданий +90 тыс., при этом первичные заявки на пособие упали до 181 тыс. — смешанные сигналы усложняют путь ФРС.",
         "summary_en": "November NFP showed a loss of 6K jobs versus expectations of +90K, while initial jobless claims fell to 181K — the mixed signals complicate the Fed's path."},
        {"headline": "Россия и Украина согласовали праздничные перемирия на фоне скепсиса",
         "headline_en": "Russia and Ukraine agree holiday ceasefires amid skepticism",
         "summary": "Стороны при посредничестве Трампа договорились о паузах 24-26 декабря, 31 декабря-2 января и 6-8 января; наблюдатели отмечают, что прошлые перемирия нарушались.",
         "summary_en": "Trump-brokered pauses are set for Dec 24-26, Dec 31-Jan 2 and Jan 6-8; observers note past truces have been violated, so enforcement is uncertain."},
    ],
    "regime": {
        "score": 3, "mode": "CAUTIOUS", "vix": 14.82,
        "vix_note": "Спокойно (VIX<15): продолжайте фиксировать прибыль по плану частичных выходов.",
        "vix_note_en": "Calm (VIX<15): keep booking profits per the pie-exit plan.",
        "size_multiplier": 0.5,
        "checks": {"SPY > EMA200": True, "Breadth: RSP keeping pace with SPY (20d)": False,
                   "VIX < 20": True, "SPY up on week": True},
    },
    "sector_table": SECTOR_BROAD,
    "sector_rotation_highlights": (
        "По широкому расчёту лидируют Communication Services, Technology и Energy. "
        "Но при детальном разборе картина неоднородная: только XLC (Comm Services) "
        "реально в статусе Building — широта 77.3%, бычий EMA-стек, устойчивый тренд "
        "участия. XLK (Technology) формально входит в топ-3 широкого расчёта, но по "
        "SRS/объёмному тренду сам в статусе Lagging — объём падает (VolTrend down), а "
        "скринер при этом выдал почти исключительно технологические и полупроводниковые "
        "имена, уже прошедшие резкий рывок. Semiconductors (XSD) — классическая "
        "ловушка 'Fading': SRS ещё высок (0.625), но D3D отрицательный и объём "
        "сокращается — именно ситуация 'все уже набрали, но поздно'. Energy (XLE) в "
        "Lagging со слабой широтой (22.7%). Metals & Mining (XME) в Lagging, но с "
        "хорошим числом higher-lows (32 из 34) — кандидат на будущее, не сегодня. "
        "Вывод: по-настоящему раннего (Building/Emerging) сектора или темы сегодня нет "
        "за пределами XLC — большинство кандидатов скринера уже в поздней, перегретой "
        "фазе движения."
    ),
    "sector_rotation_highlights_en": (
        "By the broad check, Communication Services, Technology and Energy lead. But "
        "the granular picture is mixed: only XLC (Comm Services) is genuinely in "
        "Building status — 77.3% breadth, a bullish EMA stack, steady participation "
        "trend. XLK (Technology) is formally top-3 in the broad score, but its own "
        "SRS/volume trend puts it in Lagging — volume is falling (VolTrend down), while "
        "the screener handed back almost exclusively tech/semiconductor names that have "
        "already made a sharp run. Semiconductors (XSD) is a textbook 'Fading' trap: "
        "SRS is still high (0.625), but D3D is negative and volume is shrinking — "
        "exactly the 'everyone's already in, but it's late' situation. Energy (XLE) "
        "sits in Lagging with weak breadth (22.7%). Metals & Mining (XME) is Lagging "
        "but has a strong higher-lows count (32 of 34) — a name to watch, not today's "
        "trade. Bottom line: there's no genuinely early (Building/Emerging) sector or "
        "theme today outside XLC — most of the screener's candidates are already in a "
        "late, overheated phase of their move."
    ),
    "all_candidates": ALL_CANDIDATES,
    "top10": TOP10,
    "verdicts": [
        {"ticker": "U", "entry": 51.00, "stop": 47.50, "target": 60.00, "rr": 2.57,
         "expected_gain_pct": 17.6, "chart_path": str(ROOT / "output" / "charts" / "U.png"),
         "reasoning": VERDICT_U_REASONING_RU, "reasoning_en": VERDICT_U_REASONING_EN},
    ],
    "theme_rotation": build_theme_rotation(),
    "rrg_points": build_rrg_points(),
    "footer_note": (
        "Скринер вернул всего 11 имён (из лимита 40) — узкая выборка. Сегодня ни один "
        "кандидат не набрал полноценный A+ сетап (лучший результат — 5/9 у U); "
        "формальные жёсткие фильтры (EMA200, R/R≥2 от реальных уровней, график≠F, "
        "отчёт ≥10 торговых дней) выполнило только имя U, включённое в раздел "
        "вердиктов с явной пометкой о пониженной убедительности (слабый RS, нет VDU, "
        "режим ОСТОРОЖНО). Подтвердите халяльность каждого тикера самостоятельно "
        "(Zoya) — скрининг AAOIFI в этом прогоне не выполнялся по явному указанию "
        "пользователя. Скринер — это фильтр, а не сигнал; решение — вручную. Капитал "
        "— на первом месте."
    ),
    "footer_note_en": (
        "The screener returned only 11 names (of a 40 limit) — a narrow pool. No "
        "candidate scored a full A+ setup today (the best was U at 5/9); only U "
        "cleared the formal hard gates (EMA200, R/R>=2 from real levels, chart != F, "
        "earnings >=10 trading days), and it is listed in the verdicts section with an "
        "explicit lower-conviction flag (weak RS, no VDU, CAUTIOUS regime). Confirm "
        "halal compliance for each ticker yourself (Zoya) — the AAOIFI screen was "
        "skipped this run per standing instruction. The screener is a filter, not a "
        "signal; the decision is manual. Capital comes first."
    ),
}

out = ROOT / "output" / f"results_{DATE}.json"
out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Wrote {out} ({out.stat().st_size} bytes)")
print("theme_rotation rows:", len(data["theme_rotation"]))
print("rrg_points rows:", len(data["rrg_points"]))
