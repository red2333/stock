"""
短线策略 shortStock
存在未来函数，但因为费vip模拟走的是后盘数据其实也能用
- 持仓周期 1-5 日，最长 2 周
- 每日开盘调仓
- 持仓 3-5 只，单票上限 25%
- 止损 5% / 止盈 8%
- 含 BOLL、量价、派筹识别
"""

import numpy as np
import pandas as pd
import requests
import json
from jqdata import *
from jqlib.technical_analysis import *


# ============================================================
# 初始化
# ============================================================
def initialize(context):
    set_benchmark('000852.XSHG')  # 中证1000，短线小盘基准
    set_option('use_real_price', True)
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.001,
        open_commission=0.0003, close_commission=0.0003,
        min_commission=5
    ), type='stock')
    set_slippage(FixedSlippage(0.002))  # 短线滑点更真实

    # 资金与持仓
    context.total_capital = 120000
    context.max_hold_num = 4
    context.single_cap = 0.25          # 单票仓位上限 25%
    context.kelly_k = 0.5              # 半凯利

    # 止损止盈
    context.stop_loss = -0.05          # -5% 止损
    context.take_profit = 0.08         # +8% 止盈
    context.max_hold_days = 5          # 最长持有 5 日
    context.entry_days = {}            # stock -> 买入日期

    # 风控
    context.daily_drawdown_limit = -0.03   # 单日组合 -3% 次日减半仓
    context.total_drawdown_limit = -0.10   # 累计 -10% 暂停 1 周
    context.consec_loss_limit = 3          # 连续亏损 3 次 减半仓
    context.cooling_until = None           # 冷却期截止日
    context.consec_losses = 0
    context.last_nav = None
    context.daily_start_nav = None

    # 凯利 / 反马丁
    context.nav_history = []
    context.trade_returns = []
    context.last_rebalance_nav = None

    # 选股缓存
    context.target_values = {}
    context.picks = {}
    context.industry_cache = {}

    # 飞书
    context.feishu_webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/f6380c78-7d5d-4cef-8c69-fa720ba79f33"

    # 调度
    run_daily(before_open, time='before_open')   # 09:15 选股
    run_daily(trade, time='open')                 # 09:30 开盘下单
    run_daily(stop_check, time='11:20')           # 盘中止盈止损
    run_daily(stop_check, time='14:20')          # 盘中止盈止损
    run_daily(after_close, time='after_close')    # 盘后复盘


# ============================================================
# 盘前：选股 + 构建目标仓位
# ============================================================
def before_open(context):
    # 冷却期内不开新仓
    if context.cooling_until is not None and context.current_dt.date() <= context.cooling_until:
        log.info(f'冷却期内，不开新仓，截至 {context.cooling_until}')
        context.target_values = {}
        return

    # 记录当日开盘前净值（用于单日回撤判定）
    context.daily_start_nav = context.portfolio.total_value

    date = context.current_dt.date()

    # 1. 股票池
    universe = get_index_stocks('000852.XSHG', date)
    universe = filter_universe(universe, date)
    log.info(f'[1] 过滤后股票池: {len(universe)}')

    # 2. 市场状态
    market_state = get_market_state(context, date)
    log.info(f'[2] 市场 regime={market_state["regime"]} style={market_state["style"]} '
             f'score={market_state["market_score"]} 情绪={market_state["sentiment"]}')

    # 3. 行业打分
    industry_scores = get_industry_scores(context, date, universe)

    # 4. 个股打分（含 BOLL/量价/派筹识别）
    stock_scores = get_stock_scores(context, date, universe, market_state, industry_scores)
    log.info(f'[3] 有效打分股票: {len(stock_scores)}')

    # 5. 排序选股
    picks = select_top(stock_scores, top_n=10, max_per_industry=2, market_state=market_state)
    context.picks = picks
    log.info(f'[4] Top候选: {len(picks)}只 '
             f'{[(get_security_info(s).display_name, round(info["score"], 2)) for s, info in list(picks.items())[:5]]}')

    # 6. 总仓位
    f_total = calc_total_position(context, market_state)
    total_value = context.total_capital * f_total

    # 7. 构建目标仓位
    context.target_values = build_target_positions(context, picks, total_value, date)
    log.info(f'[5] 目标持仓: {len(context.target_values)}只 仓位={f_total:.1%} 金额={total_value:.0f}')


