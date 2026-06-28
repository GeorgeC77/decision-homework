import numpy as np
from scipy.optimize import brentq
from itertools import combinations

def calculate_npv(cashflows, discount_rates, initial_investment=None):
    """计算NPV，支持动态利率"""
    if isinstance(discount_rates, (int, float)):
        discount_rates = [discount_rates] * len(cashflows)
    pv_inflows = sum(cf / ((1 + rate) ** (t + 1))
                     for t, (cf, rate) in enumerate(zip(cashflows, discount_rates)))

    return pv_inflows - initial_investment if initial_investment else pv_inflows

def calculate_irr(cashflows, initial_investment):
    """计算IRR（内部收益率）"""
    def npv_func(r):
        if r <= -1:
            return float('inf')
        return calculate_npv(cashflows, r, initial_investment)
    try:
        return brentq(npv_func, -0.99, 10)
    except (ValueError, RuntimeError):
        return None

def calculate_npv_ratio(npv, investment):
    """计算NPVR（现值指数）"""
    return npv / investment if investment != 0 else 0

def check_constraints(selected_ids, selected_cost, budget,
                      mutex_groups=None, dependencies=None):
    """检查预算/互斥/依赖约束"""
    if selected_cost > budget:
        return False
    if mutex_groups:
        for group in mutex_groups:
            if len(set(group) & selected_ids) > 1:
                return False
    if dependencies:
        for pre_id, post_id in dependencies:
            if post_id in selected_ids and pre_id not in selected_ids:
                return False
    return True

def greedy_selection(projects, budget, discount_rate=0.10,
                     mutex_groups=None, dependencies=None):
    """贪心法：按NPVR降序选择"""
    for p in projects:
        if 'npv' not in p:
            rates = [discount_rate] * p['life']
            p['npv'] = calculate_npv(p['cashflows'], rates, p['investment'])
            p['irr'] = calculate_irr(p['cashflows'], p['investment'])
            p['npvr'] = calculate_npv_ratio(p['npv'], p['investment'])
    sorted_projects = sorted(projects, key=lambda x: x['npvr'], reverse=True)
    selected, selected_ids, total_cost, total_npv = [], set(), 0, 0
    for p in sorted_projects:
        new_ids = selected_ids | {p['id']}
        new_cost = total_cost + p['investment']
        if check_constraints(new_ids, new_cost, budget, mutex_groups, dependencies):
            selected.append(p)
            selected_ids = new_ids
            total_cost = new_cost
            total_npv += p['npv']
    return selected, total_npv, total_cost

def exhaustive_selection(projects, budget, discount_rate=0.10,
                         mutex_groups=None, dependencies=None):
    """穷举法：遍历所有组合找最优（项目≤15个）"""
    for p in projects:
        if 'npv' not in p:
            rates = [discount_rate] * p['life']
            p['npv'] = calculate_npv(p['cashflows'], rates, p['investment'])
            p['irr'] = calculate_irr(p['cashflows'], p['investment'])
            p['npvr'] = calculate_npv_ratio(p['npv'], p['investment'])
    n = len(projects)
    if n > 15:
        print(f"警告: 项目数量{n}>15，穷举法计算量过大，改用贪心法")
        return greedy_selection(projects, budget, discount_rate, mutex_groups, dependencies)
    best_combo, best_npv, best_cost = [], -float('inf'), 0
    for r in range(1, n + 1):
        for combo in combinations(projects, r):
            combo_ids = {p['id'] for p in combo}
            combo_cost = sum(p['investment'] for p in combo)
            combo_npv = sum(p['npv'] for p in combo)
            if check_constraints(combo_ids, combo_cost, budget, mutex_groups, dependencies):
                if combo_npv > best_npv:
                    best_npv = combo_npv
                    best_combo = list(combo)
                    best_cost = combo_cost
    return best_combo, best_npv, best_cost


def calculate_risk_metrics(cashflows):
    """计算现金流风险指标"""
    mean_cf = np.mean(cashflows)
    std_cf = np.std(cashflows, ddof=0)  # 总体标准差
    cv = std_cf / mean_cf if mean_cf != 0 else 0
    return {
        'mean': round(mean_cf, 2),
        'std': round(std_cf, 2),
        'cv': round(cv, 4)
    }

def calculate_risk_adjusted_npv(cashflows, discount_rate, initial_investment,
                                risk_free_rate=0.03, beta=1.0):
    """风险调整NPV：用CAPM思路调整折现率 """
    market_return = discount_rate  # 用基准折现率作为市场期望收益率
    adjusted_rate = risk_free_rate + beta * (market_return - risk_free_rate)
    rates = [adjusted_rate] * len(cashflows)
    npv_risk = calculate_npv(cashflows, rates, initial_investment)
    return npv_risk