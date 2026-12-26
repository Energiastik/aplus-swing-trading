"""One-off builder for output/results_2026-12-26.json (swing MCP server failed to
connect again this run; agent/*.py modules called directly per ROUTINE_PROMPT.md's
documented fallback, same pattern as scripts/build_results.py from the prior run)."""
from __future__ import annotations
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DATE = "2026-12-26"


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
    {"rank": 1, "etf": "XLC", "sector": "Communication Services", "w1": 6.56, "w4": 12.37, "w12": 6.71, "weighted": 6},
    {"rank": 2, "etf": "XLI", "sector": "Industrials", "w1": 4.02, "w4": 4.46, "w12": 1.94, "weighted": 6},
    {"rank": 3, "etf": "XLE", "sector": "Energy", "w1": 6.48, "w4": 2.62, "w12": 1.62, "weighted": 4},
    {"rank": 4, "etf": "XLF", "sector": "Financials", "w1": 3.81, "w4": -0.34, "w12": 5.47, "weighted": 4},
    {"rank": 5, "etf": "XLB", "sector": "Materials", "w1": 3.45, "w4": -2.09, "w12": 2.96, "weighted": 4},
    {"rank": 6, "etf": "XLY", "sector": "Consumer Discretionary", "w1": 3.40, "w4": 1.53, "w12": 9.60, "weighted": 4},
    {"rank": 7, "etf": "XLRE", "sector": "Real Estate", "w1": 3.17, "w4": 3.99, "w12": 11.49, "weighted": 3},
    {"rank": 8, "etf": "XLK", "sector": "Technology", "w1": 1.41, "w4": 7.72, "w12": -14.27, "weighted": 2},
    {"rank": 9, "etf": "XLU", "sector": "Utilities", "w1": 3.11, "w4": 1.01, "w12": 11.69, "weighted": 1},
    {"rank": 10, "etf": "XLV", "sector": "Health Care", "w1": 2.48, "w4": -0.80, "w12": 8.19, "weighted": 1},
    {"rank": 11, "etf": "XLP", "sector": "Consumer Staples", "w1": 2.15, "w4": -2.59, "w12": 11.55, "weighted": 1},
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
    {"ticker": "U", "composite_score": 66.3, "chart_grade": "B", "sector_stage": "Lagging (XLK)",
     "rr": 2.57, "earnings_days": 46,
     "explanation": "Единственное имя, формально проходящее все жёсткие фильтры (EMA200, R/R от реальных уровней, график≠F, отчёт за горами). После отката к 46.43 цена отскочила к 53.49, но ещё не протестировала зону слияния EMA9/21+VWAP+колл-стена (50-52) — реальный вход требует отката туда. A+ чек-лист 6/9 — ниже порога 'полноценный A+'.",
     "explanation_en": "The only name formally clearing every hard gate (EMA200, R/R from real levels, chart grade != F, earnings far off). After a pullback to 46.43 price bounced to 53.49 but hasn't yet retested the EMA9/21+VWAP+call-wall confluence zone (50-52) — a real entry needs that pullback. A+ checklist scores 6/9 — below the 'full A+' bar."},
    {"ticker": "ZETA", "composite_score": 62.6, "chart_grade": "B", "sector_stage": "Lagging (XLK)",
     "rr": 1.61, "earnings_days": 59,
     "explanation": "Хороший RS (82-й процентиль) и аккуратный восходящий тренд со ступенчатыми базами, но вчерашний откат на объёме в 2.4x выше среднего (10.1М) — возможна фиксация прибыли. Историческое сопротивление всего в 4% выше — реальный R/R ниже порога 2:1.",
     "explanation_en": "Good RS (82nd percentile) and a clean stair-step uptrend, but yesterday's pullback came on 2.4x average volume (10.1M) — possible profit-taking. Historical resistance sits just 4% overhead — real R/R falls short of the 2:1 floor."},
    {"ticker": "LSCC", "composite_score": 61.5, "chart_grade": "B", "sector_stage": "Lagging (XLK) / Neutral (Semis)",
     "rr": 1.32, "earnings_days": 44,
     "explanation": "Чистая многомесячная база (90-150) и мощный пробой, но цена уже на ~35% выше EMA50 — вход сегодня означает погоню без реальной структуры рядом (нулевое слияние сигналов на текущей цене).",
     "explanation_en": "Clean multi-month base (90-150) and a powerful breakout, but price is already ~35% above EMA50 — entering now means chasing with no real structure nearby (zero confluence signals at the current price)."},
    {"ticker": "ATEN", "composite_score": 54.7, "chart_grade": "C", "sector_stage": "Lagging (XLK)",
     "rr": 1.50, "earnings_days": 39,
     "explanation": "Лучший RS в выборке (91-й процентиль), но график параболический — почти вертикальный рост без консолидации справа. В режиме ОСТОРОЖНО C-график — только наблюдение.",
     "explanation_en": "Best RS in the pool (91st percentile), but the chart is parabolic — a near-vertical run with no right-side consolidation. In a CAUTIOUS regime a C-grade chart is context only."},
    {"ticker": "APP", "composite_score": 46.7, "chart_grade": "C", "sector_stage": "Building (XLC)",
     "rr": 1.50, "earnings_days": 46,
     "explanation": "Единственный кандидат из по-настоящему Building-сектора (XLC), с крупным объёмным гэпом 18 дек. (вероятно, новостной катализатор). Но это неподтверждённая 2-я стадия сразу после реклейма EMA200 — высокий риск отката без базы.",
     "explanation_en": "The only candidate from a genuinely Building sector (XLC), with a large volume gap on Dec 18 (likely a news catalyst). But it's an unconfirmed Stage 2 right after reclaiming EMA200 — high fade risk with no base behind it."},
    {"ticker": "P", "composite_score": 43.2, "chart_grade": "C", "sector_stage": "Lagging (XLK)",
     "rr": 2.32, "earnings_days": 60,
     "explanation": "Резкое V-образное восстановление после падения к 85 (нояб.) — уже +65% от минимума. Пробой состоялся, но нет чистой базы для реального структурного стопа рядом с текущей ценой.",
     "explanation_en": "A sharp V-shaped recovery after falling to 85 in November — already +65% off the low. The breakout happened, but there's no clean base for a real structural stop anywhere near the current price."},
    {"ticker": "MPWR", "composite_score": 41.4, "chart_grade": "C", "sector_stage": "Lagging (XLK)",
     "rr": 1.85, "earnings_days": 40,
     "explanation": "Широкий рваный диапазон с июня (1150-1700) без чёткой базы, RS слабый (27-й процентиль).",
     "explanation_en": "A wide, choppy range since June (1150-1700) with no clean base; weak RS (27th percentile)."},
    {"ticker": "SEI", "composite_score": 38.9, "chart_grade": "C", "sector_stage": "Lagging (XLE)",
     "rr": 1.33, "earnings_days": 59,
     "explanation": "Весь год в широком боковике (50-80), RS очень слабый (9-й процентиль) — реальная цель ограничена историческим сопротивлением (~80.5), не формульным таргетом.",
     "explanation_en": "Range-bound all year (50-80), very weak RS (9th percentile) — the real target is capped by historical resistance (~80.5), not the formula-based one."},
    {"ticker": "PTRN", "composite_score": 37.4, "chart_grade": "C", "sector_stage": "n/a (Consumer Cyclical)",
     "rr": 0.47, "earnings_days": 68,
     "explanation": "Отскок упирается прямо в историческое сопротивление (~22.3, всего 4.8% выше) — реальный R/R от этого уровня крайне слабый, сектор не в топ-3.",
     "explanation_en": "The bounce runs straight into historical resistance (~22.3, just 4.8% overhead) — the real R/R from that level is very weak, and the sector isn't in the top 3."},
    {"ticker": "AVEX", "composite_score": 31.0, "chart_grade": "F", "sector_stage": "Lagging (XLI)",
     "rr": 1.02, "earnings_days": 67,
     "explanation": "Нисходящий тренд с мая (40→10), EMA не выстроены по порядку — только недавняя стабилизация. Не для входа.",
     "explanation_en": "A downtrend since May (40→10), EMAs not stacked in order — only a recent stabilization. Not tradable."},
]

