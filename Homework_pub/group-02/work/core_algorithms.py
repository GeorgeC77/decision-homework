"""
投资组合决策系统 - 核心算法模块
包含NPV、IRR计算及投资组合优化算法
"""

import numpy as np
from itertools import combinations
from typing import List, Dict, Tuple, Optional


def calculate_npv(initial_investment: float, cash_flows: List[float], discount_rate: float) -> float:
    """
    计算净现值(NPV)
    
    参数:
        initial_investment: 初始投资额
        cash_flows: 各期现金流列表
        discount_rate: 折现率
    
    返回:
        NPV值
    """
    npv = -initial_investment
    for t, cf in enumerate(cash_flows, 1):
        npv += cf / ((1 + discount_rate) ** t)
    return npv


def calculate_irr(initial_investment: float, cash_flows: List[float], 
                  guess: float = 0.1, max_iter: int = 1000, tolerance: float = 1e-6) -> Optional[float]:
    """
    计算内部收益率(IRR) - 使用牛顿迭代法
    
    参数:
        initial_investment: 初始投资额
        cash_flows: 各期现金流列表
        guess: 初始猜测值
        max_iter: 最大迭代次数
        tolerance: 收敛容差
    
    返回:
        IRR值，如果无法收敛则返回None
    """
    def npv_at_rate(rate):
        return calculate_npv(initial_investment, cash_flows, rate)
    
    def npv_derivative(rate, delta=0.0001):
        return (npv_at_rate(rate + delta) - npv_at_rate(rate - delta)) / (2 * delta)
    
    rate = guess
    for _ in range(max_iter):
        npv_value = npv_at_rate(rate)
        if abs(npv_value) < tolerance:
            return rate
        derivative = npv_derivative(rate)
        if abs(derivative) < 1e-10:
            break
        rate = rate - npv_value / derivative
        if rate < -0.99 or rate > 10:
            break
    
    return rate if abs(npv_at_rate(rate)) < 0.01 else None


def calculate_payback_period(initial_investment: float, cash_flows: List[float]) -> Optional[float]:
    """
    计算静态投资回收期
    
    参数:
        initial_investment: 初始投资额
        cash_flows: 各期现金流列表
    
    返回:
        投资回收期（年），如果无法回收则返回None
    """
    cumulative = -initial_investment
    for t, cf in enumerate(cash_flows, 1):
        cumulative += cf
        if cumulative >= 0:
            if t == 1:
                return initial_investment / cash_flows[0]
            prev_cumulative = cumulative - cf
            return t - 1 + abs(prev_cumulative) / cf
    return None


def calculate_profitability_index(initial_investment: float, cash_flows: List[float], 
                                   discount_rate: float) -> float:
    """
    计算盈利能力指数(PI)
    
    参数:
        initial_investment: 初始投资额
        cash_flows: 各期现金流列表
        discount_rate: 折现率
    
    返回:
        PI值
    """
    pv_cash_flows = sum(cf / ((1 + discount_rate) ** t) for t, cf in enumerate(cash_flows, 1))
    return pv_cash_flows / initial_investment if initial_investment > 0 else 0


def calculate_npvr(initial_investment: float, cash_flows: List[float], 
                   discount_rate: float) -> float:
    """
    计算净现值率(NPVR) - NPV与初始投资的比值
    
    参数:
        initial_investment: 初始投资额
        cash_flows: 各期现金流列表
        discount_rate: 折现率
    
    返回:
        NPVR值
    """
    npv = calculate_npv(initial_investment, cash_flows, discount_rate)
    return npv / initial_investment if initial_investment > 0 else 0


