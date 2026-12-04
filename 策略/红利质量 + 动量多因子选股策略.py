# -*- coding: utf-8 -*-
"""
红利质量 + 动量多因子选股策略（聚宽 JoinQuant 平台）
=====================================================
策略定位：
    以高股息为基础（权重0.85），叠加近50日股价动量（权重0.15）打分选股；
    每月第1个交易日调仓；日频执行涨停处理、个股/大盘止损、组合回撤风控；
    闲置现金自动买入银华日利(511880)做现金管理。

基准：000015.XSHG（红利指数）
标的：A股主板（剔除创业板30/科创板68/北交所4·8、ST、新股、停牌股）

执行节奏：
    09:00 prepare_stock_list          每日：记录昨日涨停的持仓股
    09:01 get_stock_list              每月：选股，生成目标股票池与目标权重
    09:31 sell_cash_etf               每月调仓日：卖出银华日利释放资金
    10:00 check_limit_up              每日：昨日涨停股，开板即止盈、连板则持有
    10:20 my_trade                    每月调仓：先卖后买、核心-卫星权重再平衡
    14:40 check_portfolio_drawdown    每日：高水位线组合回撤风控（持久化）
    14:50 stoploss_stocks             每日：个股-15%止损 / 上证指数均跌-5%清仓
    14:55 park_idle_cash              每日：闲置现金买入银华日利
"""

import json
import numpy as np
import pandas as pd
from jqdata import *
from jqdata import finance
from jqlib.technical_analysis import *


# ============================================================
# 一、初始化
# ============================================================
def initialize(context):
    # ---- 基础设置 ----
    set_benchmark('000015.XSHG')              # 红利指数
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)

    # 滑点：股票 0.02（固定滑点0.02元/股），基金 0
    set_slippage(FixedSlippage(0.02), type='stock')
    set_slippage(FixedSlippage(0), type='fund')

    # 交易成本：股票佣金万3、卖出印花税千0.5、最低佣金5元；银华日利免佣金税费
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.0005,
        open_commission=0.0003, close_commission=0.0003,
        close_today_commission=0, min_commission=5
    ), type='stock')
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0,
        open_commission=0, close_commission=0,
        close_today_commission=0, min_commission=0
    ), type='fund')

    # 只保留 error 级别日志，减少冗余输出
    log.set_level('order', 'error')
    log.set_level('system', 'error')

    # ---- 全局选股参数 ----
    g.stock_num = 8                  # 默认目标持仓数量
    g.weak_stock_num = 10            # 红利弱势动量模式下最多选10只
    g.momentum_days = 50             # 动量周期（交易日）
    g.volatility_days = 60           # 波动率周期（交易日）
    g.div_weight = 0.85              # 股息率打分权重
    g.mom_weight = 0.15              # 动量打分权重

    # ---- 基础池过滤参数 ----
    g.min_list_days = 250            # 上市不足250天的新股剔除
    g.market_cap_min = 0             # 市值下限（亿元），默认不限制
    g.market_cap_max = 10000         # 市值上限（亿元）

    # ---- 财务质量过滤参数 ----
    g.pe_min, g.pe_max = 5, 200
    g.roe_min, g.roe_max = 5, 100          # 扣非ROE %
    g.rev_growth_min, g.rev_growth_max = 5, 100
    g.np_growth_min, g.np_growth_max = 10, 100

    # ---- 红利 / 风格切换参数 ----
    g.dividend_min = 0.03            # 正常行情股息率二次过滤门槛
    g.div_weak_dd = 0.03             # 红利指数20日回撤超过3%视为风格走弱
    g.breadth_threshold = 0.40       # 市场正动量股票广度阈值40%
    g.weak_mom_weight = 0.70         # 弱势模式：动量排名权重
    g.weak_lowvol_weight = 0.30      # 弱势模式：低波动排名权重

    # ---- 仓位 / 核心-卫星参数 ----
    g.total_exposure = 0.85          # 正常行情总股票暴露
    g.weak_exposure = 0.90           # 红利弱势动量模式总暴露90%
    g.defensive_exposure = 0.70      # 红利指数低于120日均线时的防御暴露
    g.core_weight = 0.20             # 前2只核心标的每只固定权重

    # ---- 止损参数 ----
    g.stoploss_mode = 3              # 1个股固定止损 / 2大盘趋势止损 / 3联合
    g.individual_stoploss = 0.15     # 个股浮亏15%清仓
    g.market_crash_avg = -0.05       # 上证指数成分股当日平均跌幅≥5%清仓
    g.market_index = '000001.XSHG'

    # ---- 组合回撤风控参数 ----
    g.dd_halve = 0.20                # 回撤≥20%：减半股票、进入避险模式
    g.dd_deeper = 0.22               # 回撤≥22%：风险系数0.4
    g.dd_release = 0.12              # 回撤缩至12%以内：解除避险
    g.risk_hold_days = 60            # 避险满60交易日且指数站回120日线：解除

    # ---- 现金管理 ----
    g.cash_etf = '511880.XSHG'       # 银华日利
    g.reserve_cash = 1000.0          # 收盘预留备用金

    # ---- 运行期状态 ----
    g.target_list = []               # 本月目标股票池（有序，排名分先后）
    g.target_weights = []            # 与目标池一一对应的目标权重
    g.yesterday_limit_up = []        # 昨日涨停的持仓股
    g.etf_sell_ok = True             # 调仓日银华日利是否成功卖出
    g.weak_dividend_mode = False     # 当前是否为红利弱势动量模式
    g.risk_mode = False              # 组合避险模式开关
    g.risk_days = 0                  # 已处于避险模式的交易日数
    g.risk_coef = 1.0                # 调仓风险系数：1 / 0.5 / 0.4
    g.high_water_mark = context.portfolio.total_value
    g.index_members = None           # 上证指数成分股缓存
    g.index_members_month = None

    # ---- 持久化（模拟盘/实盘保存json，回测不保存，避免状态污染）----
    g.state_file = 'div_momentum_risk_state.json'
    g.run_type = run_params.type
    g.persist_state = ('sim' in g.run_type) or ('live' in g.run_type)
    if g.persist_state:
        _load_risk_state(context)

    # ---- 定时任务 ----
    run_daily(prepare_stock_list, '09:00')      # 每日盘前：记录昨日涨停股
    run_monthly(get_stock_list, 1, '09:01')     # 每月1号：选股
    run_monthly(sell_cash_etf, 1, '09:31')      # 每月调仓开盘：卖银华日利
    run_monthly(my_trade, 1, '10:20')           # 每月10:20：调仓买卖
    run_daily(check_limit_up, '10:00')          # 每日10点：涨停股处理
    run_daily(check_portfolio_drawdown, '14:40')  # 每日14:40：组合回撤风控
    run_daily(stoploss_stocks, '14:50')         # 每日14:50：个股/大盘止损
    run_daily(park_idle_cash, '14:55')          # 每日14:55：现金买银华日利


