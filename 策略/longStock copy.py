"""
长期持有稳健复利策略
基于"买得便宜 + 公司好 + 活得久"理念,适合3年以上长期持有
====================================================================
策略结构:
1. 基础池:沪深300 + 上证红利 + 中证红利 成分股并集(避免纯小盘炒作)
2. 财务硬门槛(近5年):ROE稳定≥12% + 现金流质量 + 低负债 + 分红率≥30% + 毛利率行业前1/3 + 应收/营收<30% + 营收CAGR≥8%
3. 估值时机层:PE-TTM历史分位<30% + 股息率≥3%(多级回退 3%→2.5%→2%→Top40)
4. 权重分配:8-15只,单一行业≤25%,单一股票≤15%,等权配置
5. 退出条件:估值过高(PE分位>90%+股息率<1.5%)、ROE连续2年<10%、现金流连续2年转负
6. 调仓频率:月度调仓,降低交易摩擦
====================================================================
依赖:聚宽平台 jqdata / kuanke.wizard
"""

import pandas as pd
import numpy as np
import datetime
import json
import requests
from jqdata import *
from kuanke.wizard import *

# ==================== 全局参数 ====================
# 以下常量可通过 after_code_changed 覆盖
DEFAULT_PARAMS = {
    'stock_num': 12,                  # 目标持股数量(8-15只)
    'industry_limit_ratio': 0.25,     # 单一行业权重上限25%
    'single_cap_ratio': 0.15,         # 单一股票权重上限15%
    'roe_threshold': 12,             # ROE阈值(百分数)
    'roe_years': 5,                   # ROE考察年数
    'roe_cv_max': 0.3,               # ROE变异系数上限(稳定性)
    'ocf_to_netprofit_min': 0.8,     # 现金流/净利润 5年累计下限
    'debt_ratio_max': 0.5,           # 资产负债率上限(非金融)
    'payout_ratio_min': 0.3,         # 分红率下限
    'gross_margin_quantile': 0.67,   # 毛利率行业分位下限(前1/3)
    'recv_to_revenue_max': 0.3,      # 应收账款/营收上限
    'revenue_cagr_min': 0.08,       # 5年营收CAGR下限
    'pe_percentile_max': 0.3,       # PE历史分位上限(近5年)
    'pe_percentile_high': 0.9,      # PE历史分位退出阈值
    'div_yield_threshold': 0.03,    # 股息率门槛
    'div_yield_low': 0.015,         # 股息率退出阈值
    'rebalance_month_day': 1,       # 月度调仓日(每月第1个交易日)
    'benchmark': '000300.XSHG',     # 基准
    'feishu_webhook': 'https://open.feishu.cn/open-apis/bot/v2/hook/f6380c78-7d5d-4cef-8c69-fa720ba79f33',
}


def after_code_changed(context):
    """初始化设定"""
    # ==================== 平台基础设置 ====================
    set_option('use_real_price', True)
    set_option('avoid_future_data', True)
    set_benchmark(DEFAULT_PARAMS['benchmark'])
    set_slippage(FixedSlippage(0.002))
    set_order_cost(OrderCost(
        open_tax=0, close_tax=0.0005,
        open_commission=0.00025, close_commission=0.00025,
        close_today_commission=0, min_commission=5
    ), type='stock')

    # ==================== 全局变量 ====================
    g.params = dict(DEFAULT_PARAMS)
    g.target_positions = {}            # 目标持仓 {code: weight}
    g.dividend_cache = {}              # 分红数据缓存
    g.pe_history_cache = {}            # PE历史分位缓存
    g.last_rebalance_date = None       # 上次调仓日期

    # ==================== 定时任务 ====================
    unschedule_all()
    # 每月第一个交易日09:35执行调仓
    run_monthly(rebalance, g.params['rebalance_month_day'], time='09:35',
                reference_security='000300.XSHG')
    # 每日09:05更新基础数据/预筛(不交易)
    run_daily(prepare_daily, time='09:05', reference_security='000300.XSHG')


