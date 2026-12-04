# -*- coding: utf-8 -*-
"""
红利质量 + 动量多因子选股策略
基准：000015.XSHG（红利指数）
调仓频率：每月1号
核心逻辑：高股息底仓 + 动量增强 + 多层风控 + 现金管理
"""

import json
import requests
import numpy as np
import pandas as pd
from jqdata import *

# ==================== 初始化 ====================
def initialize(context):
    # ---- 交易参数 ----
    set_benchmark('000015.XSHG')
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)
    log.set_level('order', 'error')  # 只保留error级别日志

    # 滑点：股票0.02，基金0
    set_slippage(FixedSlippage(0.02), type='stock')
    set_slippage(FixedSlippage(0), type='fund')

    # 交易成本：股票佣金万3，印花税万0.5（卖出），最低佣金5元
    set_order_cost(OrderCost(
        open_commission=0.0003,
        close_commission=0.0003,
        close_tax=0.0005,
        min_commission=5
    ), type='stock')

    # ETF免佣金税费
    set_order_cost(OrderCost(
        open_commission=0, close_commission=0,
        close_tax=0, min_commission=0
    ), type='fund')

    # ---- 全局参数 ----
    g.momentum_days = 50
    g.volatility_days = 60
    g.dividend_weight = 0.85
    g.momentum_weight = 0.15
    g.target_stock_num = 8
    g.max_stock_num = 10
    g.min_dividend_ratio = 0.03  # 股息率 > 3%

    # 止损模式：1=个股固定止损，2=大盘趋势止损，3=联合
    g.stoploss_mode = 3
    g.stock_stoploss_pct = 0.15   # 个股浮亏15%清仓
    g.market_stoploss_pct = 0.05  # 上证指数成分股平均跌幅≥5%

    # 风险系数
    g.risk_coef = 1.0
    g.risk_off = False            # 是否处于避险模式
    g.high_watermark = 1.0        # 组合高水位线
    g.drawdown_threshold = 0.20   # 组合回撤≥20%触发减半
    g.drawdown_recover = 0.12     # 回撤缩小至12%以内解除避险
    g.risk_off_days = 0           # 避险已持续交易日数
    g.risk_off_max_days = 60      # 避险最长60个交易日

    # 现金标的
    g.cash_etf = '511880.XSHG'

    # 状态记录
    g.limit_up_stocks = {}        # 昨日涨停股 {code: 日期}
    g.core_weight = 0.25          # 核心标的权重（前2只）
    g.satellite_exposure = 0.85   # 卫星仓总暴露

    # 飞书通知
    g.feishu_webhook = 'https://open.feishu.cn/open-apis/bot/v2/hook/f6380c78-7d5d-4cef-8c69-fa720ba79f33'
    g.today_buy = []              # 当日买入记录
    g.today_sell = []             # 当日卖出记录

    # ---- 定时任务 ----
    run_daily(prepare_stock_list, '09:00')
    run_monthly(get_stock_list, 1, '09:01')
    run_monthly(sell_cash_etf, 1, '09:31')
    run_monthly(my_trade, 1, '10:20')
    run_daily(check_limit_up, '10:00')
    run_daily(check_portfolio_drawdown, '14:40')
    run_daily(stoploss_stocks, '14:50')
    run_daily(park_idle_cash, '14:55')
    run_daily(send_daily_feishu, '9:15')

    # 模拟盘持久化（回测不保存）
    if not context.run_params.type == 'backtest':
        load_risk_state(context)


# ==================== 状态持久化 ====================
RISK_STATE_FILE = 'risk_state.json'

def save_risk_state(context):
    """保存风控状态到json（仅模拟盘）"""
    state = {
        'high_watermark': g.high_watermark,
        'risk_off': g.risk_off,
        'risk_off_days': g.risk_off_days,
        'risk_coef': g.risk_coef
    }
    try:
        with open(RISK_STATE_FILE, 'w') as f:
            json.dump(state, f)
    except Exception:
        pass