def after_code_changed(context):
    """模拟盘热更新代码后重新加载风控状态，重启不丢失"""
    g.run_type = run_params.type
    g.persist_state = ('sim' in g.run_type) or ('live' in g.run_type)
    if g.persist_state:
        _load_risk_state(context)


# ============================================================
# 二、选股流程（get_stock_list 核心）
# ============================================================
def get_stock_list(context):
    """每月1号09:01执行，用 context.previous_date 数据，避免未来函数"""
    date = context.previous_date
    log.info('===== 月度选股开始 数据日 %s =====' % date)

    # Step1 基础股票池过滤
    base_stocks = filter_base_pool(date)
    log.info('[Step1] 基础股票池(主板/非ST/非次新/非停牌/市值): %d 只' % len(base_stocks))
    if not base_stocks:
        g.target_list, g.target_weights = [], []
        log.warn('基础股票池为空，本月不调仓')
        return

    # Step2 财务质量过滤（排雷：PE/扣非ROE/营收增速/净利润增速）
    quality_stocks = filter_quality(base_stocks, date)
    log.info('[Step2] 财务质量过滤后: %d 只' % len(quality_stocks))
    if not quality_stocks:
        g.target_list, g.target_weights = [], []
        log.warn('财务质量过滤后为空，本月不调仓')
        return

    # Step4 因子计算（动量50日 + 波动率60日），弱势/正常模式都要用
    factor_df = build_factor_df(quality_stocks, date)
    log.info('[Step4] 因子计算完成: %d 只' % len(factor_df))

    # Step3 候选池：过去一年有现金分红的股票，并计算股息率
    div_yield = get_dividend_ratio_filter_list(quality_stocks, date)
    log.info('[Step3] 近12月有现金分红: %d 只' % len(div_yield))

    # Step5 风格判断：红利弱势 → 质量+低波动动量模型
    weak, bench_dd, breadth = judge_dividend_regime(factor_df, date)
    g.weak_dividend_mode = weak
    log.info('[Step5] 红利指数20日回撤 %.2f%%, 正动量广度 %.1f%%, 风格模式=%s'
             % (bench_dd * 100, breadth * 100,
                '红利弱势→动量模式' if weak else '正常红利+动量模式'))

    # Step6 打分选股
    if weak:
        target_codes, score_df = select_weak_mode(factor_df)
    else:
        target_codes, score_df = select_normal_mode(factor_df, div_yield)

    if not target_codes:
        g.target_list, g.target_weights = [], []
        log.warn('最终选股为空，本月不调仓')
        return

    # 打印选中标的
    for i, code in enumerate(target_codes):
        name = _safe_name(code)
        row = score_df.loc[code]
        if weak:
            log.info('  #%d %s %s 动量%.1f%% 波动%.3f 综合分%.3f'
                     % (i + 1, code, name,
                        float(row['momentum']) * 100,
                        float(row['volatility']),
                        float(row['score'])))
        else:
            log.info('  #%d %s %s 股息率%.2f%% 动量%.1f%% 综合分%.3f'
                     % (i + 1, code, name,
                        float(row['div_yield']) * 100,
                        float(row['momentum']) * 100,
                        float(row['score'])))

    # Step7 核心-卫星权重 + 市场暴露控制
    exposure = get_market_exposure(date, weak)
    weights = get_core_satellite_weights(len(target_codes), exposure)
    g.target_list = target_codes
    g.target_weights = weights
    log.info('[Step7] 选中 %d 只, 总股票暴露 %.0f%%, 核心仓每只 %.1f%%, 卫星仓每只 %.1f%%'
             % (len(target_codes), exposure * 100,
                weights[0] * 100,
                weights[-1] * 100 if len(weights) > 1 else 0))
    log.info('===== 月度选股结束 =====')