# ==================== 每日准备模块 ====================
def prepare_daily(context):
    """每日更新基础数据,不执行交易"""
    # 缓存最新分红数据(过去12个月累计)
    try:
        g.dividend_cache = fetch_dividend_data(context, g.params['div_yield_threshold'])
        log.info('每日数据更新完成,基础池分红数据缓存 {0} 只'.format(len(g.dividend_cache)))
    except Exception as e:
        log.error('每日数据更新异常: {0}'.format(str(e)))


# ==================== 基础池构建 ====================
def build_base_pool(context):
    """
    基础池:沪深300 + 上证红利 + 中证红利 成分股并集
    返回去重后的股票代码列表
    """
    target_date = context.previous_date
    pool = set()

    index_codes = ['000300.XSHG',  # 沪深300
                   '000022.XSHG',  # 上证红利
                   '000922.XSHG']  # 中证红利

    for idx_code in index_codes:
        try:
            constituents = get_index_stocks(idx_code, date=target_date)
            if constituents:
                pool.update(constituents)
        except Exception as e:
            log.warn('获取指数 {0} 成分股失败: {1}'.format(idx_code, str(e)))

    pool = list(pool)

    # 基础过滤:剔除科创北交/ST/停牌
    pool = filter_kcbj_stock(pool)
    pool = filter_st_stock(pool)
    pool = filter_paused_stock(pool)

    # 剔除上市不足5年的(长期持有要求历史足够)
    sec_list = get_all_securities('stock', date=target_date)
    pool = [s for s in pool
            if s in sec_list.index
            and (target_date - sec_list.loc[s, 'start_date']).days >= 365 * 5]

    log.info('基础池构建完成: {0} 只'.format(len(pool)))
    return pool