def load_risk_state(context):
    """从json恢复风控状态（仅模拟盘）"""
    try:
        with open(RISK_STATE_FILE, 'r') as f:
            state = json.load(f)
        g.high_watermark = state.get('high_watermark', 1.0)
        g.risk_off = state.get('risk_off', False)
        g.risk_off_days = state.get('risk_off_days', 0)
        g.risk_coef = state.get('risk_coef', 1.0)
    except Exception:
        pass


# ==================== 盘前：记录昨日涨停股 ====================
def prepare_stock_list(context):
    """每日09:00，记录昨日涨停的持仓股"""
    g.limit_up_stocks = {}
    positions = context.portfolio.positions
    if not positions:
        return

    current_data = get_current_data()
    for code in positions:
        if positions[code].total_amount <= 0:
            continue
        # 获取昨日收盘价和昨日涨停价
        hist = attribute_history(code, 2, '1d', ['close', 'high_limit'], skip_paused=True)
        if len(hist) < 2:
            continue
        prev_close = hist['close'][-1]
        prev_high_limit = hist['high_limit'][-1]
        # 判断昨日是否涨停（收盘价等于涨停价）
        if abs(prev_close - prev_high_limit) < 0.001:
            g.limit_up_stocks[code] = prev_close


# ==================== 选股核心 ====================
def get_stock_list(context):
    """每月1号09:01执行选股，生成目标股票池"""
    log.info('====== 开始选股 ======')

    # Step1: 基础股票池过滤  ← 传入 context
    stock_list = _get_base_stock_pool(context)
    log.info('基础池股票数：%d' % len(stock_list))
    if not stock_list:
        g.target_stocks = []
        return

    # Step2: 财务指标过滤（质量排雷）
    stock_list = _filter_by_fundamentals(stock_list)
    log.info('财务过滤后股票数：%d' % len(stock_list))
    if not stock_list:
        g.target_stocks = []
        return

    # Step3: 计算股息率（有分红的股票）  ← 传入 context
    dividend_data = _get_dividend_ratio(context, stock_list)
    if not dividend_data:
        g.target_stocks = []
        return
    stock_list = list(dividend_data.keys())
    log.info('有分红股票数：%d' % len(stock_list))

    # Step4: 计算动量、波动率因子
    factor_df = _calc_factors(stock_list)

    # Step5: 风格判断
    style_switch, market_exposure = _check_style_switch(context)
    if style_switch:
        log.info('【风格切换】红利弱势，启用质量+低波动动量模型')
        target_stocks = _select_quality_momentum(factor_df)
        g.risk_coef = market_exposure
    else:
        log.info('【正常模式】红利+动量综合打分')
        target_stocks = _select_dividend_momentum(factor_df, dividend_data)
        g.risk_coef = market_exposure

    # Step7: 权重分配
    g.target_stocks = target_stocks
    g.target_weights = _get_core_satellite_weights(target_stocks)
    log.info('目标股票池：%s' % str(target_stocks))
    log.info('目标权重：%s' % str(g.target_weights))


def _get_base_stock_pool(context):
    """基础股票池过滤"""
    # 获取全部A股
    all_stocks = list(get_all_securities(types=['stock']).index)

    current_data = get_current_data()
    result = []
    for code in all_stocks:
        # 剔除科创板68、创业板30、北交所4/8开头
        if code.startswith(('688', '689', '300', '301', '830', '831',
                            '832', '833', '834', '835', '836', '837',
                            '838', '839', '870', '871', '872', '873')):
            continue
        # 只保留沪深主板
        if not (code.startswith('60') or code.startswith('00')):
            continue
        # 剔除ST
        if current_data[code].is_st:
            continue
        # 剔除停牌
        if current_data[code].paused:
            continue
        # 剔除上市不足250天
        start_date = get_security_info(code).start_date
        if (context.current_dt.date() - start_date).days < 250:
            continue
        result.append(code)

    # 市值过滤（0~10000亿）
    if result:
        q = query(valuation.code, valuation.market_cap).filter(
            valuation.code.in_(result),
            valuation.market_cap >= 0,
            valuation.market_cap <= 10000
        )
        df = get_fundamentals(q)
        result = list(df['code'])

    return result