# ============================================================
# 一、股票池过滤（短线严格版）
# ============================================================
def filter_universe(universe, date):
    if not universe:
        return []

    # 1. 上市 >= 250 天
    all_secs = get_all_securities(types=['stock'], date=date)
    cutoff = date - pd.Timedelta(days=250)
    universe = [s for s in universe
                if s in all_secs.index
                and pd.Timestamp(all_secs.loc[s, 'start_date']) <= pd.Timestamp(cutoff)]
    if not universe:
        return []

    # 2. ST 过滤
    try:
        st_info = get_extras('is_st', universe, end_date=date, count=1)
        if st_info is not None and not st_info.empty:
            st_stocks = set(st_info.columns[st_info.iloc[-1] == True])
            universe = [s for s in universe if s not in st_stocks]
    except Exception as e:
        log.warn(f'ST过滤失败: {e}')

    # 3. 停牌 + 20日日均成交额 >= 2亿 + 流通市值 30-300亿 + 价格 3-50元
    try:
        df = get_price(universe, end_date=date, count=20,
                       fields=['money', 'paused', 'close'], panel=False)
        if df is None or df.empty:
            return []

        last_paused = df.groupby('code')['paused'].last()
        avg_money = df.groupby('code')['money'].mean()
        last_close = df.groupby('code')['close'].last()

        universe = [s for s in universe
                    if s in last_paused.index
                    and not last_paused[s]
                    and avg_money.get(s, 0) >= 2e8
                    and 3 <= last_close.get(s, 0) <= 50]
    except Exception as e:
        log.warn(f'流动性过滤失败: {e}')

    # 4. 流通市值 30-300亿
    try:
        q = query(valuation.code, valuation.circulating_market_cap).filter(
            valuation.code.in_(universe))
        fund = get_fundamentals(q, date=date)
        if fund is not None and not fund.empty:
            fund = fund.set_index('code')
            valid = fund[(fund['circulating_market_cap'] >= 30) &
                         (fund['circulating_market_cap'] <= 300)].index
            universe = [s for s in universe if s in valid]
    except Exception as e:
        log.warn(f'市值过滤失败: {e}')

    return universe


# ============================================================
# 二、市场状态判断（含情绪指标）
# ============================================================
def get_market_state(context, date):
    style_votes = []
    market_score = 50
    sentiment = '中性'
    reasons = []

    # 1. HS300 / 中证1000 比值 + 趋势
    try:
        hs300 = get_price('000300.XSHG', end_date=date, count=60,
                          fields=['close'])['close']
        zz1000 = get_price('000852.XSHG', end_date=date, count=60,
                           fields=['close'])['close']
        ratio = (hs300 / zz1000).dropna()

        if len(ratio) >= 21:
            slope = ratio.iloc[-1] / ratio.iloc[-20] - 1
            if slope > 0.01:
                style_votes.append(1)
                reasons.append(f'大盘比值上行{slope:.1%}')
            elif slope < -0.01:
                style_votes.append(-1)
                reasons.append(f'小盘比值上行{-slope:.1%}')

        ma20 = hs300.rolling(20).mean().iloc[-1]
        ma60 = hs300.rolling(60).mean().iloc[-1]
        close = hs300.iloc[-1]
        if close > ma20:
            market_score += 15
        if close > ma60:
            market_score += 15
        if close > hs300.iloc[-20]:
            market_score += 10
        reasons.append(f'HS300 {">MA20" if close > ma20 else "<MA20"} '
                       f'{">MA60" if close > ma60 else "<MA60"}')
    except Exception as e:
        log.warn(f'趋势判断失败: {e}')

    # 2. 涨停/跌停家数 + 炸板率（情绪）
    try:
        idx_stocks = list(set(
            get_index_stocks('000300.XSHG', date) +
            get_index_stocks('000852.XSHG', date)
        ))
        df = get_price(idx_stocks, end_date=date, count=2,
                       fields=['close', 'high_limit', 'low_limit', 'paused'],
                       panel=False, skip_paused=False)
        if df is not None and not df.empty:
            dates = sorted(df['time'].unique())
            if len(dates) >= 2:
                today_df = df[df['time'] == dates[-1]]
                yest_df = df[df['time'] == dates[-2]]
                limit_up, limit_down, total_active = 0, 0, 0
                for s in today_df['code'].unique():
                    t = today_df[today_df['code'] == s]
                    y = yest_df[yest_df['code'] == s]
                    if t.empty or y.empty or t.iloc[0]['paused']:
                        continue
                    total_active += 1
                    hl = y.iloc[0]['high_limit']
                    ll = y.iloc[0]['low_limit']
                    if hl > 0 and abs(t.iloc[0]['close'] - hl) / hl < 0.001:
                        limit_up += 1
                    if ll > 0 and abs(t.iloc[0]['close'] - ll) / ll < 0.001:
                        limit_down += 1

                if limit_up > 40:
                    market_score += 15
                    sentiment = '偏热'
                    reasons.append(f'涨停{limit_up}家偏热')
                elif limit_up < 15:
                    market_score -= 15
                    sentiment = '偏冷'
                    reasons.append(f'涨停仅{limit_up}家偏冷')
                else:
                    reasons.append(f'涨停{limit_up}家正常')

                if limit_down > 30:
                    market_score -= 10
                    sentiment = '恐慌'
                    reasons.append(f'跌停{limit_down}家恐慌')
    except Exception as e:
        log.warn(f'情绪统计失败: {e}')

    # 3. 综合风格
    style_score = sum(style_votes)
    if style_score >= 2:
        style = '大盘'
    elif style_score <= -2:
        style = '小盘'
    else:
        style = '均衡'

    if market_score >= 70:
        regime = '进攻'
    elif market_score >= 40:
        regime = '中性'
    else:
        regime = '防守'

    return {
        'style': style, 'style_score': style_score,
        'regime': regime, 'market_score': market_score,
        'sentiment': sentiment, 'reasons': reasons,
    }


