"""
长线策略 longStock
- 持仓周期 3-12 个月
- 季度首日调仓，月末风控
- 持仓 10-20 只，单票上限 8%
- 三策略融合：红利 50% + 低估值 30% + 大小盘轮动 20%
- 沪深各占 50%
- 目标：保本增值
"""

import numpy as np
import pandas as pd
import requests
import json
from jqdata import *
from jqdata import finance
from jqlib.technical_analysis import *


# ============================================================
# 初始化
# ============================================================
def initialize(context):
    set_benchmark('000300.XSHG')  # 沪深300基准
    set_option('use_real_price', True)
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.001,
        open_commission=0.0003, close_commission=0.0003,
        min_commission=5
    ), type='stock')
    set_slippage(FixedSlippage(0.002))

    # 资金与持仓
    context.total_capital = 100000
    context.max_hold_num = 16           # 持仓 10-20 只
    context.single_cap = 0.08           # 单票仓位上限 8%

    # 策略权重
    context.w_dividend = 0.50           # 红利因子权重
    context.w_valuation = 0.30          # 估值因子权重
    context.w_rotation = 0.20           # 轮动因子权重

    # 筛选门槛
    context.min_div_yield = 0.03        # 股息率 TTM ≥ 3%
    context.min_continuous_div_years = 3  # 连续分红 ≥ 3 年（5年过严，放宽到3年）
    context.max_pe_ratio = 50           # PE 上限
    context.max_pb_ratio = 6            # PB 上限
    context.max_pe_percentile = 0.50    # PE 分位 ≤ 50%（实际过滤放宽到70%）
    context.max_pb_percentile = 0.50    # PB 分位 ≤ 50%
    context.min_roe = 8.0               # ROE ≥ 8%（百分比，10%过严放宽）
    context.max_debt_ratio = 0.60       # 资产负债率 ≤ 60%

    # 风控
    context.max_drawdown = 0.10         # 最大回撤 10%
    context.eval_sell_pe = 50           # PE > 50 触发估值止盈
    context.max_industry_concentration = 0.25  # 单行业 ≤ 25%
    context.cooling_until = None        # 冷却期截止日

    # 调度：每月首日调仓（季度判断）+ 月末风控
    run_monthly(rebalance, 1, time='before_open')
    run_monthly(risk_check, -1, time='before_open')

    # 飞书
    context.feishu_webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/f6380c78-7d5d-4cef-8c69-fa720ba79f33"

    # 缓存
    context.industry_cache = {}
    context.target_values = {}
    context.nav_history = []
    context.last_rebalance_date = None
    context.dividend_cache = pd.DataFrame(
        columns=['code', 'ex_date', 'cash_per_share'])


# ============================================================
# 季度调仓主流程
# ============================================================
def rebalance(context):
    """每月首日触发，仅在季度首月（1/4/7/10）执行调仓"""
    month = context.current_dt.month
    if month not in [1, 4, 7, 10]:
        return

    if context.cooling_until and context.current_dt.date() <= context.cooling_until:
        log.info(f'冷却期至 {context.cooling_until}，跳过本次调仓')
        return

    # 交易在当天，但选股一律用"上一交易日"数据，避免 before_open 取不到当天数据/未来函数
    trade_date = context.current_dt.date()
    date = context.previous_date
    log.info(f'===== 季度调仓开始 交易日{trade_date} 数据日{date} =====')

    # 1. 股票池构建
    universe = build_universe(context, date)
    log.info(f'[1] 股票池: {len(universe)}')
    if len(universe) < 6:
        log.warn('股票池不足6只，跳过调仓')
        return

    # 2. 大小盘轮动
    style_signal = judge_style_rotation(date)
    log.info(f'[2] 风格: {style_signal["style"]} regime={style_signal["regime"]} '
             f'仓位上限={style_signal["position_cap"]:.0%}')

    # 3. 沪深分组
    sh_pool, sz_pool = split_sh_sz(universe)
    log.info(f'[3] 沪市: {len(sh_pool)} 深市: {len(sz_pool)}')

    # 4. 多因子打分
    sh_scores = calc_multi_factor_score(context, sh_pool, date, style_signal)
    sz_scores = calc_multi_factor_score(context, sz_pool, date, style_signal)
    log.info(f'[4] 打分完成 沪市: {len(sh_scores)} 深市: {len(sz_scores)}')

    # 5. 沪深独立选股
    n_sh = context.max_hold_num // 2
    n_sz = context.max_hold_num - n_sh
    picks = select_top_balanced(sh_scores, sz_scores, n_sh, n_sz)
    sh_count = len([s for s in picks if s.endswith('.XSHG')])
    sz_count = len([s for s in picks if s.endswith('.XSHE')])
    log.info(f'[5] 选中: {len(picks)}只 (沪{sh_count} 深{sz_count})')

    # 6. 目标仓位
    total_value = context.total_capital * style_signal['position_cap']
    target_values = build_target_positions(context, picks, total_value, style_signal)
    context.target_values = target_values
    context.last_rebalance_date = date

    # 7. 执行调仓
    execute_rebalance(context, target_values)

    # 8. 飞书季度报告
    send_quarterly_report(context, picks, style_signal)