# ---------- Step1 基础股票池 ----------
def filter_base_pool(date):
    """主板 + 上市满250天 + 非ST/退市 + 非停牌 + 市值区间"""
    secs = get_all_securities(types=['stock'], date=date)

    # 上市天数过滤
    cutoff = pd.Timestamp(date) - pd.Timedelta(days=g.min_list_days)
    secs = secs[pd.to_datetime(secs['start_date']) <= cutoff]

    # ST、*ST、退市股过滤
    secs = secs[~secs['display_name'].str.contains('ST|退', na=False)]

    # 只保留主板：沪市60/601/603/605，深市000/001/002/003
    # 剔除创业板300/301、科创板688/689、北交所4/8开头
    main_prefix = ('600', '601', '603', '605', '000', '001', '002', '003')
    stocks = [c for c in secs.index if c.startswith(main_prefix)]
    if not stocks:
        return []

    # 停牌过滤（以数据日 paused 字段为准）
    try:
        pdf = get_price(stocks, end_date=date, count=1,
                        fields=['paused'], panel=False)
        if pdf is not None and not pdf.empty:
            paused_set = set(pdf.loc[pdf['paused'] == True, 'code'].tolist())
            stocks = [s for s in stocks if s not in paused_set]
    except Exception as e:
        log.warn('停牌过滤失败: %s' % str(e)[:100])

    # 市值过滤（market_cap 单位：亿元）
    try:
        q = query(valuation.code, valuation.market_cap).filter(
            valuation.code.in_(stocks))
        cap_df = get_fundamentals(q, date=date)
        if cap_df is None or cap_df.empty:
            return []
        cap_map = dict(zip(cap_df['code'], cap_df['market_cap']))
        stocks = [s for s in stocks
                  if s in cap_map
                  and g.market_cap_min <= float(cap_map[s]) <= g.market_cap_max]
    except Exception as e:
        log.warn('市值过滤失败: %s' % str(e)[:100])

    return stocks


# ---------- Step2 财务质量过滤 ----------
def filter_quality(stocks, date):
    """
    PE 5~200；扣非ROE(inc_return) 5%~100%；
    营收同比增速 5%~100%；净利润同比增速 10%~100%
    财务字段单位自适应：不同环境可能返回百分数(12.0)或小数(0.12)，
    用全样本中位数>1.5判定，避免阈值写死导致大面积误杀。
    """
    try:
        q = query(
            valuation.code,
            valuation.pe_ratio,
            indicator.inc_return,                          # 扣非加权ROE(%)
            indicator.inc_revenue_year_on_year,           # 营收同比(%)
            indicator.inc_net_profit_year_on_year,        # 净利润同比(%)
        ).filter(valuation.code.in_(stocks))
        fund = get_fundamentals(q, date=date)
    except Exception as e:
        # 极端环境无 inc_return 字段时，回退到 roe_avg（扣非ROE备用字段）
        log.warn('inc_return 查询失败(%s)，回退 roe_avg 重试' % str(e)[:80])
        try:
            q = query(
                valuation.code,
                valuation.pe_ratio,
                indicator.roe_avg,
                indicator.inc_revenue_year_on_year,
                indicator.inc_net_profit_year_on_year,
            ).filter(valuation.code.in_(stocks))
            fund = get_fundamentals(q, date=date)
            fund = fund.rename(columns={'roe_avg': 'inc_return'})
        except Exception as e2:
            log.warn('财务质量数据获取失败: %s' % str(e2)[:100])
            return []

    if fund is None or fund.empty:
        return []
    fund = fund.set_index('code')

    # 单位自适应：中位数绝对值<=1.5 视为小数口径，整体×100
    for col in ['inc_return', 'inc_revenue_year_on_year',
                'inc_net_profit_year_on_year']:
        numeric = pd.to_numeric(fund[col], errors='coerce')
        med = numeric.median()
        if pd.notna(med) and abs(med) <= 1.5:
            fund[col] = numeric * 100

    mask = (
        (fund['pe_ratio'] > g.pe_min) & (fund['pe_ratio'] < g.pe_max)
        & (fund['inc_return'] > g.roe_min) & (fund['inc_return'] < g.roe_max)
        & (fund['inc_revenue_year_on_year'] > g.rev_growth_min)
        & (fund['inc_revenue_year_on_year'] < g.rev_growth_max)
        & (fund['inc_net_profit_year_on_year'] > g.np_growth_min)
        & (fund['inc_net_profit_year_on_year'] < g.np_growth_max)
    )
    return fund[mask].index.tolist()