# ============================================================
# 三、行业打分
# ============================================================
def get_industry_scores(context, date, universe):
    if not universe:
        return {}
    industry_stocks = {}
    for s in universe:
        ind_name = _get_industry_name(context, s, date)
        industry_stocks.setdefault(ind_name, []).append(s)

    scores = {}
    for ind, stocks in industry_stocks.items():
        if len(stocks) < 3:
            continue
        try:
            df = get_price(stocks, end_date=date, count=21,
                           fields=['close', 'money'], panel=False)
            if df is None or df.empty:
                continue
            rets = df.groupby('code')['close'].apply(lambda x: x.iloc[-1] / x.iloc[0] - 1)
            mom = float(rets.mean())

            money_df = df.groupby('code')['money']
            recent = money_df.apply(lambda x: x.iloc[-5:].mean()).mean()
            base = money_df.apply(lambda x: x.iloc[:20].mean()).mean()
            vol_chg = (recent / base - 1) if base > 0 else 0

            crowding = max(0, mom - 0.15)
            score = 0.5 * mom + 0.3 * vol_chg - 0.3 * crowding
            scores[ind] = score
        except Exception as e:
            log.warn(f'行业{ind}打分失败: {e}')

    if scores:
        mx, mn = max(scores.values()), min(scores.values())
        rng = mx - mn
        if rng > 0:
            scores = {k: (v - mn) / rng for k, v in scores.items()}
    return scores


