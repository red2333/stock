import numpy as np
import pandas as pd
import requests
import json


def initialize(context):
    set_benchmark('000985.XSHG')
    set_option('use_real_price', True)
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.001,
        open_commission=0.0003, close_commission=0.0003,
        min_commission=5
    ), type='stock')
    set_slippage(FixedSlippage(0.001))

    context.total_capital = 300000
    context.max_hold_num = 10
    context.kelly_k = 0.5
    context.industry_cap = 0.25   # 行业上限25%
    context.nav_history = []
    context.trade_returns = []
    context.last_rebalance_nav = None
    context.target_values = {}
    context.industry_cache = {}   # 行业缓存，避免重复调用 get_industry
    context.feishu_webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/f6380c78-7d5d-4cef-8c69-fa720ba79f33"

    run_weekly(rebalance, weekday=5, time='close')
    run_daily(trade_and_notify, time='open')


# ============================================================
# 主流程：周频选股 + 仓位构建
# ============================================================

def rebalance(context):
    # 记录上一期收益，供反马丁使用
    if context.last_rebalance_nav is not None:
        ret = context.portfolio.total_value / context.last_rebalance_nav - 1
        context.trade_returns.append(ret)
        context.trade_returns = context.trade_returns[-120:]
    context.last_rebalance_nav = context.portfolio.total_value

    date = context.current_dt.date()

    # 1. 股票池
    universe = get_index_stocks('000985.XSHG', date)
    universe = filter_universe(universe, date)
    log.info(f'[1] 过滤后股票池大小: {len(universe)}')

    # 2. 市场状态与风格
    market_state = get_market_state(context, date)
    log.info(f'[2] 市场状态: style={market_state["style"]} score={market_state["style_score"]} '
             f'regime={market_state["regime"]} market_score={market_state["market_score"]}')
    log.info(f'    理由: {"; ".join(market_state["reasons"])}')

    # 3. 行业主线
    industry_scores = get_industry_scores(context, date, universe)
    top3 = sorted(industry_scores.items(), key=lambda x: x[1], reverse=True)[:3]
    log.info(f'[3] 行业Top3: {top3}')

    # 4. 个股打分与筛选
    stock_scores = get_stock_scores(context, date, universe, market_state, industry_scores)
    picks = select_top(stock_scores, top_n=20, max_per_industry=3, market_state=market_state)
    log.info(f'[4] 选出Top候选: {len(picks)}只')

    # 5. 总仓位 = 凯利 × 反马丁 × 状态上限
    f_total = calc_total_position(context, market_state)
    total_value = context.total_capital * f_total

    # 6. 目标持仓
    context.target_values = build_target_positions(context, picks, total_value, date)
    log.info(f'[5] 目标持仓: {len(context.target_values)}只 总仓位={f_total:.1%} 投入={total_value:.0f}')


# ============================================================
# 一、股票池过滤
# ============================================================