# ---------- Step3 分红候选与股息率 ----------
def get_dividend_ratio_filter_list(stocks, date):
    """
    过去一年（按除息日 a_xr_date 回溯365天）现金分红总额 / 当前股价。
    finance.run_query 单次4000行上限，按200只一批分批查询。
    返回 pd.Series: index=code, value=股息率（小数，如0.05=5%）

    数据口径（STK_XR_XD 表，已实测验证）：
      - bonus_ratio_rmb：每10股派息金额(元，税前)，cash_per_share = bonus_ratio_rmb / 10
      - plan_progress 含 '实施' 才算落地分红
      - a_xr_date：除息日
    """
    if not stocks:
        return pd.Series(dtype=float)

    start = pd.Timestamp(date) - pd.Timedelta(days=365)
    frames = []
    batch_size = 200
    for i in range(0, len(stocks), batch_size):
        batch = stocks[i:i + batch_size]
        try:
            q = query(
                finance.STK_XR_XD.code,
                finance.STK_XR_XD.a_xr_date,
                finance.STK_XR_XD.bonus_ratio_rmb,
                finance.STK_XR_XD.plan_progress,
            ).filter(
                finance.STK_XR_XD.code.in_(batch),
                finance.STK_XR_XD.a_xr_date >= start,
                finance.STK_XR_XD.a_xr_date <= pd.Timestamp(date),
            )
            df = finance.run_query(q)
            if df is not None and not df.empty:
                frames.append(df)
        except Exception as e:
            log.warn('分红查询批次 %d 失败: %s' % (i, str(e)[:80]))

    if not frames:
        return pd.Series(dtype=float)

    all_df = pd.concat(frames, ignore_index=True)
    all_df = all_df[all_df['plan_progress'].astype(str).str.contains('实施', na=False)]
    if all_df.empty:
        return pd.Series(dtype=float)

    all_df['cash_ps'] = (
        pd.to_numeric(all_df['bonus_ratio_rmb'], errors='coerce').fillna(0) / 10.0
    )
    cash_sum = all_df.groupby('code')['cash_ps'].sum()
    cash_sum = cash_sum[cash_sum > 0]
    if cash_sum.empty:
        return pd.Series(dtype=float)

    # 当前股价（最新一根日K收盘价，后复权最后价=真实收盘价）
    price_df = get_price(list(cash_sum.index), end_date=date, count=1,
                         fields=['close'], panel=False, fq='post')
    if price_df is None or price_df.empty:
        return pd.Series(dtype=float)
    price_map = price_df.groupby('code')['close'].last()

    div_yield = (cash_sum / price_map).replace([np.inf, -np.inf], np.nan).dropna()
    return div_yield[div_yield > 0]


# ---------- Step4 动量 / 波动率因子 ----------
def build_factor_df(stocks, date):
    """
    momentum：过去50个交易日收益率，越高越好
    volatility：过去60日日收益率标准差，越低越稳
    """
    count = g.volatility_days + 1
    df = get_price(stocks, end_date=date, count=count,
                   fields=['close'], panel=False, fq='post')
    if df is None or df.empty:
        return pd.DataFrame(columns=['momentum', 'volatility'])

    close = df.pivot(index='time', columns='code', values='close').sort_index()
    rets = close.pct_change()

    # 50日动量：最新收盘 / 50个交易日前收盘 - 1
    mom = close.iloc[-1] / close.iloc[-(g.momentum_days + 1)] - 1
    # 60日波动率：近60个日收益率标准差
    vol = rets.iloc[-g.volatility_days:].std()

    factor = pd.DataFrame({'momentum': mom, 'volatility': vol})
    return factor.dropna(subset=['momentum'])