class Project:
    """投资项目类"""
    
    def __init__(self, name: str, initial_investment: float, 
                 cash_flows: List[float], discount_rate: float = 0.1,
                 dependencies: List[str] = None,
                 mutually_exclusive: List[str] = None):
        """
        初始化投资项目
        
        参数:
            name: 项目名称
            initial_investment: 初始投资额
            cash_flows: 各期现金流列表
            discount_rate: 折现率
            dependencies: 依赖项目名称列表
            mutually_exclusive: 互斥项目名称列表
        """
        self.name = name
        self.initial_investment = initial_investment
        self.cash_flows = cash_flows
        self.discount_rate = discount_rate
        self.dependencies = dependencies or []
        self.mutually_exclusive = mutually_exclusive or []
        
        self._npv = None
        self._irr = None
        self._payback = None
        self._pi = None
        self._npvr = None
    
    @property
    def npv(self) -> float:
        """获取NPV"""
        if self._npv is None:
            self._npv = calculate_npv(self.initial_investment, self.cash_flows, self.discount_rate)
        return self._npv
    
    @property
    def irr(self) -> Optional[float]:
        """获取IRR"""
        if self._irr is None:
            self._irr = calculate_irr(self.initial_investment, self.cash_flows)
        return self._irr
    
    @property
    def payback_period(self) -> Optional[float]:
        """获取投资回收期"""
        if self._payback is None:
            self._payback = calculate_payback_period(self.initial_investment, self.cash_flows)
        return self._payback
    
    @property
    def profitability_index(self) -> float:
        """获取盈利能力指数"""
        if self._pi is None:
            self._pi = calculate_profitability_index(self.initial_investment, 
                                                      self.cash_flows, self.discount_rate)
        return self._pi
    
    @property
    def npvr(self) -> float:
        """获取净现值率(NPVR)"""
        if self._npvr is None:
            self._npvr = calculate_npvr(self.initial_investment, 
                                        self.cash_flows, self.discount_rate)
        return self._npvr
    
    @property
    def life_years(self) -> int:
        """获取项目寿命期"""
        return len(self.cash_flows)
    
    def is_acceptable(self, min_irr: float = None, min_npv: float = 0) -> bool:
        """
        判断项目是否可接受
        
        参数:
            min_irr: 最低IRR要求
            min_npv: 最低NPV要求
        
        返回:
            是否可接受
        """
        if self.npv < min_npv:
            return False
        if min_irr is not None and self.irr is not None and self.irr < min_irr:
            return False
        return True
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'name': self.name,
            'initial_investment': self.initial_investment,
            'cash_flows': self.cash_flows,
            'discount_rate': self.discount_rate,
            'npv': self.npv,
            'irr': self.irr,
            'payback_period': self.payback_period,
            'profitability_index': self.profitability_index,
            'npvr': self.npvr,
            'dependencies': self.dependencies,
            'mutually_exclusive': self.mutually_exclusive
        }