def filter_universe(universe, date):
    if not universe:
        return []

    # 1. 上市不足120天过滤
    all_secs = get_all_securities(types=['stock'], date=date)
    cutoff_date = date - pd.Timedelta(days=120)
    universe = [s for s in universe
                if s in all_secs.index
                and pd.Timestamp(all_secs.loc[s, 'start_date']) <= pd.Timestamp(cutoff_date)]

    if not universe:
        return []

    # 2. ST / *ST 过滤
    try:
        st_info = get_extras('is_st', universe, end_date=date, count=1)
        if st_info is not None and not st_info.empty:
            st_stocks = set(st_info.columns[st_info.iloc[-1] == True])
            universe = [s for s in universe if s not in st_stocks]
    except Exception as e:
        log.warn(f'ST过滤失败: {e}')

    # 3. 停牌 + 20日日均成交额过滤
    try:
        df = get_price(universe, end_date=date, count=20,
                       fields=['money', 'paused'], panel=False)
        if df is None or df.empty:
            return []

        # 停牌（最近一日 paused=True 剔除）
        last_paused = df.groupby('code')['paused'].last()
        universe = [s for s in universe if s in last_paused.index and not last_paused[s]]

        # 20日日均成交额 >= 5000万
        avg_money = df.groupby('code')['money'].mean()
        liquid = set(avg_money[avg_money >= 5e7].index)
        universe = [s for s in universe if s in liquid]
    except Exception as e:
        log.warn(f'流动性过滤失败: {e}')

    # 4. 财务异常过滤：ROE < -20% 或 净利同比大幅下滑（<-50%）
    try:
        q = query(
            valuation.code,
            indicator.roe_ratio,
            indicator.inc_net_profit_year_on_year,
        ).filter(valuation.code.in_(universe))
        fund = get_fundamentals(q, date=date)
        if fund is not None and not fund.empty:
            fund = fund.set_index('code')
            # ROE 严重为负（NaN 当作 0 处理）
            bad_roe = set(fund.index[fund['roe_ratio'].fillna(0) < -20])
            # 净利同比下滑超过 50%
            bad_profit = set(fund.index[fund['inc_net_profit_year_on_year'].fillna(0) < -50])
            bad = bad_roe | bad_profit
            universe = [s for s in universe if s not in bad]
    except Exception as e:
        log.warn(f'财务过滤失败: {e}')

    return universe


# ============================================================
# 二、市场风格判断（多指标投票）
# ============================================================

def get_market_state(context, date):
    style_votes = []  # 每票 -1/0/+1
    market_score = 50
    reasons = []

    # ---------- 1. 沪深300/中证1000 比值 ----------
    try:
        hs300 = get_price('000300.XSHG', end_date=date, count=60,
                          fields=['close'])['close']
        zz1000 = get_price('000852.XSHG', end_date=date, count=60,
                           fields=['close'])['close']
        ratio = (hs300 / zz1000).dropna()

        # 20日斜率
        if len(ratio) >= 21:
            slope = ratio.iloc[-1] / ratio.iloc[-20] - 1
            if slope > 0.01:
                style_votes.append(1)
                reasons.append(f'大盘比值上行{slope:.1%}')
            elif slope < -0.01:
                style_votes.append(-1)
                reasons.append(f'小盘比值上行{-slope:.1%}')

        # 60日分位
        if len(ratio) >= 60:
            r_min, r_max = ratio.min(), ratio.max()
            pct = (ratio.iloc[-1] - r_min) / (r_max - r_min) if r_max > r_min else 0.5
            if pct > 0.7:
                style_votes.append(1)
                reasons.append(f'大盘比值60日高位{pct:.0%}')
            elif pct < 0.3:
                style_votes.append(-1)
                reasons.append(f'小盘比值60日低位{pct:.0%}')

        # 沪深300 MA 判断市场状态
        ma20 = hs300.rolling(20).mean().iloc[-1]
        ma60 = hs300.rolling(60).mean().iloc[-1]
        close = hs300.iloc[-1]
        if close > ma20:
            market_score += 15
        if close > ma60:
            market_score += 15
        if close > hs300.iloc[-20]:
            market_score += 10
        reasons.append(
            f'HS300 {">MA20" if close > ma20 else "<MA20"} '
            f'{">MA60" if close > ma60 else "<MA60"}'
        )
    except Exception as e:
        log.warn(f'风格判断-比值失败: {e}')

    # ---------- 2. 涨停家数（市场热度） ----------
    try:
        idx_stocks = list(set(
            get_index_stocks('000300.XSHG', date) +
            get_index_stocks('000852.XSHG', date)
        ))
        df = get_price(idx_stocks, end_date=date, count=2,
                       fields=['close', 'high_limit', 'paused'],
                       panel=False, skip_paused=False)
        if df is not None and not df.empty:
            dates = sorted(df['time'].unique())
            if len(dates) >= 2:
                today_df = df[df['time'] == dates[-1]]
                yest_df = df[df['time'] == dates[-2]]
                limit_up = 0
                for s in today_df['code'].unique():
                    t = today_df[today_df['code'] == s]
                    y = yest_df[yest_df['code'] == s]
                    if t.empty or y.empty:
                        continue
                    if t.iloc[0]['paused']:
                        continue
                    hl = y.iloc[0]['high_limit']
                    if hl > 0 and abs(t.iloc[0]['close'] - hl) / hl < 0.001:
                        limit_up += 1
                if limit_up > 30:
                    market_score += 10
                    reasons.append(f'涨停{limit_up}家偏热')
                elif limit_up < 10:
                    market_score -= 10
                    reasons.append(f'涨停仅{limit_up}家偏冷')
                else:
                    reasons.append(f'涨停{limit_up}家正常')
    except Exception as e:
        log.warn(f'涨停统计失败: {e}')

    # ---------- 3. 综合 ----------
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
        'style': style,
        'style_score': style_score,
        'regime': regime,
        'market_score': market_score,
        'reasons': reasons,
    }