def _filter_by_fundamentals(stock_list):
    """财务指标过滤：PE、ROE、营收增速、净利润增速"""
    q = query(
        valuation.code,
        valuation.pe_ratio,
        indicator.inc_return,          # 扣非ROE
        indicator.inc_total_revenue_year_on_year,  # 营收同比
        indicator.inc_net_profit_year_on_year       # 净利润同比
    ).filter(
        valuation.code.in_(stock_list),
        valuation.pe_ratio >= 5,
        valuation.pe_ratio <= 200,
        indicator.inc_return >= 5,
        indicator.inc_return <= 100,
        indicator.inc_total_revenue_year_on_year >= 5,
        indicator.inc_total_revenue_year_on_year <= 100,
        indicator.inc_net_profit_year_on_year >= 10,
        indicator.inc_net_profit_year_on_year <= 100
    )
    df = get_fundamentals(q)
    if df is None or df.empty:
        return []
    return list(df['code'])


def _get_dividend_ratio(context, stock_list):
    """批量查询过去一年现金分红，计算股息率"""
    end_date = context.current_dt.date()
    start_date = end_date - datetime.timedelta(days=365)

    # 分批查询，避免单次超过4000行限制
    dividend_map = {}
    batch_size = 3000
    for i in range(0, len(stock_list), batch_size):
        batch = stock_list[i:i + batch_size]
        try:
            q = query(
                finance.STK_XR_XD.code,
                finance.STK_XR_XD.bonus_ratio_rmb,
                finance.STK_XR_XD.report_date
            ).filter(
                finance.STK_XR_XD.code.in_(batch),
                finance.STK_XR_XD.report_date >= start_date,
                finance.STK_XR_XD.report_date <= end_date,
                finance.STK_XR_XD.bonus_ratio_rmb > 0
            )
            df = finance.run_query(q)
            if df is not None and not df.empty:
                for _, row in df.iterrows():
                    code = row['code']
                    dividend_map[code] = dividend_map.get(code, 0) + row['bonus_ratio_rmb']
        except Exception as e:
            log.error('分红查询异常: %s' % str(e))
            continue

    # 计算股息率 = 过去一年现金分红总额 / 总市值
    if not dividend_map:
        return {}

    codes = list(dividend_map.keys())
    q = query(valuation.code, valuation.market_cap).filter(valuation.code.in_(codes))
    cap_df = get_fundamentals(q)
    cap_map = {}
    if cap_df is not None and not cap_df.empty:
        for _, row in cap_df.iterrows():
            cap_map[row['code']] = row['market_cap']

    result = {}
    for code, div in dividend_map.items():
        cap = cap_map.get(code, 0)
        if cap > 0:
            result[code] = div / (cap * 10)
    return result


def _calc_factors(stock_list):
    """计算动量、波动率因子"""
    factor_data = []
    for code in stock_list:
        try:
            # 动量：过去50日收益率
            prices = attribute_history(code, g.momentum_days + 1, '1d',
                                       ['close'], skip_paused=True)
            if len(prices) < g.momentum_days + 1:
                continue
            close_now = prices['close'][-1]
            close_prev = prices['close'][0]
            momentum = (close_now / close_prev - 1) if close_prev > 0 else 0

            # 波动率：过去60日收益率标准差
            vol_prices = attribute_history(code, g.volatility_days + 1, '1d',
                                           ['close'], skip_paused=True)
            if len(vol_prices) < g.volatility_days + 1:
                continue
            returns = vol_prices['close'].pct_change().dropna()
            volatility = returns.std() * np.sqrt(252)

            factor_data.append({
                'code': code,
                'momentum': momentum,
                'volatility': volatility
            })
        except Exception:
            continue

    df = pd.DataFrame(factor_data)
    if df.empty:
        return df
    # 转为百分比排名
    df['momentum_rank'] = df['momentum'].rank(pct=True)
    df['volatility_rank'] = df['volatility'].rank(pct=True, ascending=True)  # 波动率越低越好
    return df