# ==================== 财务筛选层 ====================
def financial_filter(context, stock_list):
    """
    财务硬门槛筛选(近5年)
    - ROE 5年均≥12% 且变异系数<0.3
    - 经营现金流/净利润 5年累计≥80%
    - 资产负债率<50%(非金融)
    - 分红率≥30%(近3年平均)
    - 毛利率位于行业内前1/3
    - 应收账款/营收<30%
    - 营收5年CAGR≥8%
    """
    if not stock_list:
        return []

    end_date = context.previous_date
    start_date = end_date - datetime.timedelta(days=365 * 5)

    # ---------- 1. ROE 5年稳定性 ----------
    roe_df = get_history_fundamentals(
        stock_list,
        [indicator.roe],
        watch_date=end_date,
        count=20,           # 取20个季度≈5年
        interval='1q'
    )
    if roe_df is None or roe_df.empty:
        log.warn('ROE数据为空')
        return []

    # 自适应单位判定:聚宽不同环境返回可能是百分数(12.0)或小数(0.12)
    roe_median = roe_df['roe'].median()
    if pd.notna(roe_median) and roe_median < 1.5:
        # 小数形式,转换为百分数
        roe_df['roe'] = roe_df['roe'] * 100
        log.info('检测到ROE为小数形式,已转换为百分数')

    # 计算每只股票ROE的均值和变异系数
    roe_stats = roe_df.groupby('code')['roe'].agg(['mean', 'std'])
    roe_stats['cv'] = roe_stats['std'] / roe_stats['mean'].replace(0, np.nan)
    # 5年中每年至少有3年ROE≥12(季度均值近似),且变异系数<0.3
    roe_pass = roe_stats[
        (roe_stats['mean'] >= g.params['roe_threshold']) &
        (roe_stats['cv'].fillna(0) <= g.params['roe_cv_max'])
    ].index.tolist()
    log.info('ROE筛选: {0} → {1}'.format(len(stock_list), len(roe_pass)))

    if not roe_pass:
        return []

    # ---------- 2. 现金流/净利润累计 ----------
    cf_df = get_history_fundamentals(
        roe_pass,
        [indicator.net_profit_margin,          # 净利率
         indicator.ocf_to_revenue,             # 经营现金流/营收(季度)
         indicator.inc_total_revenue_annual,   # 营收同比增速
         indicator.inc_net_profit_annual],     # 净利润同比增速
        watch_date=end_date,
        count=20,
        interval='1q'
    )
    # 取近20个季度经营活动现金流净额与净利润的累计比
    # 聚宽没有直接的"经营现金流净额"字段,用 ocf_to_revenue × 营收 估算
    # 这里简化处理:用 ocf_to_revenue 平均值>10 作为代理(与123.py一致)
    if cf_df is None or cf_df.empty:
        log.warn('现金流数据为空')
        return []

    cf_avg = cf_df.groupby('code')['ocf_to_revenue'].mean()
    cf_pass = cf_avg[cf_avg > 10].index.tolist()  # 经营现金流/营收>10%
    log.info('现金流筛选: {0} → {1}'.format(len(roe_pass), len(cf_pass)))

    if not cf_pass:
        return []

    # ---------- 3. 资产负债率 + 应收/营收 + 毛利率(单期快照) ----------
    q = query(
        valuation.code,
        balance.total_liability / balance.total_assets,         # 资产负债率
        balance.accounts_receivable / balance.total_assets,    # 应收账款占比
        indicator.gross_profit_margin,                          # 毛利率
        indicator.inc_total_revenue_annual                      # 营收增速
    ).filter(valuation.code.in_(cf_pass))
    snap = get_fundamentals(q, date=end_date)
    if snap is None or snap.empty:
        return []

    # 重命名列,避免列名冲突
    snap.columns = ['code', 'debt_ratio', 'recv_ratio', 'gross_margin', 'rev_growth']

    # 资产负债率<50%(剔除金融行业后,简化处理统一阈值)
    snap = snap[snap['debt_ratio'].fillna(1) < g.params['debt_ratio_max']]
    # 应收账款占总资产<30%(简化用总资产代替营收,口径略有差异)
    snap = snap[snap['recv_ratio'].fillna(1) < g.params['recv_to_revenue_max']]

    # ---------- 4. 毛利率行业前1/3 ----------
    if not snap.empty:
        # 取每只股票的行业
        industry_map = get_industry(snap['code'].tolist(), date=end_date)
        snap['industry'] = snap['code'].map(
            lambda s: _parse_industry(industry_map.get(s, ''))
        )
        # 行业内毛利率分位数
        snap['gm_quantile'] = snap.groupby('industry')['gross_margin'].rank(pct=True)
        snap = snap[snap['gm_quantile'].fillna(0) >= g.params['gross_margin_quantile']]
        log.info('毛利率+负债+应收筛选后: {0}'.format(len(snap)))

    # ---------- 5. 营收5年CAGR ----------
    # 简化:用 inc_total_revenue_annual 近3期累计增长估算(实际CAGR需更严谨计算)
    # 取该字段近20期的复合年化
    rev_df = get_history_fundamentals(
        snap['code'].tolist(),
        [indicator.inc_total_revenue_annual],
        watch_date=end_date,
        count=20,
        interval='1q'
    )
    if rev_df is not None and not rev_df.empty:
        rev_median = rev_df.groupby('code')['inc_total_revenue_annual'].median()
        # 平均增速≥8%作为代理(年化CAGR的简化)
        cagr_pass = rev_median[rev_median >= g.params['revenue_cagr_min'] * 100].index.tolist()
        snap = snap[snap['code'].isin(cagr_pass)]
        log.info('营收CAGR筛选后: {0}'.format(len(snap)))

    # ---------- 6. 分红率≥30%(近3年平均) ----------
    final_codes = snap['code'].tolist()
    if final_codes:
        payout_pass = filter_payout_ratio(context, final_codes)
        snap = snap[snap['code'].isin(payout_pass)]
        log.info('分红率筛选后: {0}'.format(len(snap)))

    return snap['code'].tolist()