# ============================================================
# 三、行业主线打分
# ============================================================

def get_industry_scores(context, date, universe):
    if not universe:
        return {}

    # 按申万一级行业分组（带缓存）
    industry_stocks = {}
    for s in universe:
        ind_name = _get_industry_name(context, s)
        industry_stocks.setdefault(ind_name, []).append(s)

    scores = {}
    for ind, stocks in industry_stocks.items():
        if len(stocks) < 3:
            continue
        try:
            # 1. 20日动量
            df = get_price(stocks, end_date=date, count=21,
                           fields=['close', 'money'], panel=False)
            if df is None or df.empty:
                continue
            rets = df.groupby('code')['close'].apply(
                lambda x: x.iloc[-1] / x.iloc[0] - 1
            )
            mom = float(rets.mean())

            # 2. 行业成交额占比变化（近5日均/前20日均 - 1）
            money_df = df.groupby('code')['money']
            recent_money = money_df.apply(lambda x: x.iloc[-5:].mean()).mean()
            base_money = money_df.apply(lambda x: x.iloc[:20].mean()).mean()
            vol_chg = (recent_money / base_money - 1) if base_money > 0 else 0

            # 3. 拥挤度：动量过高扣分（简单版）
            crowding = max(0, mom - 0.15)  # 涨幅>15%视为拥挤

            # 综合：0.5*动量 + 0.3*成交额变化 - 0.3*拥挤度
            score = 0.5 * mom + 0.3 * vol_chg - 0.3 * crowding
            scores[ind] = score
        except Exception as e:
            log.warn(f'行业{ind}打分失败: {e}')
            continue

    # 归一化到 [0, 1]
    if scores:
        max_s = max(scores.values())
        min_s = min(scores.values())
        rng = max_s - min_s
        if rng > 0:
            scores = {k: (v - min_s) / rng for k, v in scores.items()}

    return scores


# ============================================================
# 四、个股打分（按风格选因子）
# ============================================================