def _check_style_switch(context):
    """风格判断：红利指数回撤>3% 且 市场正动量广度≥40% → 切换"""
    # 红利指数（000015）短期回撤
    red_prices = attribute_history('000015.XSHG', 20, '1d', ['close'], skip_paused=True)
    if len(red_prices) < 20:
        return False, 1.0

    red_high = red_prices['close'].max()
    red_now = red_prices['close'][-1]
    red_drawdown = (red_high - red_now) / red_high if red_high > 0 else 0

    # 市场正动量广度：全市场50日收益为正的股票比例
    all_stocks = list(get_all_securities(types=['stock']).index)
    sample = all_stocks[:1000] if len(all_stocks) > 1000 else all_stocks
    positive_count = 0
    total_count = 0
    for code in sample:
        try:
            h = attribute_history(code, g.momentum_days + 1, '1d',
                                  ['close'], skip_paused=True)
            if len(h) >= g.momentum_days + 1:
                total_count += 1
                if h['close'][-1] > h['close'][0]:
                    positive_count += 1
        except Exception:
            continue

    breadth = positive_count / total_count if total_count > 0 else 0

    # 市场暴露控制：红利指数是否低于120日均线
    ma120 = attribute_history('000015.XSHG', 120, '1d', ['close'], skip_paused=True)
    exposure = 1.0
    if len(ma120) >= 120:
        ma120_val = ma120['close'].mean()
        if red_now < ma120_val:
            exposure = 0.7  # 低于120日均线，降低仓位

    style_switch = (red_drawdown > 0.03) and (breadth >= 0.40)
    return style_switch, exposure


def _select_quality_momentum(factor_df):
    """风格切换：质量+低波动动量模型，70%动量+30%低波动"""
    if factor_df.empty:
        return []
    factor_df = factor_df.copy()
    factor_df['score'] = (0.70 * factor_df['momentum_rank'] +
                          0.30 * factor_df['volatility_rank'])
    factor_df = factor_df.sort_values('score', ascending=False)
    return list(factor_df['code'].head(g.max_stock_num))


def _select_dividend_momentum(factor_df, dividend_data):
    """正常模式：0.85*股息率排名 + 0.15*动量排名"""
    if factor_df.empty:
        return []

    # 合并股息率
    factor_df = factor_df.copy()
    factor_df['dividend_ratio'] = factor_df['code'].map(dividend_data)
    factor_df = factor_df.dropna(subset=['dividend_ratio'])

    # 二次过滤：股息率 > 3%
    factor_df = factor_df[factor_df['dividend_ratio'] > g.min_dividend_ratio]
    if factor_df.empty:
        return []

    # 百分比排名
    factor_df['div_rank'] = factor_df['dividend_ratio'].rank(pct=True)

    # 综合得分
    factor_df['score'] = (g.dividend_weight * factor_df['div_rank'] +
                          g.momentum_weight * factor_df['momentum_rank'])
    factor_df = factor_df.sort_values('score', ascending=False)

    n = g.max_stock_num if g.risk_coef < 1.0 else g.target_stock_num
    return list(factor_df['code'].head(n))


def _get_core_satellite_weights(target_stocks):
    """核心-卫星权重分配：前2只核心，其余卫星等权"""
    if not target_stocks:
        return {}

    total_exposure = g.satellite_exposure * g.risk_coef
    weights = {}
    n = len(target_stocks)

    if n <= 2:
        for code in target_stocks:
            weights[code] = total_exposure / n
    else:
        core_num = 2
        core_total = g.core_weight * total_exposure * 2  # 前2只各占核心权重
        per_core = g.core_weight * total_exposure
        remaining = total_exposure - per_core * core_num
        per_satellite = remaining / (n - core_num) if (n - core_num) > 0 else 0

        for i, code in enumerate(target_stocks):
            if i < core_num:
                weights[code] = per_core
            else:
                weights[code] = per_satellite

    return weights