# ============================================================
# 四、个股打分（动量+资金+题材+技术形态+BOLL+量价+派筹识别）
# ============================================================
def get_stock_scores(context, date, universe, market_state, industry_scores):
    if not universe:
        return {}

    style = market_state['style']

    # 1. 60日行情
    try:
        df = get_price(universe, end_date=date, count=60,
                       fields=['close', 'money', 'volume', 'high', 'low'],
                       panel=False, skip_paused=False)
    except Exception as e:
        log.error(f'行情获取失败: {e}')
        return {}
    if df is None or df.empty:
        return {}

    # 2. 财务数据
    fund_dict = {}
    try:
        q = query(valuation.code, valuation.circulating_market_cap,
                  indicator.roe, indicator.inc_net_profit_year_on_year
                  ).filter(valuation.code.in_(universe))
        fund = get_fundamentals(q, date=date)
        if fund is not None and not fund.empty:
            fund_dict = fund.set_index('code').to_dict('index')
    except Exception as e:
        log.warn(f'财务数据获取失败: {e}')

    # 行业 Top3
    top3_inds = set()
    if industry_scores:
        top3_inds = set([x[0] for x in sorted(industry_scores.items(),
                                              key=lambda x: x[1], reverse=True)[:3]])

    scores = {}
    for stock in universe:
        sub = df[df['code'] == stock].sort_values('time')
        if len(sub) < 21:
            continue

        close = sub['close'].reset_index(drop=True)
        money = sub['money'].reset_index(drop=True)
        volume = sub['volume'].reset_index(drop=True)
        high = sub['high'].reset_index(drop=True)
        low = sub['low'].reset_index(drop=True)

        # ===== 动量因子 (40%) =====
        mom_5 = close.iloc[-1] / close.iloc[-5] - 1 if len(close) >= 6 else 0
        mom_3 = close.iloc[-1] / close.iloc[-3] - 1 if len(close) >= 4 else 0
        mom_20 = close.iloc[-1] / close.iloc[-20] - 1 if len(close) >= 21 else 0
        above_ma5 = close.iloc[-1] > close.iloc[-5:].mean()
        above_ma10 = close.iloc[-1] > close.iloc[-10:].mean()

        # 高位追高风险
        high_risk = mom_5 > 0.30 or mom_20 > 0.30
        mom_score = 0.4 * _norm(mom_5, -0.05, 0.15) + 0.3 * _norm(mom_3, -0.03, 0.10) + 0.3 * _norm(mom_20, -0.05, 0.20)
        if above_ma5:
            mom_score += 0.1
        if above_ma10:
            mom_score += 0.05
        if high_risk:
            mom_score *= 0.5  # 追高减分

        # ===== 资金面因子 (25%) =====
        vol_5 = volume.iloc[-5:].mean()
        vol_20 = volume.iloc[-20:].mean()
        vol_ratio = vol_5 / vol_20 if vol_20 > 0 else 1
        turnover_proxy = money.iloc[-1] / (fund_dict.get(stock, {}).get('circulating_market_cap', 1) * 1e8)
        flow_score = 0.5 * _norm(vol_ratio, 0.8, 2.0) + 0.5 * _norm(turnover_proxy, 0.02, 0.15)

        # ===== 题材/板块因子 (15%) =====
        ind_name = _get_industry_name(context, stock, date)
        ind_score = industry_scores.get(ind_name, 0)
        is_top_industry = ind_name in top3_inds
        theme_score = 0.7 * ind_score + (0.3 if is_top_industry else 0)

        # ===== 技术形态因子 (20%) =====
        tech_score, dispatch_flag = calc_technical_score(close, high, low, volume, money)
        if dispatch_flag:
            log.info(f'{stock} 派筹嫌疑 → 一票否决')
            continue

        # ===== 综合得分 =====
        total = 0.40 * mom_score + 0.25 * flow_score + 0.15 * theme_score + 0.20 * tech_score

        scores[stock] = {
            'score': total,
            'industry': ind_name,
            'mom_5': mom_5, 'mom_20': mom_20,
            'vol_ratio': vol_ratio,
            'is_top_industry': is_top_industry,
        }

    # 归一化
    if scores:
        mx = max(s['score'] for s in scores.values())
        if mx > 0:
            for s in scores:
                scores[s]['score'] = scores[s]['score'] / mx
    return scores