def get_stock_scores(context, date, universe, market_state, industry_scores):
    if not universe:
        return {}

    style = market_state['style']
    style_score = market_state['style_score']

    # 1. 批量获取60日行情
    try:
        df = get_price(universe, end_date=date, count=60,
                       fields=['close', 'money', 'volume'],
                       panel=False, skip_paused=False)
    except Exception as e:
        log.error(f'行情获取失败: {e}')
        return {}
    if df is None or df.empty:
        return {}

    # 2. 批量获取财务数据（ROE 在 indicator 表，不在 valuation 表）
    fund_dict = {}
    try:
        q = query(
            valuation.code,
            valuation.circulating_market_cap,    # 流通市值(亿)
            valuation.pe_ratio,                   # PE
            indicator.roe_ratio,                  # ROE %
            indicator.inc_revenue_year_on_year,
            indicator.inc_net_profit_year_on_year,
        ).filter(valuation.code.in_(universe))
        fund = get_fundamentals(q, date=date)
        if fund is not None and not fund.empty:
            fund_dict = fund.set_index('code').to_dict('index')
    except Exception as e:
        log.warn(f'财务数据获取失败: {e}')

    # 2.1 按行业平均 ROE 填充缺失值（用户要求）
    industry_roe_avg = {}
    for stock in universe:
        fd = fund_dict.get(stock, {})
        roe_val = fd.get('roe_ratio')
        if roe_val is not None and not (isinstance(roe_val, float) and np.isnan(roe_val)):
            ind_n = _get_industry_name(context, stock)
            industry_roe_avg.setdefault(ind_n, []).append(float(roe_val))
    industry_roe_avg = {k: float(np.mean(v)) for k, v in industry_roe_avg.items() if v}

    # 行业前3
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

        # 通用因子
        mom_20 = close.iloc[-1] / close.iloc[-20] - 1
        rev_5 = -(close.iloc[-1] / close.iloc[-5] - 1)  # 5日反转（超跌反弹）
        liq = money.iloc[-20:].mean()
        liq_score = min(liq / 1e8, 1.0)

        # 财务因子（ROE 缺失则用行业平均 ROE 替代）
        fd = fund_dict.get(stock, {})
        roe = fd.get('roe_ratio')
        if roe is None or (isinstance(roe, float) and np.isnan(roe)):
            ind_n = _get_industry_name(context, stock)
            roe = industry_roe_avg.get(ind_n, 0)
        rev_growth = fd.get('inc_revenue_year_on_year', 0) or 0
        profit_growth = fd.get('inc_net_profit_year_on_year', 0) or 0
        mktcap = fd.get('circulating_market_cap', 0) or 0

        # 大/小盘分类
        is_large = mktcap > 200
        is_small = mktcap < 50
        if is_large:
            stock_style = '大盘'
        elif is_small:
            stock_style = '小盘'
        else:
            stock_style = '中盘'

        # 行业
        ind_name = _get_industry_name(context, stock)
        ind_score = industry_scores.get(ind_name, 0)
        is_top_industry = ind_name in top3_inds

        # ---------- 按风格选因子 ----------
        if style == '大盘':
            # 龙头因子
            stock_factor = 0
            if roe > 10:
                stock_factor += 0.3
            if rev_growth > 10:
                stock_factor += 0.2
            if profit_growth > 10:
                stock_factor += 0.2
            if is_large:
                stock_factor += 0.2
            if mom_20 > 0:
                stock_factor += 0.3
            stock_factor += liq_score * 0.2
        elif style == '小盘':
            # 弹性因子
            stock_factor = 0
            if is_small:
                stock_factor += 0.4
            if rev_5 > 0:
                stock_factor += 0.3  # 5日超跌反弹
            if mom_20 > 0:
                stock_factor += 0.2
            stock_factor += liq_score * 0.3
        else:
            # 均衡风格：连续加权
            bias = (style_score + 2) / 4.0  # -2~2 映射到 0~1
            bias = max(0.2, min(0.8, bias))
            large_factor = 0
            if roe > 10:
                large_factor += 0.3
            if profit_growth > 10:
                large_factor += 0.3
            if is_large:
                large_factor += 0.2
            if mom_20 > 0:
                large_factor += 0.2

            small_factor = 0
            if is_small:
                small_factor += 0.4
            if rev_5 > 0:
                small_factor += 0.3
            stock_factor = bias * large_factor + (1 - bias) * small_factor

        # 综合得分 = 0.6 * 个股因子 + 0.4 * 行业得分
        bonus = 0.15 if is_top_industry else 0
        total_score = 0.6 * stock_factor + 0.4 * ind_score + bonus

        scores[stock] = {
            'score': total_score,
            'industry': ind_name,
            'style': stock_style,
            'mom_20': mom_20,
            'roe': roe,
            'rev_growth': rev_growth,
            'profit_growth': profit_growth,
            'mktcap': mktcap,
            'is_top_industry': is_top_industry,
        }

    # 归一化到 [0, 1]
    if scores:
        max_s = max(s['score'] for s in scores.values())
        if max_s > 0:
            for s in scores:
                scores[s]['score'] = scores[s]['score'] / max_s

    return scores