# ============================================================
# 一、股票池构建（三层漏斗）
# ============================================================
def build_universe(context, date):
    """三层漏斗构建股票池：基础池 → 估值质量 → 红利"""
    # 第一层：基础池（沪深300 + 上证红利 + 中证红利）
    base_pool = set()
    idx_codes = ['000300.XSHG', '000022.XSHG', '000922.XSHG']
    for idx in idx_codes:
        try:
            base_pool.update(get_index_stocks(idx, date))
        except Exception as e:
            log.warn(f'获取指数 {idx} 成分失败: {e}')
    base_pool = list(base_pool)

    # 基础过滤：上市≥3年 + 非ST + 非停牌
    base_pool = filter_basic(base_pool, date)
    log.info(f'  基础池: {len(base_pool)}')

    # 第二层：估值+质量筛选
    candidate_pool = filter_value_quality(context, base_pool, date)
    log.info(f'  估值质量筛选后: {len(candidate_pool)}')

    # 第三层：红利筛选
    dividend_pool = filter_dividend(context, candidate_pool, date)
    log.info(f'  红利筛选后: {len(dividend_pool)}')

    return dividend_pool


def filter_basic(pool, date):
    """基础过滤：上市时间 + ST + 停牌"""
    if not pool:
        return []

    # 上市 ≥ 3 年
    all_secs = get_all_securities(types=['stock'], date=date)
    cutoff = date - pd.Timedelta(days=365 * 3)
    pool = [s for s in pool
            if s in all_secs.index
            and pd.Timestamp(all_secs.loc[s, 'start_date']) <= pd.Timestamp(cutoff)]

    # ST 过滤
    try:
        st_info = get_extras('is_st', pool, end_date=date, count=1)
        if st_info is not None and not st_info.empty:
            st_stocks = set(st_info.columns[st_info.iloc[-1] == True])
            pool = [s for s in pool if s not in st_stocks]
    except Exception as e:
        log.warn(f'ST过滤失败: {e}')

    # 停牌过滤
    try:
        df = get_price(pool, end_date=date, count=1, fields=['paused'], panel=False)
        if df is not None and not df.empty and 'code' in df.columns:
            # 显式用 .loc 避免 DataFrame 索引报错；仅取确实停牌的行
            mask = df['paused'] == True
            paused_codes = df.loc[mask, 'code']
            paused_stocks = set(paused_codes.dropna().tolist()) if not paused_codes.empty else set()
            pool = [s for s in pool if s not in paused_stocks]
    except Exception as e:
        log.warn(f'停牌过滤失败: {e}')

    return pool


def filter_value_quality(context, pool, date):
    """估值+质量综合筛选"""
    if not pool:
        return []

    try:
        q = query(
            valuation.code,
            valuation.pe_ratio,
            valuation.pb_ratio,
            valuation.market_cap,
            valuation.circulating_market_cap,
            indicator.roe,
            indicator.gross_profit_margin,
            indicator.net_profit_margin,
            indicator.inc_net_profit_year_on_year,
        ).filter(valuation.code.in_(pool))
        fund = get_fundamentals(q, date=date)
    except Exception as e:
        log.warn(f'财务数据获取失败: {e}')
        return []

    if fund is None or fund.empty:
        return []

    fund = fund.set_index('code')

    # 1. PE/PB 有效值过滤（只用绝对值，避免双重分位收紧）
    valid_pe = (fund['pe_ratio'] > 0) & (fund['pe_ratio'] <= context.max_pe_ratio)
    valid_pb = (fund['pb_ratio'] > 0) & (fund['pb_ratio'] <= context.max_pb_ratio)

    # 2. ROE 单位自适应：不同版本 indicator.roe 可能返回百分数(12.0)或小数(0.12)
    #    用中位数判定单位，避免阈值写错导致大面积误杀
    roe_series = pd.to_numeric(fund['roe'], errors='coerce')
    roe_median = roe_series.median()
    roe_max = roe_series.max()
    if pd.notna(roe_median) and abs(roe_median) > 1.5:
        # 百分数口径，如 12.0 表示 12%
        roe_threshold = context.min_roe          # 8.0
        roe_unit = '百分数'
    else:
        # 小数口径，如 0.12 表示 12%
        roe_threshold = context.min_roe / 100.0  # 0.08
        roe_unit = '小数'
    valid_roe = roe_series >= roe_threshold
    log.info(f'  ROE单位={roe_unit} 中位数={roe_median:.4f} 最大={roe_max:.4f} '
             f'阈值={roe_threshold} 达标={int(valid_roe.sum())}/{len(fund)}')

    # 3. PE/PB 历史分位（放宽至70%分位，避免选不出股票）
    pe_threshold = fund['pe_ratio'].quantile(context.max_pe_percentile + 0.2)  # 70%分位
    pb_threshold = fund['pb_ratio'].quantile(context.max_pb_percentile + 0.2)
    valid_pe_pct = fund['pe_ratio'] <= pe_threshold
    valid_pb_pct = fund['pb_ratio'] <= pb_threshold

    mask = valid_pe & valid_pb & valid_roe & valid_pe_pct & valid_pb_pct
    log.info(f'  估值质量筛选: 总{len(fund)} PE有效{int(valid_pe.sum())} PB有效{int(valid_pb.sum())} '
             f'ROE达标{int(valid_roe.sum())} 最终{int(mask.sum())}')
    return fund[mask].index.tolist()


