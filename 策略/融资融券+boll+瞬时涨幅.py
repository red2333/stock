# 聚宽日频策略：融资融券 + 布林带 + 波动筛选主力股
# 回测数据差，加上基本面筛选看看
# 适用：非VIP账号，日频运行，收盘计算，次日开盘执行

from jqdata import *
import numpy as np
import pandas as pd

def initialize(context):
    # 基础设置
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)
    set_order_cost(OrderCost(
        close_tax=0.001,
        open_commission=0.0003,
        close_commission=0.0003,
        min_commission=5
    ), type='stock')

    # 全局参数
    g.stock_num = 5              # 持仓股票数量
    g.boll_window = 20           # 布林带均线窗口
    g.boll_n = 2.0               # 布林带标准差倍数
    g.fin_ratio_threshold = 0.01   # 融资净买入占成交额比阈值（1%）
    g.sec_ratio_threshold = 0.005  # 融券净卖出占成交额比阈值（0.5%）
    g.amp_threshold = 0.03       # 当日振幅阈值（3%）
    g.vol_ratio_threshold = 1.5  # 成交量比阈值
    g.max_hold_days = 10         # 最大持仓天数

    # 定时任务：收盘后计算指标（非VIP模拟交易收盘后运行，此函数会在收盘后触发）
    run_daily(after_close_calc, time='14:50')
    # 次日开盘执行交易
    run_daily(market_open, time='09:35')


def after_close_calc(context):
    """
    T日收盘前计算选股信号
    使用T日盘中数据 + T-1日融资融券数据
    """
    # 1. 获取融资融券标的池
    try:
        margin_stocks = get_margincash_stocks(context.previous_date)
    except Exception as e:
        log.warn('获取融资标的失败: %s' % e)
        return

    if not margin_stocks:
        log.info('融资标的池为空')
        return

    # 2. 过滤：剔除ST、停牌、次新股、北交所
    current_data = get_current_data()
    stock_list = []
    for stock in margin_stocks:
        if current_data[stock].paused:
            continue
        if current_data[stock].is_st:
            continue
        if 'BJ' in stock:
            continue
        info = get_security_info(stock)
        if info and (context.previous_date - info.start_date).days < 60:
            continue
        stock_list.append(stock)

    if len(stock_list) == 0:
        log.info('过滤后股票池为空')
        return

    # 3. 批量获取融资融券数据（取上一个交易日的数据）
    try:
        mtss_df = get_mtss(
            stock_list,
            start_date=context.previous_date,
            end_date=context.previous_date,
            fields=['sec_code', 'fin_buy_value', 'fin_refund_value',
                    'fin_value', 'sec_sell_value', 'sec_refund_value',
                    'sec_value']
        )
    except Exception as e:
        log.warn('获取融资融券数据失败: %s' % e)
        return

    if mtss_df is None or mtss_df.empty:
        log.info('融资融券数据为空')
        return

    mtss_dict = {}
    for _, row in mtss_df.iterrows():
        code = row['sec_code']
        mtss_dict[code] = {
            'fin_buy': row['fin_buy_value'],
            'fin_refund': row['fin_refund_value'],
            'fin_value': row['fin_value'],
            'sec_sell': row['sec_sell_value'],
            'sec_refund': row['sec_refund_value'],
            'sec_value': row['sec_value'],
        }

    # 4. 获取行情数据
    price_df = get_price(
        stock_list,
        end_date=context.previous_date,
        count=g.boll_window + 5,
        frequency='daily',
        fields=['close', 'high', 'low', 'volume', 'money'],
        panel=False
    )

    if price_df is None or price_df.empty:
        log.info('行情数据为空')
        return

    # 5. 逐只股票计算信号
    candidates = []
    for stock in stock_list:
        stock_data = price_df[price_df['code'] == stock]
        if len(stock_data) < g.boll_window:
            continue

        closes = stock_data['close'].values
        highs = stock_data['high'].values
        lows = stock_data['low'].values
        volumes = stock_data['volume'].values
        moneys = stock_data['money'].values

        # ---- 布林带计算 ----
        ma20 = closes[-g.boll_window:].mean()
        std20 = closes[-g.boll_window:].std()
        upper = ma20 + g.boll_n * std20
        mid = ma20
        current_close = closes[-1]

        boll_breakout = current_close > upper
        boll_above_mid = current_close > mid and current_close > (ma20 * 0.98)

        if not (boll_breakout or boll_above_mid):
            continue

        # ---- 波动确认 ----
        current_amp = (highs[-1] - lows[-1]) / closes[-2] if len(closes) >= 2 else 0
        if current_amp < g.amp_threshold:
            continue

        if len(volumes) >= 6:
            avg_vol_5 = volumes[-6:-1].mean()
            vol_ratio = volumes[-1] / avg_vol_5 if avg_vol_5 > 0 else 0
        else:
            vol_ratio = 0
        if vol_ratio < g.vol_ratio_threshold:
            continue

        # ---- 融资融券情绪 ----
        mtss = mtss_dict.get(stock, None)
        if mtss is None:
            continue

        current_money = moneys[-1] if len(moneys) > 0 else 1

        fin_net_buy = mtss['fin_buy'] - mtss['fin_refund']
        sec_net_sell = mtss['sec_sell'] - mtss['sec_refund']

        fin_net_ratio = fin_net_buy / current_money if current_money > 0 else 0
        sec_net_ratio = sec_net_sell / current_money if current_money > 0 else 0

        fin_active = fin_net_ratio >= g.fin_ratio_threshold
        sec_quiet = sec_net_ratio <= g.sec_ratio_threshold

        if not (fin_active and sec_quiet):
            continue

        # ---- 综合评分 ----
        boll_score = (current_close - mid) / std20 if std20 > 0 else 0
        fin_score = min(max(fin_net_ratio, 0) / 0.05, 1.0)
        vol_score = min(vol_ratio / 3.0, 1.0)
        amp_score = min(current_amp / 0.06, 1.0)

        total_score = boll_score * 0.35 + fin_score * 0.30 + vol_score * 0.20 + amp_score * 0.15

        candidates.append({
            'code': stock,
            'score': total_score,
            'close': current_close,
            'upper': upper,
            'mid': mid,
            'boll_breakout': boll_breakout,
            'fin_net_ratio': fin_net_ratio,
            'sec_net_ratio': sec_net_ratio,
            'vol_ratio': vol_ratio,
            'amp': current_amp
        })

    # 6. 按评分排序
    candidates.sort(key=lambda x: x['score'], reverse=True)
    g.target_stocks = [c['code'] for c in candidates[:g.stock_num]]

    log.info('=== T日选股结果 ===')
    log.info('候选股数量: %d, 目标持仓: %d' % (len(candidates), len(g.target_stocks)))
    for c in candidates[:g.stock_num]:
        log.info('%s | 评分:%.3f | 收盘:%.2f | 布林上轨:%.2f | 融资净买入占比:%.4f | 融券净卖出占比:%.4f | 量比:%.2f | 振幅:%.2f%%'
                 % (c['code'], c['score'], c['close'], c['upper'],
                    c['fin_net_ratio'], c['sec_net_ratio'],
                    c['vol_ratio'], c['amp'] * 100))
        