# ==================== 交易执行 ====================
def sell_cash_etf(context):
    """每月调仓日开盘，卖出银华日利释放现金"""
    position = context.portfolio.positions.get(g.cash_etf)
    if position and position.total_amount > 0:
        order_target_value(g.cash_etf, 0)
        log.info('已卖出银华日利，释放现金')


def my_trade(context):
    """每月10:20执行买卖调仓"""
    if not hasattr(g, 'target_stocks') or not g.target_stocks:
        log.info('无目标股票，跳过调仓')
        return

    current_data = get_current_data()

    # ---- 1. 卖出：不在目标列表且未涨停 ----
    for code in list(context.portfolio.positions.keys()):
        pos = context.portfolio.positions[code]
        if pos.total_amount <= 0:
            continue
        if code == g.cash_etf:
            continue
        if code not in g.target_stocks:
            # 昨日涨停股如果继续涨停，不卖出
            if code in g.limit_up_stocks:
                if current_data[code].last_price >= current_data[code].high_limit:
                    log.info('%s 继续涨停，保留持仓' % code)
                    continue
            amount = pos.total_amount
            price = current_data[code].last_price
            order_target_value(code, 0)
            log.info('卖出 %s' % code)
            g.today_sell.append({
                'name': get_security_info(code).display_name,
                'code': code,
                'price': price,
                'amount': amount,
                'reason': '调出股票池'
            })

    # ---- 2. 买入再平衡 ----
    total_value = context.portfolio.total_value
    for code in g.target_stocks:
        if code == g.cash_etf:
            continue
        weight = g.target_weights.get(code, 0)
        target_value = total_value * weight
        _safe_order_target_value(context, code, target_value)


def _safe_order_target_value(context, code, target_value):
    """辅助下单：过滤买不足1手、现金不足的委托"""
    current_data = get_current_data()
    if current_data[code].paused:
        return

    price = current_data[code].last_price
    if price <= 0:
        return

    # 计算可买手数
    lot_value = price * 100
    if lot_value > target_value:
        # 目标金额买不足1手，但如果是持仓卖出则允许
        pos = context.portfolio.positions.get(code)
        if not pos or pos.total_amount <= 0:
            return

    # 检查现金
    available_cash = context.portfolio.available_cash
    pos = context.portfolio.positions.get(code)
    current_val = pos.value if pos else 0
    current_amount = pos.total_amount if pos else 0
    need_cash = target_value - current_val

    if need_cash > 0 and need_cash > available_cash * 0.98:
        # 现金不足，按可用现金调整
        target_value = current_val + available_cash * 0.95

    # 预计成交股数（取整到手）
    est_amount = int(max(target_value - current_val, 0) / price / 100) * 100
    if est_amount > 0:
        g.today_buy.append({
            'name': get_security_info(code).display_name,
            'code': code,
            'price': price,
            'amount': est_amount,
            'hold_amount': current_amount + est_amount,
            'reason': '调仓买入'
        })

    order_target_value(code, target_value)


# ==================== 每日风控 ====================
def check_limit_up(context):
    """每日10:00检查昨日涨停持仓股"""
    current_data = get_current_data()

    for code in list(g.limit_up_stocks.keys()):
        pos = context.portfolio.positions.get(code)
        if not pos or pos.total_amount <= 0:
            g.limit_up_stocks.pop(code, None)
            continue

        price = current_data[code].last_price
        high_limit = current_data[code].high_limit

        if price < high_limit:
            # 打开涨停，清仓
            amount = pos.total_amount
            order_target_value(code, 0)
            log.info('%s 打开涨停，清仓止盈' % code)
            g.today_sell.append({
                'name': get_security_info(code).display_name,
                'code': code,
                'price': price,
                'amount': amount,
                'reason': '打开涨停止盈'
            })
            g.limit_up_stocks.pop(code, None)
        # 继续涨停则保留