def filter_dividend(context, pool, date):
    """
    红利筛选：连续分红 + 近12月股息率门槛
    多级回退，保证不会因条件过严选空：
      L1 股息率≥3% 且 连续≥3年
      L2 股息率≥2.5% 且 连续≥2年
      L3 股息率≥2% 且 近12月有分红
      L4 兜底：近12月有正分红的，按股息率降序取前40
    """
    if not pool:
        return []

    # 批量获取最新股价
    try:
        price_df = get_price(pool, end_date=date, count=1, fields=['close'], panel=False)
        if price_df is None or price_df.empty:
            return []
        prices = price_df.groupby('code')['close'].last().to_dict()
    except Exception as e:
        log.warn(f'股价获取失败: {e}')
        return []

    # 批量查询过去6年分红数据并缓存（打分阶段复用）
    div_df = batch_query_dividends(pool, date, years=6)
    context.dividend_cache = div_df

    # 向量化计算每只股票的 TTM股息率 / 连续分红年数
    metrics = _calc_dividend_metrics(div_df, date, prices)

    # 多级回退筛选
    dividend_pool = _select_with_fallback(metrics)

    # 诊断：股息率分布（标量先算好，避免聚宽沙箱 f-string 内联表达式兼容问题）
    if metrics:
        yields = sorted([m['div_yield'] for m in metrics.values()], reverse=True)
        top5_avg = float(np.mean(yields[:5])) if len(yields) >= 1 else 0.0
        high_yield = yields[0] if yields else 0.0
        n_ge3 = sum(1 for y in yields if y >= 0.03)
        n_ge2 = sum(1 for y in yields if y >= 0.02)
        log.info(f'  股息率分布: 最高{high_yield*100:.2f}% Top5均值{top5_avg*100:.2f}% '
                 f'≥3%有{n_ge3}只 ≥2%有{n_ge2}只')
    log.info(f'  红利筛选: 输入{len(pool)} 有效分红记录{len(metrics)} 最终通过{len(dividend_pool)}')
    return dividend_pool


def _calc_dividend_metrics(div_df, date, prices):
    """向量化计算每只股票的近12月股息率与连续分红年数"""
    metrics = {}
    if div_df is None or div_df.empty:
        return metrics

    cutoff_12m = pd.Timestamp(date - pd.Timedelta(days=365))
    this_year = date.year

    for stock, sub in div_df.groupby('code'):
        price = prices.get(stock, 0)
        if price <= 0:
            continue
        # 近12月累计每股派息
        recent = sub[sub['ex_date'] >= cutoff_12m]
        cash_ttm = float(recent['cash_per_share'].sum())
        if cash_ttm <= 0:
            continue
        div_yield = cash_ttm / price

        # 连续分红年数：从去年往前数，连续有分红的完整年数
        years_set = set(sub['ex_date'].dt.year.unique())
        cont_years = 0
        for y in range(this_year - 1, this_year - 10, -1):
            if y in years_set:
                cont_years += 1
            else:
                break

        metrics[stock] = {
            'div_yield': div_yield,
            'cash_ttm': cash_ttm,
            'cont_years': cont_years,
        }
    return metrics