def market_open(context):
    """
    次日开盘执行交易
    检查布林带未破中轨继续持有，否则卖出
    """
    g.target_stocks = getattr(g, 'target_stocks', [])
    if not g.target_stocks:
        return

    current_data = get_current_data()

    # 1. 卖出不在目标列表中的持仓
    for stock in list(context.portfolio.positions.keys()):
        if stock not in g.target_stocks:
            order_target(stock, 0)
            log.info('卖出 %s' % stock)

    # 2. 买入目标股票
    # 计算可用资金，等权分配
    position_count = len([s for s in context.portfolio.positions if context.portfolio.positions[s].total_amount > 0])
    target_count = len(g.target_stocks)

    # 先卖出超出目标的持仓
    if position_count > target_count:
        # 按评分排序，卖出评分最低的
        hold_stocks = [s for s in context.portfolio.positions
                       if context.portfolio.positions[s].total_amount > 0]
        # 保留在目标列表中的，卖出不在的
        for stock in hold_stocks:
            if stock not in g.target_stocks:
                order_target(stock, 0)

    # 重新计算可用资金
    current_positions = [s for s in context.portfolio.positions
                         if context.portfolio.positions[s].total_amount > 0]
    new_buy_count = len(g.target_stocks) - len(current_positions)
    if new_buy_count <= 0:
        return

    cash_per_stock = context.portfolio.available_cash / new_buy_count

    for stock in g.target_stocks:
        if stock in context.portfolio.positions and context.portfolio.positions[stock].total_amount > 0:
            continue
        if current_data[stock].paused:
            continue
        # 涨停不买
        if current_data[stock].last_price >= current_data[stock].high_limit:
            continue
        order_value(stock, cash_per_stock)
        log.info('买入 %s, 金额: %.0f' % (stock, cash_per_stock))


def handle_data(context, data):
    """日频策略，主要用于持仓风控"""
    for stock in list(context.portfolio.positions.keys()):
        pos = context.portfolio.positions[stock]
        if pos.total_amount == 0:
            continue

        # 获取布林带中轨（简化判断：用20日均线近似）
        try:
            hist = attribute_history(stock, g.boll_window, '1d', ['close'])
            if hist is None or len(hist) < g.boll_window:
                continue
            ma20 = hist['close'].mean()
            current_price = data[stock].close

            # 跌破中轨卖出
            if current_price < ma20 * 0.97:
                order_target(stock, 0)
                log.info('风控卖出 %s：跌破布林中轨' % stock)
                continue

            # 止损：亏损超过8%
            cost = pos.avg_cost
            if cost > 0 and (current_price - cost) / cost < -0.08:
                order_target(stock, 0)
                log.info('止损卖出 %s：亏损超过8%%' % stock)
                continue

            # 止盈：盈利超过15%
            if cost > 0 and (current_price - cost) / cost > 0.15:
                order_target(stock, 0)
                log.info('止盈卖出 %s：盈利超过15%%' % stock)
                continue

        except Exception as e:
            log.warn('风控检查 %s 失败: %s' % (stock, e))