class PortfolioOptimizer:
    """投资组合优化器"""
    
    def __init__(self, projects: List[Project], budget: float):
        """
        初始化优化器
        
        参数:
            projects: 项目列表
            budget: 预算约束
        """
        self.projects = projects
        self.budget = budget
        self.project_dict = {p.name: p for p in projects}
    
    def _check_dependencies(self, selected_names: List[str]) -> bool:
        """检查依赖关系是否满足"""
        selected_set = set(selected_names)
        for name in selected_names:
            project = self.project_dict[name]
            for dep in project.dependencies:
                if dep not in selected_set:
                    return False
        return True
    
    def _check_mutually_exclusive(self, selected_names: List[str]) -> bool:
        """检查互斥关系是否满足"""
        selected_set = set(selected_names)
        for name in selected_names:
            project = self.project_dict[name]
            for mutex in project.mutually_exclusive:
                if mutex in selected_set:
                    return False
        return True
    
    def _get_total_investment(self, selected_names: List[str]) -> float:
        """获取总投资额"""
        return sum(self.project_dict[name].initial_investment for name in selected_names)
    
    def _get_total_npv(self, selected_names: List[str]) -> float:
        """获取总NPV"""
        return sum(self.project_dict[name].npv for name in selected_names)
    
    def greedy_optimize(self) -> Tuple[List[str], float, float]:
        """
        贪心算法优化 - 按PI排序选择
        
        返回:
            (选中的项目名称列表, 总投资额, 总NPV)
        """
        sorted_projects = sorted(self.projects, key=lambda p: p.profitability_index, reverse=True)
        
        selected = []
        total_investment = 0
        remaining_budget = self.budget
        
        for project in sorted_projects:
            if project.initial_investment <= remaining_budget:
                temp_selected = selected + [project.name]
                if self._check_dependencies(temp_selected):
                    selected.append(project.name)
                    total_investment += project.initial_investment
                    remaining_budget -= project.initial_investment
        
        total_npv = self._get_total_npv(selected)
        return selected, total_investment, total_npv
    
    def greedy_optimize_by_npvr(self) -> Tuple[List[str], float, float]:
        """
        贪心算法优化 - 按NPVR排序选择
        
        返回:
            (选中的项目名称列表, 总投资额, 总NPV)
        """
        sorted_projects = sorted(self.projects, key=lambda p: p.npvr, reverse=True)
        
        selected = []
        total_investment = 0
        remaining_budget = self.budget
        
        for project in sorted_projects:
            if project.initial_investment <= remaining_budget:
                temp_selected = selected + [project.name]
                if self._check_dependencies(temp_selected) and self._check_mutually_exclusive(temp_selected):
                    selected.append(project.name)
                    total_investment += project.initial_investment
                    remaining_budget -= project.initial_investment
        
        total_npv = self._get_total_npv(selected)
        return selected, total_investment, total_npv
    
    def exhaustive_optimize(self, max_projects: int = None) -> Tuple[List[str], float, float]:
        """
        穷举法优化 - 寻找最优组合
        
        参数:
            max_projects: 最大项目数限制（用于减少计算量）
        
        返回:
            (选中的项目名称列表, 总投资额, 总NPV)
        """
        best_combination = []
        best_npv = 0
        best_investment = 0
        
        n = len(self.projects)
        if max_projects is None:
            max_projects = n
        
        for r in range(1, min(n, max_projects) + 1):
            for combo in combinations(range(n), r):
                selected_names = [self.projects[i].name for i in combo]
                
                if not self._check_dependencies(selected_names):
                    continue
                
                if not self._check_mutually_exclusive(selected_names):
                    continue
                
                total_inv = self._get_total_investment(selected_names)
                if total_inv > self.budget:
                    continue
                
                total_npv = self._get_total_npv(selected_names)
                if total_npv > best_npv:
                    best_npv = total_npv
                    best_combination = selected_names
                    best_investment = total_inv
        
        return best_combination, best_investment, best_npv
    
    def compare_methods(self) -> Dict:
        """
        比较贪心法(PI排序)、贪心法(NPVR排序)和穷举法的结果
        
        返回:
            比较结果字典
        """
        greedy_result = self.greedy_optimize()
        greedy_npvr_result = self.greedy_optimize_by_npvr()
        exhaustive_result = self.exhaustive_optimize()
        
        return {
            'greedy_pi': {
                'selected_projects': greedy_result[0],
                'total_investment': greedy_result[1],
                'total_npv': greedy_result[2],
                'budget_utilization': greedy_result[1] / self.budget * 100
            },
            'greedy_npvr': {
                'selected_projects': greedy_npvr_result[0],
                'total_investment': greedy_npvr_result[1],
                'total_npv': greedy_npvr_result[2],
                'budget_utilization': greedy_npvr_result[1] / self.budget * 100
            },
            'exhaustive': {
                'selected_projects': exhaustive_result[0],
                'total_investment': exhaustive_result[1],
                'total_npv': exhaustive_result[2],
                'budget_utilization': exhaustive_result[1] / self.budget * 100
            },
            'npv_difference_pi_vs_exhaustive': exhaustive_result[2] - greedy_result[2],
            'npv_difference_npvr_vs_exhaustive': exhaustive_result[2] - greedy_npvr_result[2],
            'is_same_pi': set(greedy_result[0]) == set(exhaustive_result[0]),
            'is_same_npvr': set(greedy_npvr_result[0]) == set(exhaustive_result[0])
        }