def stoploss_stocks(context):
    """每日14:50 个股止损 + 大盘趋势止损"""
    current_data = get_current_data()

    # ---- 大盘趋势止损（模式2/3） ----
    if g.stoploss_mode in (2, 3):
        sh_stocks = get_index_stocks('000001.XSHG')
        if sh_stocks:
            total_change = 0
            valid_count = 0
            for code in sh_stocks[:500]:  # 抽样加速
                try:
                    h = attribute_history(code, 2, '1d', ['close'], skip_paused=True)
                    if len(h) >= 2 and h['close'][0] > 0:
                        change = h['close'][-1] / h['close'][0] - 1
                        total_change += change
                        valid_count += 1
                except Exception:
                    continue
            avg_change = total_change / valid_count if valid_count > 0 else 0

            if avg_change <= -g.market_stoploss_pct:
                log.info('【大盘止损】上证成分股平均跌幅 %.2f%%，清仓所有股票' % (avg_change * 100))
                for code in list(context.portfolio.positions.keys()):
                    if code != g.cash_etf:
                        pos = context.portfolio.positions[code]
                        if pos.total_amount > 0:
                            g.today_sell.append({
                                'name': get_security_info(code).display_name,
                                'code': code,
                                'price': current_data[code].last_price,
                                'amount': pos.total_amount,
                                'reason': '大盘止损清仓'
                            })
                            order_target_value(code, 0)
                return

    # ---- 个股固定止损（模式1/3） ----
    if g.stoploss_mode in (1, 3):
        for code in list(context.portfolio.positions.keys()):
            if code == g.cash_etf:
                continue
            pos = context.portfolio.positions[code]
            if pos.total_amount <= 0 or pos.avg_cost <= 0:
                continue
            current_price = current_data[code].last_price
            if current_price / pos.avg_cost - 1 <= -g.stock_stoploss_pct:
                amount = pos.total_amount
                order_target_value(code, 0)
                log.info('%s 触发个股止损（浮亏%.1f%%），清仓' %
                         (code, (1 - current_price / pos.avg_cost) * 100))
                g.today_sell.append({
                    'name': get_security_info(code).display_name,
                    'code': code,
                    'price': current_price,
                    'amount': amount,
                    'reason': '个股止损(浮亏%.1f%%)' % ((1 - current_price / pos.avg_cost) * 100)
                })


def check_portfolio_drawdown(context):
    """每日14:40 组合整体回撤风控"""
    total_value = context.portfolio.total_value

    # 更新高水位线
    if total_value > g.high_watermark:
        g.high_watermark = total_value

    drawdown = (g.high_watermark - total_value) / g.high_watermark if g.high_watermark > 0 else 0

    if not g.risk_off:
        # 检查是否触发避险
        if drawdown >= g.drawdown_threshold:
            g.risk_off = True
            g.risk_coef = 0.5
            g.risk_off_days = 0
            log.info('【风控触发】组合回撤%.1f%%，股票仓位减半' % (drawdown * 100))
            _reduce_positions_by_half(context)
    else:
        # 避险中，检查解除条件
        g.risk_off_days += 1

        red_prices = attribute_history('000015.XSHG', 120, '1d', ['close'], skip_paused=True)
        above_ma120 = False
        if len(red_prices) >= 120:
            ma120 = red_prices['close'].mean()
            above_ma120 = red_prices['close'][-1] > ma120

        # 条件①：回撤缩小至12%以内
        condition1 = drawdown <= g.drawdown_recover
        # 条件②：避险满60个交易日 且 红利指数站回120日均线
        condition2 = (g.risk_off_days >= g.risk_off_max_days) and above_ma120

        if condition1 or condition2:
            g.risk_off = False
            g.risk_coef = 1.0
            g.risk_off_days = 0
            log.info('【风控解除】条件%s' % ('1(回撤收窄)' if condition1 else '2(时间+均线)'))

    # 持久化
    if not context.run_params.type == 'backtest':
        save_risk_state(context)