# ============================================================
# 技术形态：BOLL + 量价 + 派筹识别
# ============================================================
def calc_technical_score(close, high, low, volume, money):
    """
    返回 (tech_score, dispatch_flag)
    dispatch_flag=True 表示派筹嫌疑，一票否决
    """
    tech = 0.0
    dispatch_signals = 0

    # ---------- BOLL ----------
    if len(close) >= 20:
        ma = close.rolling(20).mean()
        std = close.rolling(20).std()
        upper = ma + 2 * std
        mid = ma
        lower = ma - 2 * std
        bw = (upper - lower) / mid  # 带宽

        price = close.iloc[-1]
        mid_now = mid.iloc[-1]
        upper_now = upper.iloc[-1]
        lower_now = lower.iloc[-1]
        mid_slope = mid.iloc[-1] - mid.iloc[-5] if len(mid) >= 6 else 0

        if price > mid_now and mid_slope > 0:
            tech += 0.06
        if price > upper_now:
            tech += 0.03  # 强势但超买
            dispatch_signals += 1  # 突破上轨是派筹条件之一
        if price < lower_now:
            tech += 0.015  # 超跌反弹
        if price < mid_now and mid_slope < 0:
            tech -= 0.06

        # 带宽收缩
        if len(bw) >= 60 and bw.iloc[-1] < bw.iloc[-60:].quantile(0.3):
            tech += 0  # 观望
        else:
            tech += 0.015

    # ---------- MACD ----------
    # 简化判断：5日EMA 上穿 20日EMA
    if len(close) >= 20:
        ema5 = close.ewm(span=5, adjust=False).mean()
        ema20 = close.ewm(span=20, adjust=False).mean()
        if ema5.iloc[-1] > ema20.iloc[-1] and ema5.iloc[-2] <= ema20.iloc[-2]:
            tech += 0.03  # 金叉
        elif ema5.iloc[-1] < ema20.iloc[-1] and ema5.iloc[-2] >= ema20.iloc[-2]:
            tech -= 0.05  # 死叉

    # ---------- 量价矩阵 ----------
    if len(volume) >= 20:
        vol_now = volume.iloc[-1]
        vol_5 = volume.iloc[-5:].mean()
        vol_20 = volume.iloc[-20:].mean()
        vol_ratio = vol_now / vol_20 if vol_20 > 0 else 1

        price_chg = close.iloc[-1] / close.iloc[-2] - 1 if len(close) >= 2 else 0

        # 涨 + 缩量 = 筹码锁定（最佳）
        if price_chg > 0 and vol_ratio < 0.8:
            tech += 0.04
        # 涨 + 温和放量 = 健康
        elif price_chg > 0 and 1.0 <= vol_ratio <= 2.0:
            tech += 0.02
        # 涨 + 巨量 = 派筹嫌疑
        elif price_chg > 0 and vol_ratio > 3.0:
            tech -= 0.03
            dispatch_signals += 1
        # 跌 + 缩量 = 洗盘
        elif price_chg < 0 and vol_ratio < 0.8:
            tech += 0.015
        # 跌 + 放量 = 出逃
        elif price_chg < 0 and vol_ratio > 1.5:
            tech -= 0.04

    # ---------- K线形态（长上影） ----------
    if len(high) >= 1 and len(close) >= 1:
        body = abs(close.iloc[-1] - close.iloc[-2]) if len(close) >= 2 else 0
        upper_shadow = high.iloc[-1] - max(close.iloc[-1], close.iloc[-2] if len(close) >= 2 else close.iloc[-1])
        if body > 0 and upper_shadow > 2 * body:
            dispatch_signals += 1  # 长上影

    # ---------- 涨幅收窄（量价背离） ----------
    if len(close) >= 3:
        chg_1 = close.iloc[-1] / close.iloc[-2] - 1
        chg_2 = close.iloc[-2] / close.iloc[-3] - 1
        if chg_1 > 0 and chg_2 > 0 and chg_1 < 0.5 * chg_2:
            if len(volume) >= 2 and volume.iloc[-1] > 2 * volume.iloc[-2]:
                dispatch_signals += 1

    # ---------- 高位判定 ----------
    high_60 = close.max() if len(close) >= 60 else close.max()
    price_now = close.iloc[-1]
    pos_high = (price_now - close.min()) / (high_60 - close.min() + 1e-9)
    if pos_high > 0.8:  # 60日高位区
        dispatch_signals += 1

    # ---------- 派筹一票否决 ----------
    dispatch_flag = dispatch_signals >= 3
    return tech, dispatch_flag


# ============================================================
# 五、选股排序（行业分散 + 风格约束）
# ============================================================
def select_top(stock_scores, top_n=10, max_per_industry=2, market_state=None):
    if not stock_scores:
        return {}
    sorted_stocks = sorted(stock_scores.items(), key=lambda x: x[1]['score'], reverse=True)
    style = market_state['style'] if market_state else '均衡'

    picks = {}
    ind_count = {}
    for stock, info in sorted_stocks:
        ind = info.get('industry', '未知')
        if ind_count.get(ind, 0) >= max_per_industry:
            continue
        picks[stock] = info
        ind_count[ind] = ind_count.get(ind, 0) + 1
        if len(picks) >= top_n:
            break
    return picks