def compare_mutually_exclusive(projects: List[Project]) -> Dict:
    """
    互斥方案比较
    
    参数:
        projects: 互斥项目列表
    
    返回:
        比较结果字典
    """
    results = []
    for p in projects:
        results.append({
            'name': p.name,
            'npv': p.npv,
            'irr': p.irr,
            'pi': p.profitability_index,
            'npvr': p.npvr,
            'payback_period': p.payback_period
        })
    
    sorted_by_npv = sorted(results, key=lambda x: x['npv'], reverse=True)
    sorted_by_irr = sorted(results, key=lambda x: x['irr'] if x['irr'] else -float('inf'), reverse=True)
    sorted_by_npvr = sorted(results, key=lambda x: x['npvr'], reverse=True)
    
    return {
        'projects': results,
        'best_by_npv': sorted_by_npv[0]['name'] if sorted_by_npv else None,
        'best_by_irr': sorted_by_irr[0]['name'] if sorted_by_irr else None,
        'best_by_npvr': sorted_by_npvr[0]['name'] if sorted_by_npvr else None,
        'ranking_by_npv': [r['name'] for r in sorted_by_npv],
        'ranking_by_irr': [r['name'] for r in sorted_by_irr],
        'ranking_by_npvr': [r['name'] for r in sorted_by_npvr]
    }


def incremental_analysis(project_a: Project, project_b: Project) -> Dict:
    """
    增量分析 - 比较两个互斥项目
    
    参数:
        project_a: 项目A（投资较小）
        project_b: 项目B（投资较大）
    
    返回:
        增量分析结果
    """
    if project_a.initial_investment > project_b.initial_investment:
        project_a, project_b = project_b, project_a
    
    delta_investment = project_b.initial_investment - project_a.initial_investment
    
    max_len = max(len(project_a.cash_flows), len(project_b.cash_flows))
    cf_a = project_a.cash_flows + [0] * (max_len - len(project_a.cash_flows))
    cf_b = project_b.cash_flows + [0] * (max_len - len(project_b.cash_flows))
    
    delta_cash_flows = [b - a for a, b in zip(cf_a, cf_b)]
    
    delta_npv = calculate_npv(delta_investment, delta_cash_flows, project_a.discount_rate)
    delta_irr = calculate_irr(delta_investment, delta_cash_flows)
    delta_npvr = calculate_npvr(delta_investment, delta_cash_flows, project_a.discount_rate)
    
    if delta_npv > 0 and delta_irr and delta_irr > project_a.discount_rate:
        recommendation = f"建议选择 {project_b.name}（投资较大项目）"
        reason = f"增量NPV={delta_npv:.2f}万元>0，增量IRR={delta_irr:.2%}>折现率{project_a.discount_rate:.2%}"
    elif delta_npv > 0:
        recommendation = f"建议选择 {project_b.name}（投资较大项目）"
        reason = f"增量NPV={delta_npv:.2f}万元>0"
    elif delta_npv < 0:
        recommendation = f"建议选择 {project_a.name}（投资较小项目）"
        reason = f"增量NPV={delta_npv:.2f}万元<0，增量投资不经济"
    else:
        recommendation = "两个项目无差异"
        reason = "增量NPV=0"
    
    return {
        'delta_investment': delta_investment,
        'delta_cash_flows': delta_cash_flows,
        'delta_npv': delta_npv,
        'delta_irr': delta_irr,
        'delta_npvr': delta_npvr,
        'recommendation': recommendation,
        'reason': reason
    }