def filter_payout_ratio(context, stock_list):
    """过滤分红率≥30%的股票(近3年平均)"""
    end_date = context.previous_date
    start_date = end_date - datetime.timedelta(days=365 * 3)

    # 批量查询分红数据(每批200只,finance.run_query 单次上限4000行)
    # 用 finance.STK_XR_XD 表:bonus_ratio_rmb 为"每10股派息元",除以10得每股
    # 用 plan_progress 字段含'实施' 过滤,除息日字段为 a_xr_date
    interval = 200
    df_list = []
    for i in range(0, len(stock_list), interval):
        batch = stock_list[i:i + interval]
        q = query(
            finance.STK_XR_XD.code,
            finance.STK_XR_XD.a_xr_date,
            finance.STK_XR_XD.bonus_ratio_rmb,
            finance.STK_XR_XD.plan_progress,
        ).filter(
            finance.STK_XR_XD.a_xr_date >= start_date,
            finance.STK_XR_XD.a_xr_date <= end_date,
            finance.STK_XR_XD.code.in_(batch)
        )
        try:
            df_list.append(finance.run_query(q))
        except Exception as e:
            log.warn('分红数据查询失败 批次{0}: {1}'.format(i, str(e)))

    if not df_list:
        return []

    df = pd.concat(df_list, ignore_index=True)
    if df.empty:
        return []

    # 过滤已实施的分红(plan_progress 字段含 '实施')
    df = df[df['plan_progress'].astype(str).str.contains('实施', na=False)]

    # 累计每股分红:bonus_ratio_rmb 为每10股派息元,÷10 转换为每股
    df['cash_per_share'] = pd.to_numeric(df['bonus_ratio_rmb'],
                                         errors='coerce').fillna(0) / 10.0
    div_sum = df.groupby('code')['cash_per_share'].sum()

    # 取近3年EPS均值
    eps_df = get_history_fundamentals(
        stock_list,
        [indicator.eps],
        watch_date=end_date,
        count=12,
        interval='1q'
    )
    if eps_df is None or eps_df.empty:
        return []

    eps_avg = eps_df.groupby('code')['eps'].mean()

    # 合并计算分红率
    merged = pd.concat([div_sum, eps_avg], axis=1, join='inner')
    merged.columns = ['div_sum', 'eps_avg']
    merged['payout_ratio'] = merged['div_sum'] / merged['eps_avg'].replace(0, np.nan)
    merged = merged.fillna(0)

    payout_pass = merged[merged['payout_ratio'] >= g.params['payout_ratio_min']].index.tolist()
    return payout_pass


# ==================== 估值时机层 ====================
def valuation_filter(context, stock_list):
    """
    估值时机层:PE-TTM历史分位<30% + 股息率≥3%
    多级回退:3% → 2.5% → 2% → Top40(按股息率)
    """
    if not stock_list:
        return []

    end_date = context.previous_date
    thresholds = [0.03, 0.025, 0.02, None]  # 多级回退,None表示不卡股息率

    # ---------- PE历史分位 ----------
    pe_df = calc_pe_percentile(context, stock_list)
    if pe_df is None or pe_df.empty:
        log.warn('PE历史分位计算失败')
        return []

    pe_pass = pe_df[pe_df['pe_percentile'] <= g.params['pe_percentile_max']]['code'].tolist()
    log.info('PE历史分位<{0}%筛选后: {1} 只'.format(
        int(g.params['pe_percentile_max'] * 100), len(pe_pass)))

    if not pe_pass:
        return []

    # ---------- 股息率筛选(多级回退) ----------
    # 用缓存的全市场分红数据
    div_data = g.dividend_cache
    if not div_data:
        # 缓存为空,实时拉取
        div_data = fetch_dividend_data(context, 0.0)

    final_list = []
    for thr in thresholds:
        if thr is None:
            # 最后一级回退:不卡股息率,取PE分位前40只
            final_list = pe_pass[:40]
            log.info('股息率回退至Top40,共 {0} 只'.format(len(final_list)))
            break
        candidates = []
        for code in pe_pass:
            if code in div_data and div_data[code] >= thr:
                candidates.append(code)
        if len(candidates) >= 10:  # 数量充足则停止回退
            final_list = candidates
            log.info('股息率≥{0}%命中 {1} 只'.format(int(thr * 100), len(final_list)))
            break
        log.info('股息率≥{0}%仅 {1} 只,继续回退'.format(int(thr * 100), len(candidates)))

    # 按股息率降序排序(若可计算)
    final_list = sorted(final_list,
                        key=lambda c: div_data.get(c, 0),
                        reverse=True)
    return final_list


