"""
决策模型模块 - 校园智能售货机选址决策
包含NPV计算、盈亏平衡分析、敏感性分析等核心功能
"""

import numpy as np
import numpy_financial as npf
from typing import Dict, List, Tuple, Optional


def calculate_monthly_profit(
    monthly_sales: float,
    price: float,
    var_cost: float,
    fixed_cost: float
) -> float:
    """
    计算月利润
    
    Parameters:
        monthly_sales: 月销售量（件）
        price: 单价（元）
        var_cost: 单位变动成本（元）
        fixed_cost: 月固定成本（元）
    
    Returns:
        月利润（元）
    """
    revenue = monthly_sales * price
    total_var_cost = monthly_sales * var_cost
    profit = revenue - total_var_cost - fixed_cost
    return profit


def calculate_bep_sales(
    price: float,
    var_cost: float,
    fixed_cost: float
) -> float:
    """
    计算盈亏平衡点销售量
    
    Parameters:
        price: 单价（元）
        var_cost: 单位变动成本（元）
        fixed_cost: 月固定成本（元）
    
    Returns:
        盈亏平衡点月销售量（件）
    """
    if price <= var_cost:
        return float('inf')
    bep = fixed_cost / (price - var_cost)
    return bep


def generate_cash_flows(
    investment: float,
    monthly_sales: float,
    price: float,
    var_cost: float,
    fixed_cost: float,
    months: int = 12
) -> np.ndarray:
    """
    生成项目现金流序列
    
    Parameters:
        investment: 初始投资（元）
        monthly_sales: 月销售量（件）
        price: 单价（元）
        var_cost: 单位变动成本（元）
        fixed_cost: 月固定成本（元）
        months: 运营月数
    
    Returns:
        现金流数组（第0期为初始投资，第1~months期为月净现金流）
    """
    monthly_profit = calculate_monthly_profit(monthly_sales, price, var_cost, fixed_cost)
    cash_flows = np.zeros(months + 1)
    cash_flows[0] = -investment
    cash_flows[1:] = monthly_profit
    return cash_flows


def calculate_npv(
    cash_flows: np.ndarray,
    discount_rate: float
) -> float:
    """
    计算净现值 (NPV)
    
    Parameters:
        cash_flows: 现金流数组
        discount_rate: 折现率（小数形式，如0.1表示10%）
    
    Returns:
        NPV值（元）
    """
    npv = npf.npv(discount_rate, cash_flows)
    return npv


def calculate_irr(cash_flows: np.ndarray) -> float:
    """
    计算内部收益率 (IRR)
    
    Parameters:
        cash_flows: 现金流数组
    
    Returns:
        IRR值（小数形式）
    """
    try:
        irr = npf.irr(cash_flows)
        return irr if irr is not None else -1.0
    except Exception:
        return -1.0


def calculate_payback_period(cash_flows: np.ndarray) -> float:
    """
    计算投资回收期（静态）
    
    Parameters:
        cash_flows: 现金流数组（第0期为初始投资）
    
    Returns:
        投资回收期（月）
    """
    cumulative = np.cumsum(cash_flows)
    if cumulative[-1] < 0:
        return float('inf')  # 永远无法回收
    
    for i in range(1, len(cumulative)):
        if cumulative[i] >= 0:
            # 线性插值计算精确回收期
            prev_cum = cumulative[i - 1]
            curr_cum = cumulative[i]
            fraction = -prev_cum / (curr_cum - prev_cum) if curr_cum != prev_cum else 0
            return (i - 1) + fraction
    
    return float('inf')