# ---------- Step5 红利风格判断 ----------
def judge_dividend_regime(factor_df, date):
    """
    红利指数(000015)短期（20个交易日高点）回撤>3%，
    且质量池中50日正动量股票占比≥40% → 红利弱势，切换动量模型。
    返回: (是否弱势, 红利指数回撤, 正动量广度)
    """
    try:
        bench = get_price('000015.XSHG', end_date=date, count=20,
                          fields=['close'], panel=False)
        bench_close = bench.groupby('time')['close'].last().sort_index()
        bench_dd = float(bench_close.iloc[-1] / bench_close.max() - 1)
    except Exception as e:
        log.warn('红利指数行情获取失败: %s' % str(e)[:80])
        bench_dd = 0.0

    mom = factor_df['momentum'].dropna()
    valid = len(mom)
    breadth = float((mom > 0).sum()) / valid if valid > 0 else 0.0

    weak = (bench_dd < -g.div_weak_dd) and (breadth >= g.breadth_threshold)
    return weak, bench_dd, breadth


# ---------- Step6a 正常模式：红利+动量综合打分 ----------
def select_normal_mode(factor_df, div_yield):
    """
    综合得分 = 0.85*股息率百分比排名 + 0.15*动量百分比排名
    二次过滤：股息率>3%，条件过严时按 3%→2.5%→2%→全部有分红 多级回退，
    保证不会选空（每层数量均打印日志）。
    """
    data = factor_df.join(div_yield.rename('div_yield'), how='inner')
    if data.empty:
        log.warn('有分红的标的与因子池无交集，本月无红利候选')
        return [], data

    # 排名在全部有分红候选上统一计算
    data['div_rank'] = data['div_yield'].rank(pct=True)
    data['mom_rank'] = data['momentum'].rank(pct=True)
    data['score'] = g.div_weight * data['div_rank'] + g.mom_weight * data['mom_rank']

    total_pay = len(data)
    n_3 = int((data['div_yield'] >= 0.03).sum())
    n_25 = int((data['div_yield'] >= 0.025).sum())
    n_2 = int((data['div_yield'] >= 0.02).sum())
    log.info('  股息率分层：有分红%d只, ≥3%%有%d只, ≥2.5%%有%d只, ≥2%%有%d只'
             % (total_pay, n_3, n_25, n_2))

    picks_pool = data
    level = '全部有分红兜底'
    for thr in (g.dividend_min, 0.025, 0.02):
        sub = data[data['div_yield'] >= thr]
        if len(sub) >= g.stock_num:
            picks_pool = sub
            level = '股息率≥%.1f%%' % (thr * 100)
            break
    log.info('  正常模式门槛命中: %s, 候选 %d 只' % (level, len(picks_pool)))

    target = picks_pool.sort_values('score', ascending=False).head(g.stock_num)
    return target.index.tolist(), data


# ---------- Step6b 弱势模式：质量+低波动动量 ----------
def select_weak_mode(factor_df):
    """
    打分 = 70%动量百分比排名 + 30%低波动百分比排名
    （低波动：波动率排名取反，波动越小分越高）
    弱势模式最多选10只，不再做股息率3%过滤。
    """
    data = factor_df.dropna(subset=['momentum', 'volatility']).copy()
    if data.empty:
        return [], data

    data['mom_rank'] = data['momentum'].rank(pct=True)
    data['vol_rank'] = data['volatility'].rank(pct=True)
    data['score'] = (
        g.weak_mom_weight * data['mom_rank']
        + g.weak_lowvol_weight * (1 - data['vol_rank'])
    )
    target = data.sort_values('score', ascending=False).head(g.weak_stock_num)
    return target.index.tolist(), data


# ---------- Step7a 市场暴露控制 ----------
def get_market_exposure(date, weak):
    """
    红利弱势动量模式：总暴露90%；
    正常模式：总暴露85%；红利指数低于120日均线时降到70%防御。
    """
    base = g.weak_exposure if weak else g.total_exposure
    try:
        bench = get_price('000015.XSHG', end_date=date, count=120,
                          fields=['close'], panel=False)
        closes = bench.groupby('time')['close'].last().sort_index()
        if float(closes.iloc[-1]) < float(closes.mean()):
            return min(base, g.defensive_exposure)
    except Exception as e:
        log.warn('120日均线判断失败: %s' % str(e)[:80])
    return base


# ---------- Step7b 核心-卫星权重 ----------
def get_core_satellite_weights(n, exposure):
    """
    排名前2只为核心仓，每只固定 g.core_weight；
    其余为卫星仓，均分剩余暴露。n<=2 时等权。
    返回与选股排序一致的权重列表。
    """
    if n <= 0:
        return []
    if n <= 2:
        return [exposure / n] * n

    core_each = min(g.core_weight, exposure * 0.4)
    remain = exposure - 2 * core_each
    if remain <= 0:  # 极端保护
        core_each = exposure * 0.3
        remain = exposure - 2 * core_each
    sat_each = remain / (n - 2)
    return [core_each, core_each] + [sat_each] * (n - 2)