def _select_with_fallback(metrics):
    """多级门槛回退，返回选出的股票列表"""
    if not metrics:
        return []

    def _pick(min_yield, min_years=None):
        res = []
        for s, m in metrics.items():
            if m['div_yield'] < min_yield:
                continue
            if min_years is not None and m['cont_years'] < min_years:
                continue
            res.append(s)
        return res

    # L1 严格
    picked = _pick(0.03, 3)
    level = 'L1(股息率≥3%且连续≥3年)'
    # L2
    if len(picked) < 10:
        p2 = _pick(0.025, 2)
        if len(p2) > len(picked):
            picked, level = p2, 'L2(股息率≥2.5%且连续≥2年)'
    # L3
    if len(picked) < 10:
        p3 = _pick(0.02, None)
        if len(p3) > len(picked):
            picked, level = p3, 'L3(股息率≥2%且近12月有分红)'
    # L4 兜底：按股息率降序取前40
    if len(picked) < 6:
        picked = sorted(metrics.keys(),
                        key=lambda s: metrics[s]['div_yield'], reverse=True)[:40]
        level = 'L4兜底(近12月有正分红,按股息率Top40)'

    log.info(f'  红利门槛命中层级: {level}，选出{len(picked)}只')
    return picked


def batch_query_dividends(stocks, date, years=6):
    """
    通过 finance.run_query 批量查询 STK_XR_XD 表（除权除息数据表）
    返回 DataFrame，列为 code / ex_date / cash_per_share
    - 仅取 plan_progress='实施' 的记录（确保方案已落地）
    - bonus_ratio_rmb 聚宽字段单位为"每10股派息金额(元)"，统一除以10
    """
    start_date = date - pd.Timedelta(days=365 * years)
    frames = []
    batch_size = 50

    for i in range(0, len(stocks), batch_size):
        batch = stocks[i:i + batch_size]
        try:
            q = query(
                finance.STK_XR_XD.code,
                finance.STK_XR_XD.a_xr_date,
                finance.STK_XR_XD.report_date,
                finance.STK_XR_XD.bonus_ratio_rmb,
                finance.STK_XR_XD.plan_progress,
            ).filter(
                finance.STK_XR_XD.code.in_(batch),
                finance.STK_XR_XD.a_xr_date >= start_date,
                finance.STK_XR_XD.a_xr_date <= date,
            )
            df = finance.run_query(q)
            if df is not None and not df.empty:
                # 仅保留已实施的分红方案
                mask = df['plan_progress'].astype(str).str.contains('实施', na=False)
                frames.append(df[mask])
        except Exception as e:
            log.warn(f'分红数据批量查询失败 批次{i}: {e}')

    if not frames:
        return pd.DataFrame(columns=['code', 'ex_date', 'cash_per_share'])

    all_df = pd.concat(frames, ignore_index=True)
    all_df['a_xr_date'] = pd.to_datetime(all_df['a_xr_date'])
    # bonus_ratio_rmb 单位为每10股派息金额，换算为每股
    all_df['cash_per_share'] = pd.to_numeric(
        all_df['bonus_ratio_rmb'], errors='coerce').fillna(0) / 10.0

    result = all_df[['code', 'a_xr_date', 'cash_per_share']].rename(
        columns={'a_xr_date': 'ex_date'})
    return result

def _log_dividend_samples(div_df, date):
    """打印知名红利股近12月每股派息，用于核对字段单位（工行/长江电力/神华等）"""
    sample_codes = {
        '601398.XSHG': '工商银行', '600900.XSHG': '长江电力',
        '601088.XSHG': '中国神华', '601288.XSHG': '农业银行',
        '600036.XSHG': '招商银行',
    }
    cutoff = pd.Timestamp(date - pd.Timedelta(days=365))
    log.info('--- 分红字段单位自检（cash_div_tax 应为每股派息元，如每10股派3元→0.3）---')
    for code, name in sample_codes.items():
        sub = div_df[(div_df['code'] == code) & (div_df['ex_date'] >= cutoff)]
        if not sub.empty:
            total = float(sub['cash_per_share'].sum())
            n_rec = len(sub)
            last_cash = float(sub.iloc[-1]['cash_per_share'])
            log.info(f'  {name}({code}) 近12月每股派息合计={total:.4f}元 '
                     f'记录数={n_rec} 末次={last_cash:.4f}')
    log.info('--- 若上述数值是"每10股"口径(如显示3.0而非0.3)，请反馈，需÷10 ---')


def _get_stock_dividends(context, stock):
    """从 context.dividend_cache 中取单只股票的分红记录"""
    cache = getattr(context, 'dividend_cache', None)
    if cache is None or cache.empty:
        return pd.DataFrame(columns=['ex_date', 'cash_per_share'])
    sub = cache[cache['code'] == stock].sort_values('ex_date')
    return sub