# ============================================================
# 六、仓位控制
# ============================================================
def calc_total_position(context, market_state):
    f_kelly = calc_portfolio_kelly(context)
    m = update_anti_martin(context)
    cap = {'进攻': 0.9, '中性': 0.6, '防守': 0.2}[market_state['regime']]

    # 连续亏损减半
    if context.consec_losses >= context.consec_loss_limit:
        cap *= 0.5
        log.info(f'连续亏损{context.consec_losses}次，仓位减半')

    return min(f_kelly * m, cap)


def calc_portfolio_kelly(context):
    returns = context.trade_returns[-60:]
    if len(returns) < 20:
        p, b = 0.55, 1.5
    else:
        wins = [r for r in returns if r > 0]
        losses = [r for r in returns if r < 0]
        p = len(wins) / len(returns)
        avg_win = np.mean(wins) if wins else 0
        avg_loss = abs(np.mean(losses)) if losses else 1e-6
        b = avg_win / avg_loss if avg_loss > 0 else 1.5
    if b <= 0:
        return 0
    f = max(0, min(1, p - (1 - p) / b))
    return f * context.kelly_k


def update_anti_martin(context):
    if len(context.nav_history) < 2:
        return 1.0
    nav = context.nav_history[-1]
    nav_ma = np.mean(context.nav_history[-20:]) if len(context.nav_history) >= 20 else nav
    high = max(context.nav_history)
    dd = (high - nav) / high if high > 0 else 0

    if dd > 0.15:
        m = 0.5
    elif dd > 0.10:
        m = 0.7
    elif nav > nav_ma:
        m = 1.2
    else:
        m = 0.9

    if len(context.trade_returns) >= 2:
        if context.trade_returns[-1] > 0 and context.trade_returns[-2] > 0:
            m = min(1.5, m * 1.1)
        elif context.trade_returns[-1] < 0 and context.trade_returns[-2] < 0:
            m = max(0.3, m * 0.8)
    return m