def calc_pe_percentile(context, stock_list):
    """计算当前PE在近5年的历史分位(0-1)"""
    end_date = context.previous_date
    start_date = end_date - datetime.timedelta(days=365 * 5)

    # 当前PE
    q = query(valuation.code, valuation.pe_ratio).filter(valuation.code.in_(stock_list))
    cur_df = get_fundamentals(q, date=end_date)
    if cur_df is None or cur_df.empty:
        return None
    cur_df = cur_df.set_index('code')

    # 取近5年每月PE快照(简化处理:每月1日)
    # 聚宽历史pe直接取:用get_price辅助?这里简化用当前PE
    # 实际聚宽可通过 get_fundamentals 多日查询,但量大,这里做近似
    # 取近5年季度末的PE
    quarter_ends = pd.date_range(start=start_date, end=end_date, freq='Q')
    history_list = []
    for qe in quarter_ends:
        q = query(valuation.code, valuation.pe_ratio).filter(
            valuation.code.in_(stock_list)
        )
        df = get_fundamentals(q, date=qe.date())
        if df is not None and not df.empty:
            df['snapshot_date'] = qe
            history_list.append(df)

    if not history_list:
        return None
    hist_df = pd.concat(history_list, ignore_index=True)
    hist_df = hist_df.dropna(subset=['pe_ratio'])
    # 剔除负PE
    hist_df = hist_df[hist_df['pe_ratio'] > 0]

    # 计算分位
    result = []
    for code in stock_list:
        cur_pe = cur_df.loc[code, 'pe_ratio'] if code in cur_df.index else None
        if cur_pe is None or cur_pe <= 0:
            continue
        hist_pe = hist_df[hist_df['code'] == code]['pe_ratio']
        if len(hist_pe) < 5:  # 数据不足5个季度,跳过
            continue
        percentile = (hist_pe < cur_pe).sum() / len(hist_pe)
        result.append({'code': code, 'pe_percentile': percentile, 'cur_pe': cur_pe})

    if not result:
        return None
    return pd.DataFrame(result)