# ============================================================
# 二、大小盘轮动判断
# ============================================================
def judge_style_rotation(date):
    """大小盘轮动判断：HS300 vs 中证1000 比值趋势"""
    style_votes = []
    regime = '中性'

    try:
        hs300 = get_price('000300.XSHG', end_date=date, count=60, fields=['close'])['close']
        zz1000 = get_price('000852.XSHG', end_date=date, count=60, fields=['close'])['close']
        ratio = (hs300 / zz1000).dropna()

        if len(ratio) >= 21:
            slope = ratio.iloc[-1] / ratio.iloc[-20] - 1
            if slope > 0.01:
                style_votes.append('大盘')
            elif slope < -0.01:
                style_votes.append('小盘')

        # 趋势判断
        ma20 = hs300.rolling(20).mean().iloc[-1]
        ma60 = hs300.rolling(60).mean().iloc[-1]
        close = hs300.iloc[-1]

        if close > ma20 and close > ma60:
            regime = '进攻'
        elif close < ma20 and close < ma60:
            regime = '防守'
        else:
            regime = '中性'

    except Exception as e:
        log.warn(f'轮动判断失败: {e}')

    # 综合风格
    big_count = style_votes.count('大盘')
    small_count = style_votes.count('小盘')
    if big_count > small_count:
        style = '大盘'
        sh_bias, sz_bias = 0.6, 0.4  # 沪市大盘股更多
    elif small_count > big_count:
        style = '小盘'
        sh_bias, sz_bias = 0.4, 0.6  # 深市小盘股更多
    else:
        style = '均衡'
        sh_bias, sz_bias = 0.5, 0.5

    # 仓位上限
    position_cap = {'进攻': 0.9, '中性': 0.7, '防守': 0.5}[regime]

    return {
        'style': style,
        'regime': regime,
        'sh_bias': sh_bias,
        'sz_bias': sz_bias,
        'position_cap': position_cap,
    }


# ============================================================
# 三、多因子打分（红利50% + 估值30% + 轮动20%）
# ============================================================
def calc_multi_factor_score(context, pool, date, style_signal):
    """多因子打分"""
    if not pool:
        return {}

    # 获取 fundamentals
    try:
        q = query(
            valuation.code,
            valuation.pe_ratio,
            valuation.pb_ratio,
            valuation.ps_ratio,
            valuation.market_cap,
            indicator.roe,
            indicator.gross_profit_margin,
            indicator.net_profit_margin,
            indicator.inc_net_profit_year_on_year,
        ).filter(valuation.code.in_(pool))
        fund = get_fundamentals(q, date=date)
    except Exception as e:
        log.warn(f'打分财务数据获取失败: {e}')
        return {}

    if fund is None or fund.empty:
        return {}

    fund = fund.set_index('code')

    # 批量获取股价用于股息率计算
    try:
        price_df = get_price(pool, end_date=date, count=1, fields=['close'], panel=False)
        prices = price_df.groupby('code')['close'].last().to_dict() if price_df is not None else {}
    except Exception:
        prices = {}

    # 计算每只股票的红利数据
    div_data = {}
    for stock in pool:
        if stock not in prices or prices[stock] <= 0:
            continue
        dd = calc_dividend_data(context, stock, date, prices[stock])
        if dd:
            div_data[stock] = dd

    # 因子打分
    scores = {}
    if not fund.empty:
        pe_max = fund['pe_ratio'].quantile(0.95)
        pe_min = fund['pe_ratio'].quantile(0.05)
        pb_max = fund['pb_ratio'].quantile(0.95)
        pb_min = fund['pb_ratio'].quantile(0.05)
        mc_max = fund['market_cap'].quantile(0.95) if 'market_cap' in fund.columns else 1000
        mc_min = fund['market_cap'].quantile(0.05) if 'market_cap' in fund.columns else 100

    for stock in fund.index:
        row = fund.loc[stock]
        pe = float(row['pe_ratio'])
        pb = float(row['pb_ratio'])
        market_cap = float(row.get('market_cap', 0))

        # 1. 估值因子（PE/PB 越低越好）
        pe_score = _norm_inv(pe, pe_min, pe_max)
        pb_score = _norm_inv(pb, pb_min, pb_max)
        val_score = 0.5 * pe_score + 0.5 * pb_score

        # 2. 红利因子
        dd = div_data.get(stock, {})
        div_yield = dd.get('div_yield', 0)
        div_stability = dd.get('div_stability', 0)
        # 股息率 3%-8% 映射到 0-1
        div_yield_score = _norm(div_yield, 0.03, 0.08)
        div_score = 0.6 * div_yield_score + 0.4 * div_stability

        # 3. 轮动因子（按市场风格匹配市值）
        if style_signal['style'] == '大盘':
            rot_score = _norm(market_cap, mc_min, mc_max)
        elif style_signal['style'] == '小盘':
            rot_score = _norm_inv(market_cap, mc_min, mc_max)
        else:
            rot_score = 0.5

        # 综合得分（红利50% + 估值30% + 轮动20%）
        total = (
            context.w_dividend * div_score +
            context.w_valuation * val_score +
            context.w_rotation * rot_score
        )

        scores[stock] = {
            'score': total,
            'industry': _get_industry_name(context, stock, date),
            'pe': pe,
            'pb': pb,
            'roe': float(row['roe']),
            'div_yield': div_yield,
            'market_cap': market_cap,
        }

    # 归一化到 [0, 1]
    if scores:
        mx = max(s['score'] for s in scores.values())
        if mx > 0:
            for s in scores:
                scores[s]['score'] = scores[s]['score'] / mx
    return scores