# ============================================================
# 三、盘前准备 & 交易逻辑
# ============================================================
def prepare_stock_list(context):
    """每日09:00：记录持仓中昨日涨停的股票（收盘封死涨停板）"""
    g.yesterday_limit_up = []
    holdings = [s for s, p in context.portfolio.positions.items()
                if s != g.cash_etf and p.total_amount > 0]
    if not holdings:
        return

    date = context.previous_date
    try:
        df = get_price(holdings, end_date=date, count=1,
                       fields=['close', 'high_limit'], panel=False)
        if df is None or df.empty:
            return
        for code in holdings:
            sub = df[df['code'] == code]
            if sub.empty:
                continue
            close = float(sub['close'].iloc[-1])
            high_limit = float(sub['high_limit'].iloc[-1])
            if high_limit > 0 and close >= high_limit - 0.001:
                g.yesterday_limit_up.append(code)
        if g.yesterday_limit_up:
            log.info('昨日涨停持仓: %s' % ','.join(
                '%s(%s)' % (c, _safe_name(c)) for c in g.yesterday_limit_up))
    except Exception as e:
        log.warn('昨日涨停记录失败: %s' % str(e)[:100])


def sell_cash_etf(context):
    """每月调仓日09:31：卖出全部银华日利，为10:20买入股票释放资金"""
    g.etf_sell_ok = True
    pos = context.portfolio.positions.get(g.cash_etf)
    if pos is None or pos.closeable_amount <= 0:
        return

    cur = get_current_data()[g.cash_etf]
    if cur.paused:
        g.etf_sell_ok = False
        log.warn('银华日利停牌无法卖出，本月停止新增股票买入')
        return

    order = order_target_value(g.cash_etf, 0)
    if order is None or getattr(order, 'filled_amount', 0) <= 0:
        g.etf_sell_ok = False
        log.warn('银华日利卖出失败，本月停止新增股票买入')
    else:
        log.info('银华日利已卖出，释放资金约 %.0f 元' % pos.value)


def my_trade(context):
    """每月1号10:20：先卖后买，按核心-卫星目标权重再平衡"""
    if not g.target_list:
        log.warn('本月目标股票池为空，跳过调仓')
        return

    current_data = get_current_data()
    positions = context.portfolio.positions

    # ---- 1. 先卖出：不在本月目标池，且今日未封死涨停的持仓，全部清仓 ----
    for stock in list(positions.keys()):
        pos = positions[stock]
        if pos.total_amount <= 0 or stock == g.cash_etf:
            continue
        if stock in g.target_list:
            continue

        # 昨日涨停且今日继续封板：不卖，博弈连板延续
        if stock in g.yesterday_limit_up:
            cd = current_data[stock]
            if cd.last_price >= cd.high_limit - 0.001:
                log.info('%s(%s) 继续涨停，保留持仓博弈连板'
                         % (stock, _safe_name(stock)))
                continue

        cd = current_data[stock]
        if cd.paused:
            log.info('%s 停牌，无法卖出，顺延至下一交易日' % stock)
            continue
        if cd.last_price <= cd.low_limit:
            log.info('%s 跌停封单，卖不出，顺延' % stock)
            continue
        order_target_value(stock, 0)
        log.info('调仓卖出 %s(%s)' % (stock, _safe_name(stock)))

    # ---- 2. 银华日利未能释放资金 → 当月停止新增买入 ----
    if not g.etf_sell_ok:
        log.warn('银华日利未成功卖出，本月只卖不买')
        return

    # ---- 3. 计算风险系数（回撤风控结果作用于本次调仓）----
    _refresh_risk_coef(context)
    coef = g.risk_coef
    if coef < 1:
        log.warn('风险避险系数 %.1f，本次调仓整体压缩股票仓位' % coef)

    # ---- 4. 买入/再平衡：目标金额 = 组合总市值 × 目标权重 × 风险系数 ----
    total_value = context.portfolio.total_value
    for stock, weight in zip(g.target_list, g.target_weights):
        target_value = total_value * weight * coef
        safe_order_target_value(context, stock, target_value, current_data)


def safe_order_target_value(context, stock, target_value, current_data=None):
    """
    辅助下单：
    - 停牌 / 涨跌停封板 时跳过；
    - 目标金额不足1手(100股)跳过；
    - 买入资金不够1手跳过，避免无效委托报错。
    """
    if current_data is None:
        current_data = get_current_data()
    cd = current_data[stock]
    if cd.paused or cd.last_price is None or cd.last_price <= 0:
        log.info('跳过 %s：停牌或无有效价格' % stock)
        return

    price = float(cd.last_price)
    pos = context.portfolio.positions.get(stock)
    held = pos.total_amount if pos is not None else 0
    target_shares = int(target_value / price / 100) * 100
    lot_value = price * 100

    # 目标为0股：清仓（需未封死跌停）
    if target_shares <= 0:
        if held > 0 and price > cd.low_limit:
            order_target_value(stock, 0)
            log.info('减仓清仓 %s(%s)' % (stock, _safe_name(stock)))
        return

    delta = target_shares - held

    # 买入/加仓方向
    if delta > 0:
        if price >= cd.high_limit - 0.001:
            log.info('跳过买入 %s(%s)：涨停封板买不进' % (stock, _safe_name(stock)))
            return
        if target_value < lot_value:
            log.info('跳过买入 %s：目标金额%.0f元不足1手(需%.0f元)'
                     % (stock, target_value, lot_value))
            return
        if context.portfolio.available_cash < delta * price:
            # 现金不足1手增量则跳过，不强买，剩余现金收盘进银华日利
            affordable = int(context.portfolio.available_cash / price / 100) * 100
            if affordable <= 0:
                log.info('跳过买入 %s：可用现金不足1手' % stock)
                return
            target_shares = held + affordable
            if target_shares <= held:
                return

    # 卖出/减仓方向需能成交（未封死跌停）
    if delta < 0 and price <= cd.low_limit:
        log.info('跳过减仓 %s：跌停封板卖不出' % stock)
        return

    order_target_value(stock, float(target_shares * price))