def build_target_positions(context, picks, total_value, date):
    candidates = []
    for stock, info in picks.items():
        max_value_i = context.total_capital * context.single_cap
        candidates.append((stock, info['score'], max_value_i, info.get('industry', '未知')))

    candidates.sort(key=lambda x: x[1], reverse=True)
    n = min(context.max_hold_num, len(candidates), int(total_value // 10000))
    candidates = candidates[:n]

    sum_score = sum(c[1] for c in candidates) or 1
    target = {}
    for stock, score, max_value_i, ind in candidates:
        value = min(total_value * score / sum_score, max_value_i)
        if value >= 10000:
            target[stock] = value
    return dict(sorted(target.items(), key=lambda x: picks[x[0]]['score'], reverse=True)[:context.max_hold_num])


# ============================================================
# 七、交易执行（先卖后买 + 止损止盈 + 时间止损）
# ============================================================
def trade(context):
    current_data = get_current_data()

    # ===== 1. 记录下单前的持仓快照（飞书消息使用，避免下单后清零） =====
    pre_positions = {s: (p.total_amount, p.avg_cost, p.value)
                     for s, p in context.portfolio.positions.items() if p.total_amount > 0}

    # ===== 2. 止损止盈 + 时间止损 =====
    sells = []
    today = context.current_dt.date()
    for stock, pos in list(context.portfolio.positions.items()):
        if pos.total_amount == 0:
            continue
        if stock not in context.entry_days:
            continue
        entry_date = context.entry_days[stock]
        hold_days = (today - entry_date).days
        cost = pos.avg_cost
        price = current_data[stock].last_price
        pnl = price / cost - 1

        reason = None
        if pnl <= context.stop_loss:
            reason = '止损'
        elif pnl >= context.take_profit:
            reason = '止盈'
        elif hold_days >= context.max_hold_days:
            reason = '时间止损'
        elif stock not in context.target_values:
            reason = '信号剔除'

        if reason:
            sells.append((stock, get_security_info(stock).display_name, 0, reason))

    # ===== 3. 调仓：剔除目标外的持仓 =====
    target = context.target_values
    current_values = {s: p.value for s, p in context.portfolio.positions.items() if p.total_amount > 0}

    for stock, cur in current_values.items():
        if stock in target:
            continue
        if stock not in [s[0] for s in sells]:
            sells.append((stock, get_security_info(stock).display_name, 0, '调仓剔除'))

    # ===== 4. 先卖 =====
    for stock, name, tgt, reason in sells:
        pos = context.portfolio.positions.get(stock)
        if pos is None or pos.closeable_amount <= 0:   # T+1/无仓：不可平仓则跳过
            continue
        if not current_data[stock].paused and current_data[stock].last_price > current_data[stock].low_limit:
            order_target_value(stock, 0)
            log.info(f'卖出 {stock} {name} 原因:{reason}')
            if stock in context.entry_days:
                del context.entry_days[stock]

    # ===== 5. 买入 / 加仓 =====
    buys = []
    for stock, tgt in target.items():
        cur = current_values.get(stock, 0)
        if tgt > 0 and cur == 0:
            buys.append((stock, get_security_info(stock).display_name, tgt, '新进'))
        elif tgt > 0 and tgt - cur > max(1000, tgt * 0.2):
            buys.append((stock, get_security_info(stock).display_name, tgt, '加仓'))

    for stock, name, tgt, reason in buys:
        price = current_data[stock].last_price
        if not current_data[stock].paused and price < current_data[stock].high_limit and price > 0:
            shares = int(tgt / price / 100) * 100   # 向下取整到整数手，避免引擎整手修正
            if shares >= 100:
                order_target(stock, shares)
                if stock not in context.entry_days:
                    context.entry_days[stock] = today
                log.info(f'买入 {stock} {name} 目标{tgt:.0f} 实际{shares}股 原因:{reason}')

    # ===== 6. 飞书通知（使用下单前的持仓快照计算卖出量） =====
    if buys or sells:
        send_to_feishu(context, 'all', {
            'buy': [{'code': s, 'name': n, 'price': current_data[s].last_price,
                     'amount': int(tgt / current_data[s].last_price / 100) * 100,
                     'hold_amount': context.portfolio.positions[s].total_amount if s in context.portfolio.positions else 0,
                     'reason': r} for s, n, tgt, r in buys],
            'sale': [{'code': s, 'name': n, 'price': current_data[s].last_price,
                      'amount': pre_positions.get(s, (0,))[0],  # 使用下单前快照
                      'remain_amount': 0, 'reason': r} for s, n, tgt, r in sells],
            'hold': [{'code': s, 'name': get_security_info(s).display_name,
                      'price': current_data[s].last_price,
                      'amount': p.total_amount, 'cost': p.avg_cost}
                     for s, p in context.portfolio.positions.items() if p.total_amount > 0]
        })


# ============================================================
# 盘中止盈止损监控
# ============================================================
def stop_check(context):
    if context.cooling_until is not None and context.current_dt.date() <= context.cooling_until:
        return
    current_data = get_current_data()
    sold = []
    for stock, pos in list(context.portfolio.positions.items()):
        if pos.total_amount == 0 or stock not in context.entry_days:
            continue
        if pos.closeable_amount <= 0:   # T+1：当日买入不可卖，止损止盈顺延至次日
            continue
        cost = pos.avg_cost
        price = current_data[stock].last_price
        pnl = price / cost - 1
        if pnl <= context.stop_loss or pnl >= context.take_profit:
            # X if condition else Y  （三元运算符）

            reason = '止损' if pnl <= context.stop_loss else '止盈'
            if not current_data[stock].paused and current_data[stock].last_price > current_data[stock].low_limit:
                amount = pos.total_amount  # 下单前快照（清仓后持仓归零）
                name = get_security_info(stock).display_name
                order_target_value(stock, 0)
                log.info(f'盘中{reason} {stock} {name} pnl={pnl:.2%}')
                if stock in context.entry_days:
                    del context.entry_days[stock]
                sold.append((stock, name, current_data[stock].last_price, amount, reason))

    # 飞书通知（仅卖出）：命中止损/止盈并成功下单后播报
    if sold:
        send_to_feishu(context, 'all', {
            'sale': [{'code': s, 'name': n, 'price': p,
                      'amount': amt, 'remain_amount': 0, 'reason': r}
                     for s, n, p, amt, r in sold]
        })


# ============================================================
# 八、风控 + 盘后复盘
# ============================================================
def after_close(context):
    nav = context.portfolio.total_value
    context.nav_history.append(nav)
    if len(context.nav_history) > 120:
        context.nav_history = context.nav_history[-120:]

    # 1. 单日回撤
    if context.daily_start_nav:
        daily_ret = nav / context.daily_start_nav - 1
        if daily_ret <= context.daily_drawdown_limit:
            log.warn(f'单日回撤{daily_ret:.2%}触发减半仓')
            # 次日 target 缩减 50%
            context.target_values = {k: v * 0.5 for k, v in context.target_values.items()}

    # 2. 累计回撤 → 冷却期
    high = max(context.nav_history)
    dd = (high - nav) / high if high > 0 else 0
    if dd >= 0.10:
        context.cooling_until = context.current_dt.date() + pd.Timedelta(days=7)
        log.warn(f'累计回撤{dd:.2%}触发冷却期至 {context.cooling_until}')

    # 3. 连续亏损统计
    if context.last_nav is not None:
        ret = nav / context.last_nav - 1
        if ret < 0:
            context.consec_losses += 1
        else:
            context.consec_losses = 0
    context.last_nav = nav

    # 4. 记录交易收益
    if context.last_rebalance_nav is not None:
        ret = nav / context.last_rebalance_nav - 1
        context.trade_returns.append(ret)
        context.trade_returns = context.trade_returns[-120:]
    context.last_rebalance_nav = nav

    log.info(f'盘后净值 {nav:.0f} 回撤{dd:.2%} 连亏{context.consec_losses}次')


# ============================================================
# 九、飞书通知
# ============================================================
def send_to_feishu(context, action, stocks):
    return
    webhook_url = context.feishu_webhook

    def fmt_buy(lst):
        return "\n".join(["【买入】"] + [
            f"  {s['name']}({s['code']}) 价:{s['price']:.2f} 买:{s['amount']}股 "
            f"持仓:{s['hold_amount']}股 理由:{s['reason']}" for s in lst])

    def fmt_sale(lst):
        return "\n".join(["【卖出】"] + [
            f"  {s['name']}({s['code']}) 价:{s['price']:.2f} 卖:{s['amount']}股 "
            f"剩余:{s['remain_amount']}股 理由:{s['reason']}" for s in lst])

    def fmt_hold(lst):
        return "\n".join(["【持仓】"] + [
            f"  {s['name']}({s['code']}) 现价:{s['price']:.2f} "
            f"数量:{s['amount']}股 成本:{s['cost']:.2f}" for s in lst])

    parts = []
    if stocks.get('buy'):
        parts.append(fmt_buy(stocks['buy']))
    if stocks.get('sale'):
        parts.append(fmt_sale(stocks['sale']))
    if stocks.get('hold'):
        parts.append(fmt_hold(stocks['hold']))

    text = "\n\n".join(parts)
    if not text.strip():
        return

    text = f"{context.current_dt.strftime('%Y-%m-%d %H:%M')}\n{text}"
    message = {"msg_type": "text", "content": {"text": text}}

    log.info(f'飞书消息预览 >>>\n{text}\n<<< 飞书消息预览结束')

    try:
        resp = requests.post(webhook_url, headers={"Content-Type": "application/json"},
                             data=json.dumps(message), timeout=5)
        if resp.status_code != 200:
            log.error(f"飞书发送失败: {resp.text}")
    except Exception as e:
        log.warn(f"飞书发送异常（回测无外网属正常）: {str(e)[:80]}")


# ============================================================
# 工具
# ============================================================
def _get_industry_name(context, stock, date=None):
    # 缓存 key 带日期，避免不同日期返回历史/当前混淆
    cache_key = (stock, date)
    if cache_key in context.industry_cache:
        return context.industry_cache[cache_key]
    try:
        # 传 date 返回回测时点的行业分类，避免未来函数
        ind = get_industry(stock, date) if date else get_industry(stock)
        if not ind or 'sw_l1' not in ind:
            name = '未知'
        else:
            val = ind['sw_l1']
            if isinstance(val, dict):
                name = val.get('industry_name', '未知')
            else:
                name = val if val else '未知'
    except Exception:
        name = '未知'
    context.industry_cache[cache_key] = name
    return name


def _norm(x, lo, hi):
    """线性归一到 [0,1]，超出范围截断"""
    if hi == lo:
        return 0.5
    return max(0.0, min(1.0, (x - lo) / (hi - lo)))