def calc_dividend_data(context, stock, date, current_price):
    """计算红利数据：股息率 + 分红稳定性（从批量查询缓存读取）"""
    try:
        sub = _get_stock_dividends(context, stock)
        # 兜底：缓存为空时触发批量查询（一般不会走到）
        if sub.empty:
            context.dividend_cache = batch_query_dividends([stock], date, years=6)
            sub = _get_stock_dividends(context, stock)
        if sub.empty:
            return None

        # 过去12个月累计股息
        cutoff_12m = pd.Timestamp(date - pd.Timedelta(days=365))
        recent = sub[sub['ex_date'] >= cutoff_12m]
        if recent.empty:
            return None
        total_cash_12m = float(recent['cash_per_share'].sum())

        # 股息率 = 过去12个月累计分红 / 当前股价
        div_yield = total_cash_12m / current_price if current_price > 0 else 0

        # 稳定性：6年内有多少个不同年份分红，5年满分
        years = sub['ex_date'].dt.year.nunique()
        div_stability = min(years / 5.0, 1.0)

        return {
            'div_yield': div_yield,
            'div_stability': div_stability,
            'years': years,
            'total_cash_div': total_cash_12m,
        }
    except Exception:
        return None


# ============================================================
# 四、沪深平衡选股 + 目标仓位构建
# ============================================================
def split_sh_sz(pool):
    """按代码后缀分组"""
    sh = [s for s in pool if s.endswith('.XSHG')]
    sz = [s for s in pool if s.endswith('.XSHE')]
    return sh, sz


def select_top_balanced(sh_scores, sz_scores, n_sh, n_sz, max_per_industry=3):
    """沪深独立选 Top N，控制单行业集中度"""
    picks = {}

    def _select_group(scores, n):
        sorted_stocks = sorted(scores.items(), key=lambda x: x[1]['score'], reverse=True)
        ind_count = {}
        added = 0
        for stock, info in sorted_stocks:
            ind = info.get('industry', '未知')
            if ind_count.get(ind, 0) >= max_per_industry:
                continue
            picks[stock] = info
            ind_count[ind] = ind_count.get(ind, 0) + 1
            added += 1
            if added >= n:
                break

    _select_group(sh_scores, n_sh)
    _select_group(sz_scores, n_sz)
    return picks


def build_target_positions(context, picks, total_value, style_signal):
    """
    目标仓位构建
    - 沪深"数量平衡"已在选股阶段保证；资金不再按市场硬性割裂，
      避免一侧选不出时另一侧资金闲置（原逻辑 沪50%/深50% 资金，沪0只则一半钱空转）
    - 全部 picks 按得分加权分配 total_value
    - 动态单票上限：正常分散时用 single_cap(8%)；当选出只数过少时被动放宽，
      上限 = min(20%, 均分占比×1.3)，既用满资金又控制极端集中
    """
    if not picks or total_value <= 0:
        return {}

    n = len(picks)
    total_ratio = total_value / context.total_capital      # 当前总仓位比例
    even_ratio = total_ratio / n                            # 若均分每只占比
    # 只数少时放宽单票上限，封顶 20%；只数正常时维持 8%
    cap_ratio = min(0.20, max(context.single_cap, even_ratio * 1.3))
    single_max = context.total_capital * cap_ratio

    sum_score = sum(i['score'] for i in picks.values()) or 1
    target = {}
    for stock, info in picks.items():
        value = total_value * info['score'] / sum_score
        value = min(value, single_max)
        if value >= 2000:   # 最小建仓额（足够低价股1手），order_target_value 自动取整100股
            target[stock] = value

    # 注意：聚宽沙箱对 f-string 内联 .values() 表达式兼容有问题，
    # 必须先提取成普通标量变量再格式化
    n_alloc = len(target)
    alloc_amount = 0.0
    for v in target.values():
        alloc_amount += v
    log.info(f'  仓位构建: 选{n}只 总仓位{total_ratio:.0%} 单票上限{cap_ratio:.1%}'
             f'(¥{single_max:.0f}) 实际分配{n_alloc}只 金额¥{alloc_amount:.0f}')
    return target