VERDICT_U_REASONING_RU = (
    "U (Unity Software) — единственное имя, формально прошедшее все жёсткие фильтры "
    "сегодня (EMA200, R/R≥2 от реальных уровней, график ≠F, отчёт за 46 торговых дней), "
    "но это пограничный, НЕ полноценный A+ сетап — отнеситесь с осторожностью.\n\n"
    "Структура: после отката к 46.43 (16 дек, на повышенном объёме распределения "
    "10.9-12.1М) цена резко отскочила — реклейм 18-21 дек на крупном объёме (12.9М и "
    "17.8М), затем снова откат на угасающем объёме (6.8М, 4.6М) к закрытию 53.49. "
    "Цена ещё НЕ протестировала зону слияния: EMA21 (50.49) + заякоренный VWAP (50.15, "
    "якорь от 2026-11-05) + опционная колл-стена (52.00, открытый интерес 976 "
    "контрактов) на входе 51.00 дают 3 совпадающих сигнала (confluence_count=3). Чуть "
    "ниже, у 48.0, сходятся EMA50 (48.23), историческая зона поддержки (48.35, сила 3) "
    "и put wall (48.0, открытый интерес 1073 контрактов, MarketData.app, экспирация "
    "2027-01-08 / 13 дней) — это структурный стоп.\n\n"
    "План: ждать отката к 51.00 (стандартный вход — отскок EMA9-21/VWAP, пока цена "
    "торгуется выше, 53.49), стоп 47.50 (под кластером EMA50/зоны поддержки/put wall), "
    "цель 60.00 (реалистичная ATR-проекция, не упирается в известное сопротивление). "
    "R/R = 2.57 — диапазон 2:1-2.9:1 (не 3:1+). Ожидаемый рост к цели ≈17.6% от "
    "планового входа.\n\n"
    "Риск: депозит $10,000, риск 1% ($100), риск/акция $3.50 → 28 акций на полный "
    "размер; с коэффициентом режима ОСТОРОЖНО (×0.5) — 14 акций.\n\n"
    "Предостережения: RS всего 54-й процентиль (нужно ≥80 для A+); VDU не обнаружен; "
    "сектор Technology (XLK) формально опережает SPY за 4 недели (+7.7% abs), но "
    "гранулярный разбор держит XLK в статусе Lagging (12-недельный RS глубоко "
    "отрицателен, -14.3%); по 9-пунктовому чек-листу результат 6/9 (ниже порога "
    "'полноценный A+', который требует 7-8 для половинной позиции); колл-стена на "
    "52.00 всего в ~2% выше планового входа — возможна пауза до выхода к цели; текущая "
    "цена (53.49) уже выше триггера входа — если отката к 51 не будет, сетап не "
    "активируется. Режим дня ОСТОРОЖНО (3/4) требует именно A+ сетапов — это имя не "
    "дотягивает до стандарта, поэтому разумно либо подождать подтверждённого отката, "
    "либо пропустить. Подтвердите халяльность самостоятельно (Zoya)."
)
VERDICT_U_REASONING_EN = (
    "U (Unity Software) is the only name that formally clears every hard gate today "
    "(EMA200, R/R>=2 from real levels, chart grade != F, earnings 46 trading days out), "
    "but it's a borderline, NOT a full A+ setup — treat it with caution.\n\n"
    "Structure: after a pullback to 46.43 (Dec 16, on elevated distribution volume of "
    "10.9-12.1M) price snapped back sharply — a reclaim on Dec 18-21 on heavy volume "
    "(12.9M and 17.8M), then faded again on shrinking volume (6.8M, 4.6M) into a 53.49 "
    "close. Price has NOT yet retested the confluence zone: EMA21 (50.49) + the anchored "
    "VWAP (50.15, anchor 2026-11-05) + the options call wall (52.00, 976 contracts open "
    "interest) at an entry of 51.00 give 3 confluent signals (confluence_count=3). Just "
    "below, at 48.0, EMA50 (48.23), a historical support zone (48.35, strength 3) and the "
    "put wall (48.0, 1073 contracts open interest, MarketData.app, 2027-01-08 expiry / "
    "13 days) all line up — that's the structural stop.\n\n"
    "Plan: wait for a pullback to 51.00 (standard entry — EMA9-21/VWAP bounce, while price "
    "currently trades above it at 53.49), stop 47.50 (below the EMA50/support/put-wall "
    "cluster), target 60.00 (a realistic ATR-based projection that doesn't run into known "
    "resistance). R/R = 2.57 — the 2:1-2.9:1 band (not 3:1+). Expected gain to target "
    "~17.6% from the planned entry.\n\n"
    "Risk: $10,000 deposit, 1% risk ($100), $3.50 risk/share -> 28 shares at full size; "
    "with the CAUTIOUS-regime multiplier (x0.5) -> 14 shares.\n\n"
    "Caveats: RS is only the 54th percentile (A+ wants >=80); no VDU present; the "
    "Technology sector (XLK) formally beats SPY over 4 weeks (+7.7% abs), but the "
    "granular read keeps XLK in Lagging status (12-week RS deeply negative, -14.3%); "
    "the 9-point checklist scores 6/9 (below the 'full A+' bar, which needs 7-8 for a "
    "half position); the call wall at 52.00 sits only ~2% above the planned entry — "
    "expect a pause before any run to target; the current price (53.49) is already "
    "above the entry trigger — if no pullback to 51 occurs, the setup never activates. "
    "The day's CAUTIOUS regime (3/4) calls for A+ setups only — this name doesn't meet "
    "that bar, so waiting for a confirmed pullback or skipping it are the reasonable "
    "calls. Confirm halal compliance yourself (Zoya)."
)

