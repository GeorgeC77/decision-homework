"""
核心算法模块 用于投资组合决策
包含：NPV、IRR、NPVR计算，贪心法，穷举法，互斥约束处理
"""
import numpy as np
import itertools


def npv(rate, cashflows):
    """计算净现值（折现率小数，现金流列表，初始投资通常为负）"""
    return sum(cf / ((1 + rate) ** i) for i, cf in enumerate(cashflows))


def irr(cashflows, guess=0.1):
    """内部收益率（近似解）"""
    try:
        return np.irr(cashflows)
    except AttributeError:
        def npv_for_irr(r):
            return sum(cf / ((1 + r) ** i) for i, cf in enumerate(cashflows))

        low, high = -0.99, 10.0
        for _ in range(100):
            mid = (low + high) / 2
            val = npv_for_irr(mid)
            if abs(val) < 1e-6:
                return mid
            if val > 0:
                low = mid
            else:
                high = mid
        return (low + high) / 2


def npvr(npv_val, initial_invest):
    """盈利能力指数 = NPV / 初始投资"""
    return npv_val / initial_invest if initial_invest != 0 else 0


def greedy_selection(projects, budget, mutual_ids=None):
    """
    贪心法：只考虑NPV≥0的项目，按NPVR降序选取
    返回 (selected_projects, total_npv, total_invest, message)
    """
    positive = [p for p in projects if p['npv'] >= 0]
    if not positive:
        return [], 0.0, 0.0, "所有项目NPV均为负，建议不投资。"

    sorted_proj = sorted(positive, key=lambda x: x['npvr'], reverse=True)
    selected = []
    selected_ids = set()
    total_invest = 0
    total_npv = 0

    for p in sorted_proj:
        if mutual_ids:
            conflict = False
            for a, b in mutual_ids:
                if (p['id'] == a and b in selected_ids) or (p['id'] == b and a in selected_ids):
                    conflict = True
                    break
            if conflict:
                continue
        if total_invest + p['invest'] <= budget:
            selected.append(p)
            selected_ids.add(p['id'])
            total_invest += p['invest']
            total_npv += p['npv']

    msg = "贪心法基于NPVR排序，可能非最优。建议项目数≤8时使用穷举法验证。"
    return selected, total_npv, total_invest, msg


def exhaustive_selection(projects, budget, mutual_ids=None):
    """
    穷举法：只考虑NPV≥0的项目，包含空组合，返回全局最优
    """
    positive = [p for p in projects if p['npv'] >= 0]
    n = len(positive)
    if n == 0:
        return [], 0.0, 0.0, "所有项目NPV均为负，建议不投资。"

    best_combo = []
    best_npv = 0.0
    best_invest = 0

    for r in range(1, n + 1):
        for combo in itertools.combinations(range(n), r):
            invest_sum = sum(positive[i]['invest'] for i in combo)
            if invest_sum <= budget:
                if mutual_ids:
                    selected_ids = {positive[i]['id'] for i in combo}
                    conflict = False
                    for a, b in mutual_ids:
                        if a in selected_ids and b in selected_ids:
                            conflict = True
                            break
                    if conflict:
                        continue
                npv_sum = sum(positive[i]['npv'] for i in combo)
                if npv_sum > best_npv:
                    best_npv = npv_sum
                    best_combo = combo
                    best_invest = invest_sum

    if best_npv == 0:
        return [], 0.0, 0.0, "没有NPV为正且符合预算的项目，建议不投资。"

    selected = [positive[i] for i in best_combo]
    return selected, best_npv, best_invest, "穷举法已找到全局最优组合（仅包含NPV≥0的项目）。"