# ============================================================
# 五、季度调仓执行
# ============================================================
def execute_rebalance(context, target_values):
    """执行调仓：先卖后买"""
    current_data = get_current_data()
    current_values = {s: p.value for s, p in context.portfolio.positions.items() if p.total_amount > 0}

    # 卖出：不在目标池的持仓
    sells = []
    for stock in list(current_values.keys()):
        if stock not in target_values:
            sells.append((stock, '调仓剔除'))

    for stock, reason in sells:
        if (not current_data[stock].paused
                and current_data[stock].last_price > current_data[stock].low_limit):
            order_target_value(stock, 0)
            log.info(f'卖出 {stock} {get_security_info(stock).display_name} 原因:{reason}')

    # 买入/加仓
    buys = []
    for stock, tgt in target_values.items():
        cur = current_values.get(stock, 0)
        if tgt > 0 and cur == 0:
            buys.append((stock, '新进', tgt))
        elif tgt > 0 and abs(tgt - cur) > max(1000, tgt * 0.2):
            buys.append((stock, '加仓', tgt))

    for stock, reason, tgt in buys:
        last_price = current_data[stock].last_price
        # 资金不足买入1手（100股）则跳过，避免下单失败
        if tgt < last_price * 100:
            log.warn(f'跳过买入 {stock} {get_security_info(stock).display_name} '
                     f'目标¥{tgt:.0f} 不足1手(需¥{last_price*100:.0f})')
            continue
        if (not current_data[stock].paused
                and current_data[stock].last_price < current_data[stock].high_limit):
            order_target_value(stock, tgt)
            log.info(f'买入/{reason} {stock} {get_security_info(stock).display_name} '
                     f'目标¥{tgt:.0f}')


# ============================================================
# 六、月度风控
# ============================================================
def risk_check(context):
    """月末风控：估值止盈 + 行业集中度 + 回撤控制"""
    if context.cooling_until and context.current_dt.date() <= context.cooling_until:
        return

    date = context.current_dt.date()
    log.info(f'--- 月度风控 {date} ---')

    # 1. 估值止盈
    check_valuation_stop(context, date)

    # 2. 行业集中度
    check_industry_concentration(context)

    # 3. 回撤控制
    check_drawdown(context)


def check_valuation_stop(context, date):
    """估值止盈：PE > 阈值时减仓"""
    holdings = [s for s, p in context.portfolio.positions.items() if p.total_amount > 0]
    if not holdings:
        return

    try:
        q = query(valuation.code, valuation.pe_ratio).filter(valuation.code.in_(holdings))
        fund = get_fundamentals(q, date=date)
        if fund is None or fund.empty:
            return
        fund = fund.set_index('code')

        current_data = get_current_data()
        for stock in holdings:
            if stock not in fund.index:
                continue
            pe = float(fund.loc[stock, 'pe_ratio'])
            if pe > context.eval_sell_pe:
                if (not current_data[stock].paused
                        and current_data[stock].last_price > current_data[stock].low_limit):
                    order_target_value(stock, 0)
                    log.info(f'估值止盈卖出 {stock} {get_security_info(stock).display_name} PE={pe:.1f}')
                    if stock in context.target_values:
                        del context.target_values[stock]
    except Exception as e:
        log.warn(f'估值止盈检查失败: {e}')


def check_industry_concentration(context):
    """行业集中度：单行业 > 25% 减仓该行业持仓的 50%"""
    holdings = {s: p.value for s, p in context.portfolio.positions.items() if p.total_amount > 0}
    if not holdings:
        return

    date = context.current_dt.date()
    industry_value = {}
    for stock, value in holdings.items():
        ind = _get_industry_name(context, stock, date)
        industry_value[ind] = industry_value.get(ind, 0) + value

    total = sum(v for v in industry_value.values())  # 聚宽沙箱禁用 sum(d.values()) 直传，须用生成器
    if total <= 0:
        return

    current_data = get_current_data()
    for ind, value in industry_value.items():
        if value / total > context.max_industry_concentration:
            log.warn(f'行业 {ind} 集中度 {value/total:.1%} 超 25%，减仓')
            for stock in holdings:
                if _get_industry_name(context, stock, date) == ind:
                    target = holdings[stock] * 0.5
                    if (not current_data[stock].paused
                            and current_data[stock].last_price > current_data[stock].low_limit):
                        order_target_value(stock, target)