data = {
    "date": DATE,
    "macro": {
        "available": True,
        "source": "web_search",
        "error": None,
        "inflation_cpi_yoy_pct": {"actual": 3.7, "actual_date": "ноябрь 2026",
                                    "previous": 3.7, "previous_date": "сентябрь 2026 (посл. сопоставимый г/г; за октябрь 2026 г/г не публиковался из-за провала в данных после шатдауна 2025 г.)"},
        "fed_funds_rate_pct": {"actual": 4.125, "actual_date": "2026-12-09 (диапазон 4.00-4.25%)",
                                 "previous": 3.875, "previous_date": "до 2026-12-09 (диапазон 3.75-4.00%)"},
        "nonfarm_payrolls_change_k": {"actual": -6, "actual_date": "ноябрь 2026",
                                        "previous": 141, "previous_date": "октябрь 2026 (пересмотрено)"},
        "jobless_claims_k": {"actual": 181, "actual_date": "неделя до 2026-12-19",
                               "previous": 181, "previous_date": "неделя до 2026-12-12 (без изменений)"},
        "gdp_growth_pct": {"actual": 4.3, "actual_date": "3кв2026 (вторая оценка)",
                             "previous": 2.2, "previous_date": "2кв2026 (вторая оценка)"},
    },
    "geopolitical": [
        {"headline": "Напряжённость вокруг Ирана и Ормузского пролива держит нефть и золото в тонусе",
         "headline_en": "Iran/Strait of Hormuz tensions keep oil and gold on edge",
         "summary": "В середине декабря сообщалось о новых подрывах танкеров на минах в Ормузском проливе; риск эскалации США-Иран поддерживает премию за геополитический риск в нефти, при этом золото слабеет на опасениях по инфляции и ястребином ФРС.",
         "summary_en": "Mid-December reports described fresh tanker mine strikes in the Strait of Hormuz; US-Iran escalation risk keeps a geopolitical risk premium in oil, while gold has weakened on inflation worries and a hawkish Fed."},
        {"headline": "ФРС повысила ставку до 4.00-4.25% и просигнализировала дальнейшее ужесточение в 2027",
         "headline_en": "Fed hikes to 4.00-4.25%, signals further tightening into 2027",
         "summary": "9 декабря FOMC единогласно поднял целевой диапазон на 25 б.п. (второе повышение в 2026 году); декабрьский dot plot закладывает медианную ставку 4.6% к концу 2027 года — рынок воспринял решение как ястребиное.",
         "summary_en": "On Dec 9 the FOMC unanimously raised the target range by 25bp (the second hike of 2026); the December dot plot pencils in a median 4.6% rate by end-2027 — markets read the decision as hawkish."},
        {"headline": "Праздничное перемирие России и Украины действует на фоне скепсиса наблюдателей",
         "headline_en": "Russia-Ukraine holiday ceasefire in effect amid observer skepticism",
         "summary": "Посредническая пауза 24-26 декабря проходит в разгар сегодняшнего дня; далее запланированы паузы 31 дек.-2 янв. и 6-8 янв., но наблюдатели отмечают, что прошлые перемирия нарушались, оставляя геополитический риск на рынках нефти/газа.",
         "summary_en": "The Dec 24-26 brokered pause is in effect today; further pauses are planned for Dec 31-Jan 2 and Jan 6-8, but observers note past truces have been violated, leaving geopolitical risk in oil/gas markets intact."},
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
        "По широкому расчёту лидируют Communication Services, Industrials и Energy "
        "(Technology сегодня выпал из топ-3 широкого расчёта — 12-недельный результат "
        "рухнул до -14.3% против SPY). При детальном разборе картина схожая: только "
        "XLC (Comm Services) реально в статусе Building — широта 86.4%, бычий EMA-стек, "
        "устойчивый тренд участия (стрик 11 дней, средний стрик 3). XLK (Technology) "
        "формально обгоняет SPY за 4 недели (+7.7%), но по гранулярному разбору сам в "
        "статусе Lagging — и именно он поставил 8 из 11 имён скринера, большинство уже "
        "после резкого движения. Semiconductors (XSD) сегодня Neutral (SRS 0.551, D3D "
        "ещё отрицателен, но улучшился против вчерашнего дня) — стабилизация, не "
        "лидерство. Industrials (XLI) формально #2 в широком расчёте, но гранулярно "
        "Lagging. Energy (XLE) тоже Lagging при слабой широте (22.7%). Вывод: "
        "по-настоящему раннего (Building/Emerging) сектора или темы сегодня нет за "
        "пределами XLC — почти весь пул скринера (кроме APP) идёт из сектора, который "
        "гранулярный разбор числит отстающим, несмотря на формальный широкий топ-3."
    ),
    "sector_rotation_highlights_en": (
        "By the broad check, Communication Services, Industrials and Energy lead today "
        "(Technology dropped out of the broad top-3 — its 12-week result collapsed to "
        "-14.3% vs SPY). The granular picture is similar: only XLC (Comm Services) is "
        "genuinely in Building status — 86.4% breadth, a bullish EMA stack, steady "
        "participation (an 11-day streak, average streak 3). XLK (Technology) formally "
        "beats SPY over 4 weeks (+7.7%), but the granular read itself puts it in "
        "Lagging — and it's the sector that supplied 8 of the screener's 11 names, most "
        "already well into their move. Semiconductors (XSD) is Neutral today (SRS 0.551, "
        "D3D still negative but improved from yesterday) — stabilizing, not leading. "
        "Industrials (XLI) is formally #2 in the broad score but Lagging granularly. "
        "Energy (XLE) is also Lagging with weak breadth (22.7%). Bottom line: there's no "
        "genuinely early (Building/Emerging) sector or theme today outside XLC — nearly "
        "the whole screener pool (bar APP) comes from a sector the granular read scores "
        "as lagging, despite its formal broad top-3 rank."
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
        "Скринер вернул всего 11 имён (из лимита 40), 8 из них — Technology, несмотря "
        "на то что гранулярный разбор числит XLK отстающим; узкая и смещённая выборка. "
        "Только одно имя (U) формально прошло жёсткие фильтры, но его A+ чек-лист "
        "даёт лишь 6/9 (ниже порога 'полноценный A+') и требует отката к зоне входа "
        "51.00, которого ещё не было. Ни один другой кандидат не даёт реального R/R≥2:1 "
        "от настоящих структурных уровней. Подтвердите халяльность каждого тикера "
        "самостоятельно (Zoya) — скрининг AAOIFI в этом прогоне не выполнялся по "
        "явному указанию пользователя. Скринер — это фильтр, а не сигнал; решение — "
        "вручную. Капитал — на первом месте."
    ),
    "footer_note_en": (
        "The screener returned only 11 names (of a 40 limit), 8 of them Technology, "
        "even though the granular read scores XLK as lagging — a narrow, skewed pool. "
        "Only one name (U) formally clears the hard gates, but its A+ checklist scores "
        "just 6/9 (below the 'full A+' bar) and it needs a pullback to the 51.00 entry "
        "zone that hasn't happened yet. No other candidate offers a real R/R>=2:1 from "
        "genuine structural levels. Confirm halal compliance for each ticker yourself "
        "(Zoya) — the AAOIFI screen was skipped this run per standing instruction. The "
        "screener is a filter, not a signal; the decision is manual. Capital comes first."
    ),
}

out = ROOT / "output" / f"results_{DATE}.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Wrote {out} ({out.stat().st_size} bytes)")
print("theme_rotation rows:", len(data["theme_rotation"]))
print("rrg_points rows:", len(data["rrg_points"]))