# ============================================================
# 五、综合排序（TopN + 行业分散 + 风格占比约束）
# ============================================================

def select_top(stock_scores, top_n=20, max_per_industry=3, market_state=None):
    if not stock_scores:
        return {}

    sorted_stocks = sorted(stock_scores.items(),
                           key=lambda x: x[1]['score'], reverse=True)
    style = market_state['style'] if market_state else '均衡'

    picks = {}
    ind_count = {}
    large_count = 0
    small_count = 0
    total_count = 0

    for stock, info in sorted_stocks:
        ind = info.get('industry', '未知')
        if ind_count.get(ind, 0) >= max_per_industry:
            continue

        # 风格占比约束：达到一定数量后，需保证风格股占比 >= 70%
        if total_count >= 5:
            if style == '大盘' and info.get('style') != '大盘':
                if large_count / total_count < 0.7:
                    continue
            elif style == '小盘' and info.get('style') != '小盘':
                if small_count / total_count < 0.7:
                    continue

        picks[stock] = info
        ind_count[ind] = ind_count.get(ind, 0) + 1
        if info.get('style') == '大盘':
            large_count += 1
        elif info.get('style') == '小盘':
            small_count += 1
        total_count += 1

        if len(picks) >= top_n:
            break

    return picks


# ============================================================
# 六、仓位控制
# ============================================================

def calc_total_position(context, market_state):
    f_kelly = calc_portfolio_kelly(context)
    m = update_anti_martin(context)
    cap = {'进攻': 0.9, '中性': 0.7, '防守': 0.4}[market_state['regime']]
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


def calc_stock_kelly(context, stock, date, lookback=60):
    df = get_price(stock, end_date=date, count=lookback, frequency='daily',
                   fields=['close'], skip_paused=True, fq='pre')
    if len(df) < 20:
        p, b = 0.55, 1.5
    else:
        rets = df['close'].pct_change().dropna()
        wins = rets[rets > 0]
        losses = rets[rets < 0]
        p = len(wins) / len(rets)
        avg_win = wins.mean() if len(wins) > 0 else 0
        avg_loss = abs(losses.mean()) if len(losses) > 0 else 1e-6
        b = avg_win / avg_loss if avg_loss > 0 else 1.5
    if b <= 0:
        return 0
    f = max(0, min(1, p - (1 - p) / b))
    return f * context.kelly_k