def check_drawdown(context):
    """回撤控制：触发冷却期"""
    nav = context.portfolio.total_value
    context.nav_history.append(nav)
    if len(context.nav_history) > 120:
        context.nav_history = context.nav_history[-120:]

    if len(context.nav_history) < 2:
        return

    high = max(context.nav_history)
    dd = (high - nav) / high if high > 0 else 0
    log.info(f'当前净值 {nav:.0f} 回撤 {dd:.2%}')

    if dd >= context.max_drawdown:
        context.cooling_until = context.current_dt.date() + pd.Timedelta(days=30)
        log.warn(f'回撤 {dd:.2%} 触发冷却期至 {context.cooling_until}')
        context.target_values = {}


# ============================================================
# 七、飞书季度报告通知
# ============================================================
def send_quarterly_report(context, picks, style_signal):
    """季度报告式飞书通知"""
    date_str = context.current_dt.strftime('%Y-%m-%d')
    target = context.target_values
    current_values = {s: p.value for s, p in context.portfolio.positions.items() if p.total_amount > 0}

    buys = [(s, t) for s, t in target.items() if current_values.get(s, 0) == 0]
    sells = [s for s in current_values if s not in target]

    lines = []
    lines.append(f'【季度调仓报告】{date_str}')
    lines.append(f'风格: {style_signal["style"]} | 市场状态: {style_signal["regime"]} | '
                 f'仓位上限: {style_signal["position_cap"]:.0%}')
    lines.append(f'沪深偏移: 沪{style_signal["sh_bias"]:.0%}/深{style_signal["sz_bias"]:.0%}')
    lines.append('')
    lines.append(f'【目标持仓】共 {len(target)} 只')

    sorted_picks = sorted(target.items(),
                          key=lambda x: picks.get(x[0], {}).get('score', 0), reverse=True)
    for stock, tgt in sorted_picks[:10]:
        info = picks.get(stock, {})
        try:
            name = get_security_info(stock).display_name
        except Exception:
            name = stock
        pe = info.get('pe', 0)
        pb = info.get('pb', 0)
        div_y = info.get('div_yield', 0)
        lines.append(f'  {name}({stock}) 目标¥{tgt:.0f} PE={pe:.1f} '
                     f'PB={pb:.2f} 股息率={div_y*100:.2f}%')

    if buys:
        lines.append('')
        lines.append('【新进】')
        for stock, tgt in buys:
            try:
                name = get_security_info(stock).display_name
            except Exception:
                name = stock
            lines.append(f'  买 {name}({stock}) ¥{tgt:.0f}')

    if sells:
        lines.append('')
        lines.append('【清仓】')
        for stock in sells:
            try:
                name = get_security_info(stock).display_name
            except Exception:
                name = stock
            lines.append(f'  卖 {name}({stock})')

    # 行业分布
    industry_value = {}
    date = context.current_dt.date()
    for stock, p in context.portfolio.positions.items():
        if p.total_amount == 0:
            continue
        ind = _get_industry_name(context, stock, date)
        industry_value[ind] = industry_value.get(ind, 0) + p.value

    if industry_value:
        lines.append('')
        lines.append('【行业分布】')
        total = sum(v for v in industry_value.values())  # 聚宽沙箱禁用 sum(d.values()) 直传，须用生成器
        for ind, value in sorted(industry_value.items(), key=lambda x: x[1], reverse=True)[:5]:
            lines.append(f'  {ind}: ¥{value:.0f} ({value/total:.1%})')

    text = '\n'.join(lines)
    log.info(f'飞书报告预览 >>>\n{text}\n<<< 预览结束')

    try:
        message = {"msg_type": "text", "content": {"text": text}}
        resp = requests.post(context.feishu_webhook,
                            headers={"Content-Type": "application/json"},
                            data=json.dumps(message), timeout=5)
        if resp.status_code != 200:
            log.error(f'飞书发送失败: {resp.text}')
    except Exception as e:
        log.warn(f'飞书发送异常（回测无外网属正常）: {str(e)[:80]}')


# ============================================================
# 工具函数
# ============================================================
def _get_industry_name(context, stock, date=None):
    """获取行业名称（带缓存，兼容字典/字符串两种格式）"""
    cache_key = (stock, date)
    if cache_key in context.industry_cache:
        return context.industry_cache[cache_key]
    try:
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


def _norm_inv(x, lo, hi):
    """反向归一：值越小分越高"""
    if hi == lo:
        return 0.5
    return max(0.0, min(1.0, 1.0 - (x - lo) / (hi - lo)))