# ============================================================
# 四、每日风控
# ============================================================

# ---------- 1. 涨停股单独处理 ----------
def check_limit_up(context):
    """
    每日10:00：检查昨日涨停的持仓股
    - 今日打开涨停（现价<涨停价）：立即清仓止盈
    - 继续封板：保留持仓（哪怕它不在本月选股池）
    """
    if not g.yesterday_limit_up:
        return
    current_data = get_current_data()
    for stock in g.yesterday_limit_up:
        pos = context.portfolio.positions.get(stock)
        if pos is None or pos.total_amount <= 0:
            continue
        cd = current_data[stock]
        if cd.paused or cd.last_price is None:
            continue
        if cd.last_price < cd.high_limit - 0.001:
            if cd.last_price > cd.low_limit:
                order_target_value(stock, 0)
                log.info('涨停开板止盈 %s(%s) 卖出价%.2f'
                         % (stock, _safe_name(stock), cd.last_price))
        else:
            log.info('%s(%s) 继续封板，继续持有'
                     % (stock, _safe_name(stock)))


# ---------- 2/3. 个股止损 + 大盘趋势止损 ----------
def stoploss_stocks(context):
    """每日14:50，按 g.stoploss_mode 执行：1个股 / 2大盘 / 3联合"""
    current_data = get_current_data()
    stock_holdings = [s for s, p in context.portfolio.positions.items()
                      if s != g.cash_etf and p.total_amount > 0]
    if not stock_holdings:
        return

    # 模式1/3：个股固定止损，现价低于成本价85%（浮亏≥15%）清仓
    if g.stoploss_mode in (1, 3):
        for stock in stock_holdings:
            pos = context.portfolio.positions[stock]
            cd = current_data[stock]
            if cd.paused or cd.last_price is None or pos.avg_cost <= 0:
                continue
            pnl_ratio = cd.last_price / pos.avg_cost - 1
            if pnl_ratio <= -g.individual_stoploss:
                if cd.last_price > cd.low_limit:
                    order_target_value(stock, 0)
                    log.warn('个股止损 %s(%s) 浮亏%.1f%% 清仓'
                             % (stock, _safe_name(stock), pnl_ratio * 100))

    # 模式2/3：上证指数成分股当日平均跌幅≥5%，全部清股票
    if g.stoploss_mode in (2, 3):
        avg_pct = get_market_avg_change(context)
        if avg_pct is not None:
            if avg_pct <= g.market_crash_avg:
                log.warn('大盘趋势止损：上证指数成分股平均跌幅 %.2f%%，清空全部股票'
                         % (avg_pct * 100))
                for stock in stock_holdings:
                    cd = current_data[stock]
                    if cd.paused or cd.last_price <= cd.low_limit:
                        continue
                    order_target_value(stock, 0)


def get_market_avg_change(context):
    """上证指数成分股当日等权平均涨跌幅（月频缓存成分股列表）"""
    today = context.current_dt.date()
    month_key = (today.year, today.month)
    if g.index_members is None or g.index_members_month != month_key:
        try:
            g.index_members = get_index_stocks(g.market_index, date=today)
            g.index_members_month = month_key
        except Exception as e:
            log.warn('上证指数成分股获取失败: %s' % str(e)[:80])
            return None
    if not g.index_members:
        return None

    try:
        df = get_price(g.index_members, end_date=context.current_dt, count=2,
                       fields=['close'], panel=False)
        if df is None or df.empty:
            return None
        close = df.pivot(index='time', columns='code',
                         values='close').sort_index()
        pct = close.iloc[-1] / close.iloc[-2] - 1
        pct = pct.replace([np.inf, -np.inf], np.nan).dropna()
        if len(pct) == 0:
            return None
        return float(pct.mean())
    except Exception as e:
        log.warn('大盘平均涨跌幅计算失败: %s' % str(e)[:80])
        return None