def evaluate_plan(
    plan_name: str,
    investment: float,
    monthly_sales: float,
    price: float,
    var_cost: float,
    fixed_cost: float,
    discount_rate: float,
    months: int = 12
) -> Dict:
    """
    评估单个方案的各项指标
    
    Parameters:
        plan_name: 方案名称
        investment: 初始投资（元）
        monthly_sales: 月销售量（件）
        price: 单价（元）
        var_cost: 单位变动成本（元）
        fixed_cost: 月固定成本（元）
        discount_rate: 折现率（小数形式）
        months: 运营月数
    
    Returns:
        包含各项评估指标的字典
    """
    # 月利润
    monthly_profit = calculate_monthly_profit(monthly_sales, price, var_cost, fixed_cost)
    
    # 盈亏平衡点
    bep_sales = calculate_bep_sales(price, var_cost, fixed_cost)
    
    # 现金流
    cash_flows = generate_cash_flows(investment, monthly_sales, price, var_cost, fixed_cost, months)
    
    # NPV
    npv = calculate_npv(cash_flows, discount_rate)
    
    # IRR
    irr = calculate_irr(cash_flows)
    
    # 投资回收期
    payback = calculate_payback_period(cash_flows)
    
    # 年化利润
    annual_profit = monthly_profit * 12
    
    # 总投资回报率
    total_return = (annual_profit - investment) / investment if investment > 0 else 0
    
    return {
        'plan_name': plan_name,
        'investment': investment,
        'monthly_sales': monthly_sales,
        'price': price,
        'var_cost': var_cost,
        'fixed_cost': fixed_cost,
        'monthly_profit': monthly_profit,
        'annual_profit': annual_profit,
        'bep_sales': bep_sales,
        'npv': npv,
        'irr': irr,
        'payback_period': payback,
        'total_return_rate': total_return,
        'is_bep_reached': monthly_sales >= bep_sales,
        'is_npv_positive': npv > 0,
        'is_irr_above_discount': irr > discount_rate if irr >= 0 else False
    }


def recommend_plan(
    results: List[Dict],
    budget: float = float('inf'),
    discount_rate: float = 0.1
) -> Optional[Dict]:
    """
    根据规则推荐最优方案
    
    规则：
    1. 排除超出预算的方案
    2. 筛选 NPV > 0 的方案
    3. 筛选 IRR > 折现率的方案
    4. 筛选销售量 > 盈亏平衡点的方案
    5. 从剩余方案中选择 NPV 最大的
    
    Parameters:
        results: 各方案评估结果列表
        budget: 预算上限（元）
        discount_rate: 折现率
    
    Returns:
        推荐方案（字典），若无合适方案则返回None
    """
    # 1. 排除超出预算
    within_budget = [r for r in results if r['investment'] <= budget]
    
    if not within_budget:
        return None
    
    # 2. NPV > 0
    positive_npv = [r for r in within_budget if r['is_npv_positive']]
    
    if not positive_npv:
        return None
    
    # 3. IRR > 折现率
    good_irr = [r for r in positive_npv if r['is_irr_above_discount']]
    
    if not good_irr:
        return None
    
    # 4. 销售量 > 盈亏平衡点
    above_bep = [r for r in good_irr if r['is_bep_reached']]
    
    if not above_bep:
        return None
    
    # 5. 选择 NPV 最大的
    best = max(above_bep, key=lambda r: r['npv'])
    return best


def sensitivity_analysis(
    plan_name: str,
    investment: float,
    base_sales: float,
    price: float,
    var_cost: float,
    fixed_cost: float,
    discount_rate: float,
    months: int = 12,
    sales_range: Tuple[float, float, float] = (0.8, 1.2, 9)
) -> Dict:
    """
    敏感性分析 - 分析销售量变化对NPV的影响
    
    Parameters:
        plan_name: 方案名称
        investment: 初始投资（元）
        base_sales: 基准月销售量（件）
        price: 单价（元）
        var_cost: 单位变动成本（元）
        fixed_cost: 月固定成本（元）
        discount_rate: 折现率
        months: 运营月数
        sales_range: (起始比例, 结束比例, 点数)
    
    Returns:
        包含敏感性分析结果的字典
    """
    ratios = np.linspace(sales_range[0], sales_range[1], int(sales_range[2]))
    npvs = []
    profits = []
    
    for ratio in ratios:
        sales = base_sales * ratio
        cash_flows = generate_cash_flows(investment, sales, price, var_cost, fixed_cost, months)
        npv = calculate_npv(cash_flows, discount_rate)
        profit = calculate_monthly_profit(sales, price, var_cost, fixed_cost)
        npvs.append(npv)
        profits.append(profit)
    
    return {
        'plan_name': plan_name,
        'ratios': ratios.tolist(),
        'sales_values': (base_sales * ratios).tolist(),
        'npvs': npvs,
        'profits': profits
    }