def _reduce_positions_by_half(context):
    """将股票仓位减半（按股数控制，规避不足1手的委托报错）"""
    current_data = get_current_data()
    for code in list(context.portfolio.positions.keys()):
        if code == g.cash_etf:
            continue
        pos = context.portfolio.positions[code]
        if pos.total_amount <= 0:
            continue

        current_amount = pos.total_amount
        # 目标股数：减半后向下取整到100股的整数倍
        target_amount = (current_amount // 200) * 100

        # 减半后不足1手（目标为0），跳过，避免"应当一次性平仓"报错
        if target_amount == 0:
            log.info('%s 持仓 %d 股，减半后不足1手，跳过减半' % (code, current_amount))
            continue

        # 目标与当前相同（理论上不会发生，保险判断）
        if target_amount >= current_amount:
            continue

        order_target(code, target_amount)
        log.info('%s 减半：%d -> %d 股' % (code, current_amount, target_amount))


# ==================== 现金管理 ====================
def park_idle_cash(context):
    """每日14:55 闲置现金买入银华日利"""
    cash = context.portfolio.available_cash
    # 保留少量备用金（约1万元或1%）
    reserve = max(10000, context.portfolio.total_value * 0.01)
    buy_cash = cash - reserve

    if buy_cash <= 0:
        return

    current_data = get_current_data()
    if g.cash_etf in current_data and current_data[g.cash_etf].paused:
        return

    price = current_data[g.cash_etf].last_price
    if price <= 0:
        return

    # 银华日利每手100份
    lots = int(buy_cash / (price * 100))
    if lots > 0:
        order(g.cash_etf, lots * 100)
        log.info('闲置现金买入银华日利 %d 份' % (lots * 100))


# ==================== 飞书通知 ====================
def send_daily_feishu(context):
    """每日15:05发送当日交易汇总+持仓"""
    stocks = {}

    if g.today_buy:
        stocks['buy'] = g.today_buy
    if g.today_sell:
        stocks['sale'] = g.today_sell

    # 持仓列表（含现金ETF）
    hold_list = []
    for code, pos in context.portfolio.positions.items():
        if pos.total_amount <= 0:
            continue
        current_data = get_current_data()
        hold_list.append({
            'name': get_security_info(code).display_name,
            'code': code,
            'price': current_data[code].last_price,
            'amount': pos.total_amount,
            'cost': pos.avg_cost
        })
    if hold_list:
        stocks['hold'] = hold_list

    send_to_feishu(context, 'daily_summary', stocks)

    # 清空当日记录
    g.today_buy = []
    g.today_sell = []


def send_to_feishu(context, action, stocks):
    """参考 shortStock.py 的飞书发送逻辑"""
    webhook_url = g.feishu_webhook

    def fmt_buy(lst):
        return "\n".join(["【买入】"] + [
            f"  {s['name']}({s['code']}) 价:{s['price']:.2f} 买:{s['amount']}股 "
            f"持仓:{s['hold_amount']}股 理由:{s['reason']}" for s in lst])

    def fmt_sale(lst):
        return "\n".join(["【卖出】"] + [
            f"  {s['name']}({s['code']}) 价:{s['price']:.2f} 卖:{s['amount']}股 "
            f"理由:{s['reason']}" for s in lst])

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

    # 附加组合概况
    total_value = context.portfolio.total_value
    cash = context.portfolio.available_cash
    drawdown = (g.high_watermark - total_value) / g.high_watermark if g.high_watermark > 0 else 0
    summary = (f"总市值:{total_value:.0f} 现金:{cash:.0f} "
               f"回撤:{drawdown:.2%} 风控:{'避险中' if g.risk_off else '正常'}")

    text = f"{context.current_dt.strftime('%Y-%m-%d %H:%M')}\n{summary}\n\n{text}"
    message = {"msg_type": "text", "content": {"text": text}}

    log.info(f'飞书消息预览 >>>\n{text}\n<<< 飞书消息预览结束')

    try:
        resp = requests.post(webhook_url, headers={"Content-Type": "application/json"},
                             data=json.dumps(message), timeout=5)
        if resp.status_code != 200:
            log.error(f"飞书发送失败: {resp.text}")
    except Exception as e:
        log.warn(f"飞书发送异常（回测无外网属正常）: {str(e)[:80]}")