def build_target_positions(context, picks, total_value, date):
    candidates = []
    for stock, info in picks.items():
        f_i = calc_stock_kelly(context, stock, date)
        max_value_i = min(context.total_capital * f_i, context.total_capital * 0.05)
        if max_value_i >= 5000:
            candidates.append((stock, info['score'], max_value_i, info.get('industry', '未知')))

    candidates.sort(key=lambda x: x[1], reverse=True)
    n = min(context.max_hold_num, len(candidates), int(total_value // 5000))
    candidates = candidates[:n]

    sum_score = sum(c[1] for c in candidates) or 1
    target = {}
    ind_total = {}

    for stock, score, max_value_i, ind in candidates:
        value = min(total_value * score / sum_score, max_value_i)
        # 行业上限 25%
        cap_ind = context.total_capital * context.industry_cap
        if ind_total.get(ind, 0) + value > cap_ind:
            value = max(0, cap_ind - ind_total.get(ind, 0))
        if value >= 5000:
            target[stock] = value
            ind_total[ind] = ind_total.get(ind, 0) + value

    return dict(sorted(target.items(),
                       key=lambda x: picks[x[0]]['score'],
                       reverse=True)[:context.max_hold_num])


# ============================================================
# 七、交易 + 飞书通知
# ============================================================

def trade_and_notify(context):
    current_data = get_current_data()

    current_values = {}
    for stock, pos in context.portfolio.positions.items():
        if pos.total_amount > 0:
            current_values[stock] = pos.value

    target = context.target_values
    buys, sells = [], []
    all_stocks = set(target) | set(current_values)

    for stock in all_stocks:
        tgt = target.get(stock, 0)
        cur = current_values.get(stock, 0)
        name = get_security_info(stock).display_name
        if tgt > 0 and cur == 0:
            buys.append((stock, name, tgt, '新进'))
        elif tgt > 0 and cur > 0 and tgt - cur > max(1000, tgt * 0.2):
            buys.append((stock, name, tgt, '加仓'))
        elif tgt < cur and cur - tgt > max(1000, cur * 0.2):
            sells.append((stock, name, tgt, '减仓' if tgt > 0 else '剔除'))
        elif tgt == 0 and cur > 0:
            sells.append((stock, name, 0, '剔除'))

    # 先卖后买
    for stock, name, tgt, reason in sells:
        if not current_data[stock].paused and current_data[stock].last_price > current_data[stock].low_limit:
            order_target_value(stock, 0)

    for stock, name, tgt, reason in buys:
        if not current_data[stock].paused and current_data[stock].last_price < current_data[stock].high_limit:
            order_target_value(stock, tgt)

    # 记录净值
    context.nav_history.append(context.portfolio.total_value)
    context.nav_history = context.nav_history[-120:]

    # 有买卖才发飞书
    if buys or sells:
        send_to_feishu(context, 'all', {
            'buy': [{
                'code': s, 'name': n,
                'price': current_data[s].last_price,
                'amount': int(tgt / current_data[s].last_price / 100) * 100,
                'hold_amount': context.portfolio.positions[s].total_amount if s in context.portfolio.positions else 0,
                'reason': r
            } for s, n, tgt, r in buys],
            'sale': [{
                'code': s, 'name': n,
                'price': current_data[s].last_price,
                'amount': int((current_values.get(s, 0) - tgt) / current_data[s].last_price / 100) * 100,
                'remain_amount': context.portfolio.positions[s].total_amount if s in context.portfolio.positions else 0,
                'reason': r
            } for s, n, tgt, r in sells],
            'hold': [{
                'code': s, 'name': get_security_info(s).display_name,
                'price': current_data[s].last_price,
                'amount': p.total_amount, 'cost': p.avg_cost
            } for s, p in context.portfolio.positions.items() if p.total_amount > 0]
        })


def send_to_feishu(context, action, stocks):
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

    # 打印待发送内容（便于回测时查看，回测无外网也能看到消息内容）
    log.info(f'飞书消息预览 >>>\n{text}\n<<< 飞书消息预览结束')

    try:
        resp = requests.post(webhook_url,
                             headers={"Content-Type": "application/json"},
                             data=json.dumps(message), timeout=5)
        if resp.status_code != 200:
            log.error(f"飞书发送失败: {resp.text}")
    except Exception as e:
        # 聚宽回测环境禁止外网访问，requests 会抛 ConnectionError / Timeout
        # 这是正常现象，只有在模拟盘/实盘才能成功发送飞书消息
        log.warn(f"飞书发送异常（回测环境无外网属正常）: {str(e)[:80]}")


# ============================================================
# 工具：行业名称缓存（避免重复 API 调用）
# ============================================================

def _get_industry_name(context, stock):
    if stock in context.industry_cache:
        return context.industry_cache[stock]
    try:
        ind = get_industry(stock)
        if not ind or 'sw_l1' not in ind:
            name = '未知'
        else:
            val = ind['sw_l1']
            # 聚宽 get_industry 返回值有两种格式：
            #   旧版：'sw_l1' 直接是字符串（如 '化工'）
            #   新版：'sw_l1' 是 dict（如 {'industry_code': '...', 'industry_name': '化工'}）
            if isinstance(val, dict):
                name = val.get('industry_name', '未知')
            else:
                name = val if val else '未知'
    except Exception:
        name = '未知'
    context.industry_cache[stock] = name
    return name