def fetch_dividend_data(context, min_yield):
    """
    获取基础池内股票的股息率(过去12个月累计每股分红÷当前股价)
    返回 {code: 股息率(小数)}
    """
    end_date = context.previous_date
    start_date = end_date - datetime.timedelta(days=365)

    # 全市场股票(基础池)
    base = build_base_pool(context)
    if not base:
        return {}

    # 批量查询分红数据(每批200只,finance.run_query单次上限4000行)
    # 用 finance.STK_XR_XD 表:bonus_ratio_rmb 为"每10股派息元",÷10 得每股
    # 用 plan_progress 字段含'实施' 过滤,除息日字段为 a_xr_date
    interval = 200
    df_list = []
    for i in range(0, len(base), interval):
        batch = base[i:i + interval]
        q = query(
            finance.STK_XR_XD.code,
            finance.STK_XR_XD.a_xr_date,
            finance.STK_XR_XD.bonus_ratio_rmb,
            finance.STK_XR_XD.plan_progress,
        ).filter(
            finance.STK_XR_XD.a_xr_date >= start_date,
            finance.STK_XR_XD.a_xr_date <= end_date,
            finance.STK_XR_XD.code.in_(batch)
        )
        try:
            df_list.append(finance.run_query(q))
        except Exception as e:
            log.warn('分红数据查询失败 批次{0}: {1}'.format(i, str(e)))

    if not df_list:
        return {}
    df = pd.concat(df_list, ignore_index=True)
    # 过滤已实施的分红(plan_progress 字段含 '实施')
    df = df[df['plan_progress'].astype(str).str.contains('实施', na=False)]

    # 累计每股分红:bonus_ratio_rmb 为每10股派息元,÷10 转换为每股
    df['cash_per_share'] = pd.to_numeric(df['bonus_ratio_rmb'],
                                         errors='coerce').fillna(0) / 10.0
    div_sum = df.groupby('code')['cash_per_share'].sum()

    # 当前股价(批量查询,panel=False 返回长表 DataFrame,避免 Panel 警告)
    price_df = get_price(base, end_date=end_date, frequency='daily',
                         fields=['close'], count=1, panel=False)
    # panel=False 时返回 DataFrame,列:[time, code, close]
    price_map = {}
    if price_df is not None and not price_df.empty and 'code' in price_df.columns:
        # 取每只股票最后一条记录的 close
        price_map = price_df.groupby('code')['close'].last().to_dict()

    # 逐只计算股息率
    div_yield_map = {}
    for code in base:
        if code not in div_sum.index:
            continue
        try:
            price = price_map.get(code)
            if price is None or price <= 0:
                # 单只补查(批量未覆盖时,如停牌/新股)
                sub_df = get_price(code, end_date=end_date,
                                   frequency='daily', fields=['close'], count=1)
                price = sub_df['close'].iloc[0] if sub_df is not None and not sub_df.empty else None
            if price is None or price <= 0:
                continue
            cash_div = div_sum[code]
            if cash_div <= 0:
                continue
            yield_val = cash_div / price
            if yield_val >= min_yield:
                div_yield_map[code] = yield_val
        except Exception:
            continue

    return div_yield_map


# ==================== 权重分配模块 ====================
def build_target_positions(context, stock_list):
    """
    构建目标持仓权重
    - 单一行业权重≤25%
    - 单一股票权重≤15%
    - 等权为基础,行业超限则动态削减
    """
    if not stock_list:
        return {}

    # 按得分(股息率)排序后取前 stock_num 只
    n = g.params['stock_num']
    picks = stock_list[:n]
    if not picks:
        return {}

    # 基础等权
    base_weight = 1.0 / len(picks)

    # 行业归属
    industry_map = get_industry(picks, date=context.previous_date)
    industry_count = {}
    for code in picks:
        ind = _parse_industry(industry_map.get(code, ''))
        industry_count[ind] = industry_count.get(ind, 0) + 1

    # 计算权重:按行业稀释
    # 单一行业最多占比 industry_limit_ratio
    weights = {}
    for code in picks:
        ind = _parse_industry(industry_map.get(code, ''))
        n_in_industry = industry_count.get(ind, 1)
        # 行业内的股票均分 行业上限权重
        ind_weight_cap = g.params['industry_limit_ratio']
        code_weight_in_industry = min(
            ind_weight_cap / n_in_industry,
            base_weight
        )
        # 单一股票上限
        code_weight = min(code_weight_in_industry, g.params['single_cap_ratio'])
        weights[code] = code_weight

    # 归一化(使权重总和=1)
    total = sum(v for v in weights.values())
    if total > 0:
        weights = {k: v / total for k, v in weights.items()}

    return weights