# ---------- 4. 组合整体回撤风控（高水位线）----------
def check_portfolio_drawdown(context):
    """
    每日14:40：
    - 净值创高 → 更新高水位线
    - 回撤≥20%：全部股票减半(保留50%)，进入避险模式
    - 回撤≥22%：风险系数0.4（20%~22%为0.5）
    - 解除避险：回撤≤12% ；或 避险满60交易日且红利指数站回120日均线上方
    避险状态持久化到json，模拟盘重启不丢失；回测仅内存，不跨回测污染。
    """
    total = context.portfolio.total_value
    if total > g.high_water_mark:
        g.high_water_mark = total
    drawdown = 1 - total / g.high_water_mark if g.high_water_mark > 0 else 0

    if not g.risk_mode:
        if drawdown >= g.dd_halve:
            g.risk_mode = True
            g.risk_days = 0
            log.warn('组合回撤 %.2f%% ≥20%%，全部股票减半，进入避险模式'
                     % (drawdown * 100))
            current_data = get_current_data()
            for stock, pos in list(context.portfolio.positions.items()):
                if stock == g.cash_etf or pos.total_amount <= 0:
                    continue
                cd = current_data[stock]
                if cd.paused or cd.last_price <= cd.low_limit:
                    continue
                order_target_value(stock, pos.value * 0.5)
    else:
        g.risk_days += 1
        above_ma120 = _bench_above_ma120(context.previous_date)
        cond_dd = drawdown <= g.dd_release
        cond_time = (g.risk_days >= g.risk_hold_days) and above_ma120
        if cond_dd or cond_time:
            log.info('解除避险模式（回撤%.2f%%，避险%d交易日，指数在120日线上=%s）'
                     % (drawdown * 100, g.risk_days, above_ma120))
            g.risk_mode = False
            g.risk_days = 0

    _refresh_risk_coef(context, drawdown)
    _save_risk_state(context)


def _refresh_risk_coef(context, drawdown=None):
    """按当前回撤更新调仓风险系数：≥22%→0.4，≥20%→0.5，否则1"""
    if drawdown is None:
        drawdown = 0.0
        if g.high_water_mark > 0:
            drawdown = 1 - context.portfolio.total_value / g.high_water_mark
    if drawdown >= g.dd_deeper:
        g.risk_coef = 0.4
    elif drawdown >= g.dd_halve:
        g.risk_coef = 0.5
    else:
        g.risk_coef = 1.0


def _bench_above_ma120(date):
    """红利指数收盘是否站在120日均线上方"""
    try:
        bench = get_price('000015.XSHG', end_date=date, count=120,
                          fields=['close'], panel=False)
        closes = bench.groupby('time')['close'].last().sort_index()
        return bool(closes.iloc[-1] >= closes.mean())
    except Exception:
        return False


# ============================================================
# 五、现金管理（银华日利）
# ============================================================
def park_idle_cash(context):
    """
    每日14:55：账户闲置现金扣除少量备用金后，自动买入银华日利；
    不足1手(约1万元)则不操作。月度调仓日开盘已先卖出银华日利释放资金。
    """
    invest_cash = context.portfolio.available_cash - g.reserve_cash
    if invest_cash <= 0:
        return

    cd = get_current_data()[g.cash_etf]
    if cd.paused or cd.last_price is None or cd.last_price <= 0:
        return
    if invest_cash < cd.last_price * 100:
        return

    order = order_value(g.cash_etf, invest_cash)
    if order is not None and getattr(order, 'filled_amount', 0) > 0:
        log.info('闲置现金 %.0f 元买入银华日利' % invest_cash)


# ============================================================
# 六、风控状态持久化（模拟盘json / 回测不落盘）
# ============================================================
def _save_risk_state(context):
    if not g.persist_state:
        return
    state = {
        'high_water_mark': float(g.high_water_mark),
        'risk_mode': bool(g.risk_mode),
        'risk_days': int(g.risk_days),
    }
    try:
        write_file(g.state_file, json.dumps(state))
    except Exception as e:
        log.warn('风控状态保存失败: %s' % str(e)[:80])


def _load_risk_state(context):
    try:
        content = read_file(g.state_file)
        state = json.loads(content)
        g.high_water_mark = max(
            float(state.get('high_water_mark', context.portfolio.total_value)),
            context.portfolio.total_value
        )
        g.risk_mode = bool(state.get('risk_mode', False))
        g.risk_days = int(state.get('risk_days', 0))
        log.info('加载风控状态: 高水位%.2f 避险模式=%s 避险天数=%d'
                 % (g.high_water_mark, g.risk_mode, g.risk_days))
    except Exception:
        g.high_water_mark = context.portfolio.total_value
        g.risk_mode = False
        g.risk_days = 0


# ============================================================
# 七、工具函数
# ============================================================
def _safe_name(code):
    """获取股票名称，失败时返回代码本身"""
    try:
        return get_security_info(code).display_name
    except Exception:
        return code