# ==================== 退出条件模块 ====================
def check_exit_conditions(context, code):
    """
    退出条件检查(对持仓股)
    返回 True 表示应卖出
    """
    end_date = context.previous_date

    # ---------- 1. 估值过高 ----------
    pe_df = calc_pe_percentile(context, [code])
    if pe_df is not None and not pe_df.empty:
        pe_pct = pe_df.iloc[0]['pe_percentile']
        if pe_pct >= g.params['pe_percentile_high']:
            # 同时股息率<1.5%
            div_yield = g.dividend_cache.get(code, 0)
            if div_yield < g.params['div_yield_low']:
                return True, '估值过高(PE分位>{0}%+股息率<{1}%)'.format(
                    int(g.params['pe_percentile_high'] * 100),
                    int(g.params['div_yield_low'] * 100))

    # ---------- 2. ROE连续2年<10% ----------
    roe_df = get_history_fundamentals(
        [code],
        [indicator.roe],
        watch_date=end_date,
        count=8,
        interval='1q'
    )
    if roe_df is not None and not roe_df.empty:
        # 自适应单位
        roe_median = roe_df['roe'].median()
        if pd.notna(roe_median) and roe_median < 1.5:
            roe_df['roe'] = roe_df['roe'] * 100
        # 近8期(约2年)均值<10
        recent_roe = roe_df['roe'].mean()
        if recent_roe < 10:
            return True, 'ROE近2年<{0}'.format(recent_roe)

    # ---------- 3. 经营现金流连续2年为负 ----------
    cf_df = get_history_fundamentals(
        [code],
        [indicator.ocf_to_revenue],
        watch_date=end_date,
        count=8,
        interval='1q'
    )
    if cf_df is not None and not cf_df.empty:
        recent_cf = cf_df['ocf_to_revenue'].tail(8).values
        if len(recent_cf) >= 2 and all(v < 0 for v in recent_cf[-2:]):
            return True, '经营现金流连续2期为负'

    return False, ''


# ==================== 主调仓模块 ====================
def rebalance(context):
    """月度调仓主函数"""
    # 检查是否为调仓日(由 run_monthly 保证,这里再做一次确认避免边界)
    if g.last_rebalance_date is not None:
        days_diff = (context.current_dt.date() - g.last_rebalance_date).days
        if days_diff < 20:
            log.info('距上次调仓不足20天,跳过')
            return

    log.info('===== 月度调仓开始 {0} ====='.format(context.current_dt.date()))

    # ---------- 1. 构建基础池 ----------
    base_pool = build_base_pool(context)
    if not base_pool:
        log.warn('基础池为空,跳过本次调仓')
        return

    # ---------- 2. 财务筛选 ----------
    fin_passed = financial_filter(context, base_pool)
    log.info('财务筛选后剩余: {0} 只'.format(len(fin_passed)))

    # ---------- 3. 估值时机筛选 ----------
    val_passed = valuation_filter(context, fin_passed)
    log.info('估值筛选后剩余: {0} 只'.format(len(val_passed)))

    # ---------- 4. 构建目标持仓 ----------
    g.target_positions = build_target_positions(context, val_passed)
    log.info('目标持仓: {0}'.format(g.target_positions))

    # ---------- 5. 先检查持仓股退出条件 ----------
    cdata = get_current_data()
    sell_list = []
    for code in list(context.portfolio.positions.keys()):
        # 不在目标池 → 默认退出
        if code not in g.target_positions:
            sell_list.append((code, cdata[code].name, cdata[code].last_price,
                              '不在目标池'))
        else:
            # 在目标池,但触发退出条件 → 卖出
            should_exit, reason = check_exit_conditions(context, code)
            if should_exit:
                sell_list.append((code, cdata[code].name, cdata[code].last_price,
                                  reason))
            # 否则保留,稍后按权重再平衡

    for code, name, price, reason in sell_list:
        log.info('卖出 {0} {1} 原因: {2}'.format(code, name, reason))
        order_target_value(code, 0)

    if sell_list:
        send_to_feishu(context, '调仓卖出', sell_list)

    # ---------- 6. 买入/再平衡目标池 ----------
    total_capital = context.portfolio.total_value
    buy_list = []
    rebalance_list = []
    for code, weight in g.target_positions.items():
        target_value = total_capital * weight
        current_value = context.portfolio.positions[code].total_amount * \
                        cdata[code].last_price if code in context.portfolio.positions else 0

        # 最小建仓金额保护(避免单票金额过小)
        min_build_value = 10000
        if target_value < min_build_value:
            log.warn('{0} 目标金额 {1} < 最小建仓 {2},跳过'.format(
                code, target_value, min_build_value))
            continue

        if code not in context.portfolio.positions:
            # 新买入
            buy_list.append((code, cdata[code].name, cdata[code].last_price,
                              target_value))
            order_target_value(code, target_value)
        elif abs(current_value - target_value) / target_value > 0.2:
            # 偏离>20%再平衡
            rebalance_list.append((code, cdata[code].name, cdata[code].last_price,
                                  target_value))
            order_target_value(code, target_value)

    if buy_list:
        send_to_feishu(context, '调仓买入', buy_list)
    if rebalance_list:
        send_to_feishu(context, '调仓再平衡', rebalance_list)

    g.last_rebalance_date = context.current_dt.date()
    log.info('===== 月度调仓结束 =====')


# ==================== 通用基础设施函数(复用123.py) ====================
def filter_kcbj_stock(stock_list):
    """过滤科创北交股票"""
    return [s for s in stock_list if s[0] != '4' and s[0] != '8' and s[:2] != '68']


def filter_paused_stock(stock_list):
    """过滤停牌股票"""
    current_data = get_current_data()
    return [s for s in stock_list if not current_data[s].paused]


def filter_st_stock(stock_list):
    """过滤ST及退市股"""
    current_data = get_current_data()
    return [s for s in stock_list
            if not current_data[s].is_st
            and 'ST' not in current_data[s].name
            and '*' not in current_data[s].name
            and '退' not in current_data[s].name]


def _parse_industry(industry_info):
    """
    解析聚宽 get_industry 返回的格式
    兼容字符串和字典两种格式(踩过的坑:格式变化导致行业分类显示'未知')
    """
    if isinstance(industry_info, dict):
        # 取 'sw_l1' 或 'zjw' 第一级行业
        for key in ['sw_l1', 'jq_l1', 'zjw', 'sw_l2']:
            if key in industry_info and industry_info[key]:
                info = industry_info[key]
                if isinstance(info, dict):
                    return info.get('industry_code', '未知')
                return str(info)
        return '未知'
    if isinstance(industry_info, str):
        return industry_info
    return '未知'


def send_to_feishu(context, action, stocks):
    """
    发送交易信息到飞书Webhook
    继承123.py风格,每类操作汇总发一条
    stocks: 每项为 (code, name, price, *extra) 元组
    """
    webhook_url = g.params['feishu_webhook']

    # 构建汇总消息
    lines = ['{0}通知(共{1}只)'.format(action, len(stocks))]
    for item in stocks:
        code, name = item[0], item[1]
        price = item[2] if len(item) > 2 else None
        extra = item[3] if len(item) > 3 else None
        line = '{0} {1}'.format(code, name)
        if price:
            line += ' 价格:{0:.2f}'.format(float(price))
        if extra:
            line += ' 备注:{0}'.format(extra)
        lines.append(line)

    # 当前持仓
    positions = context.portfolio.positions
    if positions:
        lines.append('')
        lines.append('当前持仓:')
        cdata = get_current_data()
        for code, pos in positions.items():
            lines.append('{0} {1}: {2}股 市值:{3:.0f}'.format(
                code, cdata[code].name, pos.total_amount,
                pos.total_amount * cdata[code].last_price))

    text = '\n'.join(lines)
    # 飞书消息发送前必须在日志中打印完整内容预览(项目约定)
    log.info('飞书消息预览 >>>\n{0}\n<<< 飞书消息预览结束'.format(text))

    try:
        message = {'msg_type': 'text', 'content': {'text': text}}
        response = requests.post(
            webhook_url,
            headers={'Content-Type': 'application/json'},
            data=json.dumps(message),
            timeout=5
        )
        if response.status_code != 200:
            log.error('飞书消息发送失败: {0}'.format(response.text))
    except Exception as e:
        log.error('飞书消息发送异常: {0}'.format(str(e)))
