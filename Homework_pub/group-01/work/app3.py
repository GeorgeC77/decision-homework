"""
基于NPV与预算约束的多项目投资组合选择系统（现实约束增强版）
==========================================================
决策理论与方法 · 课程作业

在增强版基础上新增现实约束：
  1. 互斥项目组：同一互斥组内最多只能选一个项目
  2. 项目依赖关系：若选择某项目，必须同时选择其前置项目
  3. 组合优化时自动排除违反约束的组合，并统计各类排除原因
  4. 决策报告中详述约束影响，解释推荐组合为何可行且最优

运行方式：streamlit run app3.py
"""

import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from itertools import combinations


# =============================================================================
# 指标计算函数（同 app2）
# =============================================================================

def calc_npv(initial_investment: float, cash_flows: list[float], discount_rate: float) -> float:
    """计算净现值 NPV = -I0 + Σ(CF_t / (1+r)^t)"""
    npv = -initial_investment
    for t, cf in enumerate(cash_flows, start=1):
        npv += cf / ((1 + discount_rate) ** t)
    return npv


def calc_irr(initial_investment: float, cash_flows: list[float]) -> float | None:
    """
    用二分法计算内部收益率 (IRR)。
    搜索区间 [0%, 200%]，最多 80 次迭代。
    无解返回 None。
    """
    low, high = 0.0, 2.0
    f_low = calc_npv(initial_investment, cash_flows, low)
    if f_low < 0:
        return None
    for _ in range(80):
        mid = (low + high) / 2
        f_mid = calc_npv(initial_investment, cash_flows, mid)
        if abs(f_mid) < 1e-6:
            return mid
        if f_mid > 0:
            low = mid
        else:
            high = mid
    irr = (low + high) / 2
    return None if irr > 1.99 else irr


def calc_payback_period(initial_investment: float, cash_flows: list[float]) -> float | None:
    """计算静态回收期（年），含线性插值。无法回收返回 None。"""
    cumulative = 0.0
    for t, cf in enumerate(cash_flows, start=1):
        cumulative += cf
        if cumulative >= initial_investment:
            prev_cumulative = cumulative - cf
            fraction = (initial_investment - prev_cumulative) / cf
            return t - 1 + fraction
    return None


def calc_npvr(npv: float, initial_investment: float) -> float:
    """净现值率 NPVR = NPV / I0"""
    return npv / initial_investment if initial_investment > 0 else 0.0


# =============================================================================
# 约束检查函数（新增）
# =============================================================================

def check_mutex_violation(combo_names: set, mutex_groups: list[list[str]]) -> tuple[bool, list[str]]:
    """
    检查互斥约束：同一互斥组内不能出现 ≥2 个项目。

    参数:
        combo_names: 组合中所有项目名称的集合
        mutex_groups: 互斥组列表，每组为一个项目名称列表

    返回:
        (是否违反, 违反的互斥组中冲突项目列表)
    """
    for group in mutex_groups:
        selected_in_group = [name for name in combo_names if name in group]
        if len(selected_in_group) > 1:
            return True, selected_in_group
    return False, []


def check_dependency_violation(
    combo_names: set, dependencies: dict[str, list[str]]
) -> tuple[bool, list[str]]:
    """
    检查依赖约束：若选中某项目，其所有前置项目必须也在组合中。

    参数:
        combo_names: 组合中所有项目名称的集合
        dependencies: {项目名: [前置项目名列表]}

    返回:
        (是否违反, 缺失的前置项目列表)
    """
    for proj_name in combo_names:
        if proj_name in dependencies:
            for prereq in dependencies[proj_name]:
                if prereq not in combo_names:
                    return True, [f"{proj_name} 依赖 {prereq}，但 {prereq} 未被选中"]
    return False, []


def validate_constraints(
    mutex_groups: list[list[str]],
    dependencies: dict[str, list[str]],
    all_project_names: list[str],
) -> list[str]:
    """
    在用户配置阶段验证约束定义是否合理，返回警告信息列表。

    检查项：
      - 同一项目是否出现在多个互斥组中
      - 是否存在自依赖
      - 是否存在循环依赖（简单检测）
    """
    warnings = []

    # 检查互斥组之间的重叠
    seen = {}
    for i, group in enumerate(mutex_groups):
        for name in group:
            if name in seen:
                warnings.append(
                    f"⚠ 项目「{name}」同时出现在互斥组 {seen[name]+1} 和互斥组 {i+1} 中，"
                    f"请确保每个项目最多属于一个互斥组。"
                )
            seen[name] = i

    # 检查依赖合理性
    for proj, prereqs in dependencies.items():
        for prereq in prereqs:
            if proj == prereq:
                warnings.append(f"⚠ 项目「{proj}」不能依赖自身。")
            # 简单循环检测：A→B 且 B→A
            if prereq in dependencies and proj in dependencies[prereq]:
                warnings.append(f"⚠ 检测到「{proj}」与「{prereq}」之间存在循环依赖，组合将不可行。")

    return warnings


# =============================================================================
# 带约束的组合优化（核心改进）
# =============================================================================

def find_optimal_portfolio_with_constraints(
    projects: list[dict],
    budget: float,
    mutex_groups: list[list[str]],
    dependencies: dict[str, list[str]],
) -> dict:
    """
    枚举所有非空项目组合，依次检查预算约束、互斥约束、依赖约束，
    在可行组合中选出总 NPV 最大的。

    返回 dict 包含：
        selected, total_investment, total_npv,
        total_combos, feasible_count,
        budget_excluded, mutex_excluded, dependency_excluded,
        best_combo_satisfies_mutex, best_combo_satisfies_deps
    """
    n = len(projects)
    project_names = [p["name"] for p in projects]

    best_combo = []
    best_total_npv = float("-inf")
    best_total_investment = 0.0

    feasible_count = 0
    budget_excluded = 0
    mutex_excluded = 0
    dependency_excluded = 0

    # 记录每个约束排除的组合样例（用于后续解释）
    mutex_violation_examples = []  # 最多保留 3 个样例
    dep_violation_examples = []

    for r in range(1, n + 1):
        for combo_indices in combinations(range(n), r):
            combo = [projects[i] for i in combo_indices]
            combo_names_set = {projects[i]["name"] for i in combo_indices}

            # ---- 第 1 关：预算约束 ----
            total_invest = sum(p["investment"] for p in combo)
            if total_invest > budget:
                budget_excluded += 1
                continue

            # ---- 第 2 关：互斥约束 ----
            mutex_violated, conflict_names = check_mutex_violation(combo_names_set, mutex_groups)
            if mutex_violated:
                mutex_excluded += 1
                if len(mutex_violation_examples) < 3:
                    mutex_violation_examples.append({
                        "combo": [p["name"] for p in combo],
                        "conflict": conflict_names,
                        "total_npv": sum(p["npv"] for p in combo),
                    })
                continue

            # ---- 第 3 关：依赖约束 ----
            dep_violated, dep_details = check_dependency_violation(combo_names_set, dependencies)
            if dep_violated:
                dependency_excluded += 1
                if len(dep_violation_examples) < 3:
                    dep_violation_examples.append({
                        "combo": [p["name"] for p in combo],
                        "details": dep_details,
                        "total_npv": sum(p["npv"] for p in combo),
                    })
                continue

            # ---- 通过所有约束 ----
            feasible_count += 1
            total_npv = sum(p["npv"] for p in combo)

            if total_npv > best_total_npv:
                best_total_npv = total_npv
                best_total_investment = total_invest
                best_combo = combo

    total_combos = 2**n - 1

    # 验证最优组合满足所有约束（防御性检查）
    if best_combo:
        best_names = {p["name"] for p in best_combo}
        satisfies_mutex, _ = check_mutex_violation(best_names, mutex_groups)
        satisfies_deps, _ = check_dependency_violation(best_names, dependencies)
    else:
        satisfies_mutex = True
        satisfies_deps = True

    return {
        "selected": best_combo,
        "total_investment": best_total_investment,
        "total_npv": best_total_npv,
        "total_combos": total_combos,
        "feasible_count": feasible_count,
        "budget_excluded": budget_excluded,
        "mutex_excluded": mutex_excluded,
        "dependency_excluded": dependency_excluded,
        "mutex_violation_examples": mutex_violation_examples,
        "dep_violation_examples": dep_violation_examples,
        "best_satisfies_mutex": not satisfies_mutex,
        "best_satisfies_deps": not satisfies_deps,
    }


# =============================================================================
# 示例数据（含预设约束）
# =============================================================================

def get_example_projects() -> list[dict]:
    """返回 6 个示例项目原始数据。"""
    return [
        {"name": "智能制造产线升级", "investment": 120.0, "cash_flows": [35, 40, 45, 50, 50]},
        {"name": "传统产线改良",           "investment": 100.0, "cash_flows": [30, 35, 38, 40]},
        {"name": "新能源研发中心",         "investment": 200.0, "cash_flows": [50, 60, 70, 80, 90, 90]},
        {"name": "物流仓储自动化",         "investment": 80.0,  "cash_flows": [25, 30, 35, 35]},
        {"name": "ERP系统升级",            "investment": 45.0,  "cash_flows": [15, 18, 20, 22]},
        {"name": "环保设备改造",           "investment": 150.0, "cash_flows": [30, 35, 40, 45, 50, 55]},
    ]


def get_example_constraints() -> tuple[list[list[str]], dict[str, list[str]]]:
    """
    返回预设的互斥组和依赖关系，展示约束功能。

    互斥组：
      - 组1：「智能制造产线升级」与「传统产线改良」互斥（同一工厂只能选一种方案）

    依赖关系：
      - 「物流仓储自动化」依赖「ERP系统升级」（仓储系统需要 ERP 支撑）
    """
    mutex_groups = [
        ["智能制造产线升级", "传统产线改良"],
    ]
    dependencies = {
        "物流仓储自动化": ["ERP系统升级"],
    }
    return mutex_groups, dependencies


def compute_project_metrics(project: dict, discount_rate: float) -> dict:
    """为单个项目计算全部评估指标。"""
    inv = project["investment"]
    cf = project["cash_flows"]
    return {
        **project,
        "npv": calc_npv(inv, cf, discount_rate),
        "irr": calc_irr(inv, cf),
        "payback_period": calc_payback_period(inv, cf),
        "npvr": calc_npvr(calc_npv(inv, cf, discount_rate), inv),
        "total_cf": sum(cf),
    }


# =============================================================================
# 自然语言决策报告（增强）
# =============================================================================

def generate_decision_report(
    result: dict,
    all_projects: list[dict],
    budget: float,
    discount_rate_pct: float,
    mutex_groups: list[list[str]],
    dependencies: dict[str, list[str]],
) -> str:
    """
    生成结构化决策报告，包含约束分析。

    结构：问题背景 → 约束概览 → 枚举统计 → 推荐方案 → 排除分析 → 可行性验证 → 建议
    """
    selected = result["selected"]
    excluded = [p for p in all_projects if p not in selected]

    parts = []

    # ---------- 一、问题背景 ----------
    parts.append(
        f"## 决策分析报告\n\n"
        f"### 一、问题背景\n\n"
        f"公司当前面临 **{len(all_projects)}** 个投资机会，总预算为 **{budget:,.0f}** 万元，"
        f"折现率为 **{discount_rate_pct}%**。"
        f"除资金约束外，项目间还存在现实中的**互斥关系**和**依赖关系**，"
        f"需要在多重约束下选择最优投资组合。"
    )

    # ---------- 二、约束条件概览 ----------
    parts.append("### 二、约束条件说明")
    if mutex_groups:
        lines = ["**互斥约束**（同一组内最多选 1 个）："]
        for i, group in enumerate(mutex_groups, 1):
            lines.append(f"- 互斥组 {i}：{'、'.join(group)}")
        parts.append("\n".join(lines))
    else:
        parts.append("**互斥约束**：未设置。")

    if dependencies:
        lines = ["**依赖约束**（选中项目则必须同时选其前置项目）："]
        for proj, prereqs in dependencies.items():
            lines.append(f"- {proj} → 需要：{'、'.join(prereqs)}")
        parts.append("\n".join(lines))
    else:
        parts.append("**依赖约束**：未设置。")

    # ---------- 三、枚举统计 ----------
    parts.append("### 三、组合枚举与筛选统计")
    parts.append(
        f"系统共枚举 **{result['total_combos']}** 种非空项目组合，逐级筛选结果如下：\n\n"
        f"| 筛选条件 | 排除组合数 | 剩余组合数 |\n"
        f"|----------|-----------|------------|\n"
        f"| 初始枚举 | — | {result['total_combos']} |\n"
        f"| 预算超限（>{budget:,.0f}万） | {result['budget_excluded']} | {result['total_combos'] - result['budget_excluded']} |\n"
        f"| 互斥冲突 | {result['mutex_excluded']} | {result['total_combos'] - result['budget_excluded'] - result['mutex_excluded']} |\n"
        f"| 依赖缺失 | {result['dependency_excluded']} | {result['feasible_count']} |\n\n"
        f"最终 **{result['feasible_count']}** 个组合通过全部约束，从中选出总 NPV 最大者。"
    )

    # 互斥排除样例
    if result["mutex_violation_examples"]:
        parts.append("**互斥冲突样例**（被排除的高 NPV 组合）：")
        for ex in result["mutex_violation_examples"]:
            parts.append(
                f"- 组合 [{', '.join(ex['combo'])}]（总NPV={ex['total_npv']:,.2f}万）被排除，"
                f"原因：{'和'.join(ex['conflict'])} 属于同一互斥组，不能同时入选。"
            )

    # 依赖缺失样例
    if result["dep_violation_examples"]:
        parts.append("**依赖缺失样例**（被排除的高 NPV 组合）：")
        for ex in result["dep_violation_examples"]:
            parts.append(
                f"- 组合 [{', '.join(ex['combo'])}]（总NPV={ex['total_npv']:,.2f}万）被排除，"
                f"原因：{'；'.join(ex['details'])}。"
            )

    # ---------- 四、推荐方案 ----------
    parts.append("### 四、推荐投资方案")
    if not selected:
        parts.append("**在给定约束下无可行组合。** 建议放宽预算或调整约束条件。")
    elif len(selected) == 1:
        p = selected[0]
        parts.append(
            f"推荐仅投资 **{p['name']}**。\n\n"
            f"- 投资额：{p['investment']:,.0f} 万元\n"
            f"- NPV：{p['npv']:,.2f} 万元\n"
            f"- IRR：{p['irr']*100:.1f}%（IRR 无解则不显示）" if p['irr'] is not None else f"- IRR：无解\n"
            f"- 回收期：{p['payback_period']:.1f} 年" if p['payback_period'] is not None else f"- 回收期：无法回收\n"
            f"- NPVR：{p['npvr']:.4f}"
        )
    else:
        lines = [f"推荐同时投资以下 **{len(selected)}** 个项目：\n"]
        for p in selected:
            irr_str = f"{p['irr']*100:.1f}%" if p['irr'] is not None else "无解"
            pp_str = f"{p['payback_period']:.1f}年" if p['payback_period'] is not None else "无法回收"
            lines.append(
                f"| {p['name']} | 投资 {p['investment']:,.0f}万 | "
                f"NPV={p['npv']:,.2f}万 | IRR={irr_str} | 回收期={pp_str} | NPVR={p['npvr']:.4f} |"
            )
        lines.append(
            f"\n推荐组合总投资 **{result['total_investment']:,.2f}** 万元，"
            f"总 NPV 为 **{result['total_npv']:,.2f}** 万元，"
            f"预算使用率 **{result['total_investment']/budget*100:.1f}%**。"
        )
        parts.append("\n".join(lines))

    # ---------- 五、排除原因分析 ----------
    if excluded:
        parts.append("### 五、未入选项目分析")
        for p in excluded:
            reasons = []
            if p["npv"] <= 0:
                reasons.append(f"NPV 为负（{p['npv']:,.2f}万），投资会损害企业价值")
            if p["investment"] > budget:
                reasons.append(f"初始投资 {p['investment']:,.0f} 万超出总预算 {budget:,.0f} 万")

            # 检查是否因互斥被排除
            for group in mutex_groups:
                if p["name"] in group:
                    # 同一互斥组中是否有其他项目入选
                    selected_in_group = [s for s in selected if s["name"] in group]
                    if selected_in_group:
                        reasons.append(
                            f"与入选的「{selected_in_group[0]['name']}」属同一互斥组，"
                            f"两者只能选其一"
                        )
                    break

            # 检查是否因依赖缺失被排除
            # 若此项目是某个入选项目的前置依赖，但自身未入选（这应该不会发生，但检查一下）
            for proj_name, prereqs in dependencies.items():
                if p["name"] in prereqs:
                    # 此项目是 proj_name 的前置
                    selected_has_dependent = any(s["name"] == proj_name for s in selected)
                    if not selected_has_dependent and p["npv"] > 0:
                        reasons.append(
                            f"依赖它的项目「{proj_name}」未被选中，"
                            f"单独投资此项目不满足业务协同要求"
                        )
                    break

            # 检查此项目是否依赖了未入选的项目
            if p["name"] in dependencies:
                missing_prereqs = [
                    prereq for prereq in dependencies[p["name"]]
                    if not any(s["name"] == prereq for s in selected)
                ]
                if missing_prereqs:
                    reasons.append(
                        f"它依赖的「{'、'.join(missing_prereqs)}」未被选中，"
                        f"单独选它违反依赖约束"
                    )

            # 无特定约束原因 → 被更优组合替代
            if not reasons:
                reasons.append(
                    f"虽 NPV 为正且满足所有约束，但纳入后会占用资金，"
                    f"导致组合总 NPV 不如推荐方案"
                )

            reason_text = "；".join(reasons)
            parts.append(f"- **{p['name']}**：{reason_text}")

    # ---------- 六、可行性验证 ----------
    parts.append("### 六、推荐组合可行性验证")
    if selected:
        selected_names = {p["name"] for p in selected}
        checks = []

        # 预算检查
        checks.append(
            f"- ✅ **预算约束**：总投资 {result['total_investment']:,.2f} ≤ {budget:,.0f} 万，满足。"
        )

        # 互斥检查
        mutex_ok = True
        for group in mutex_groups:
            in_group = [n for n in selected_names if n in group]
            if len(in_group) > 1:
                checks.append(f"- ❌ **互斥约束**：{'和'.join(in_group)} 冲突！")
                mutex_ok = False
                break
        if mutex_ok:
            checks.append(f"- ✅ **互斥约束**：各互斥组内至多入选 1 个项目，满足。")

        # 依赖检查
        dep_ok = True
        for name in selected_names:
            if name in dependencies:
                for prereq in dependencies[name]:
                    if prereq not in selected_names:
                        checks.append(f"- ❌ **依赖约束**：{name} 需要 {prereq}，但 {prereq} 未入选！")
                        dep_ok = False
        if dep_ok:
            checks.append(f"- ✅ **依赖约束**：所有入选项目的依赖均已满足。")

        parts.append("\n".join(checks))
        parts.append(
            f"\n推荐组合**满足全部约束条件**，且在所有 {result['feasible_count']} 个可行组合中总 NPV 最高，"
            f"是当前约束下的**全局最优解**。"
        )

    # ---------- 七、剩余资金与建议 ----------
    remaining = budget - result["total_investment"]
    if remaining > 0:
        parts.append("### 七、剩余资金说明")
        parts.append(
            f"推荐组合使用 {result['total_investment']:,.2f} 万元，剩余 **{remaining:,.2f}** 万元。"
            f"该余额不足以追加任何被排除的正 NPV 项目（因资金或约束限制），"
            f"建议作为流动性储备或投入短期理财。"
        )

    parts.append("### 八、决策建议")
    tips = [
        "上述分析基于现金流确定性假设，建议辅以**情景分析**和**蒙特卡洛模拟**评估风险。",
        "折现率的选择对 NPV 有显著影响，可通过下方敏感性分析图观察组合稳定性。",
    ]
    if mutex_groups:
        tips.append(
            "互斥项目的取舍反映了**战略方向选择**（如智能制造 vs 传统改良），"
            "建议结合企业长期战略进行判断，而非仅依赖财务指标。"
        )
    if dependencies:
        tips.append(
            "依赖约束体现了项目间的**协同效应**，单独评估时某些项目 NPV 可能为负，"
            "但作为系统的一部分时价值为正，需整体考量。"
        )
    parts.append("\n".join(f"- {t}" for t in tips))

    return "\n\n".join(parts)


# =============================================================================
# 可视化函数
# =============================================================================

def plot_npv_bar_chart(projects: list[dict]):
    """各项目 NPV 水平柱状图，正 NPV 绿色，负 NPV 红色。"""
    names = [p["name"] for p in projects]
    npvs = [p["npv"] for p in projects]
    colors = ["#2ca02c" if v > 0 else "#d62728" for v in npvs]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(names, npvs, color=colors, edgecolor="white", height=0.6)

    for bar, val in zip(bars, npvs):
        x_pos = bar.get_width()
        offset = max(abs(x_pos) * 0.02, 1)
        ha = "left" if x_pos >= 0 else "right"
        ax.text(
            x_pos + offset if x_pos >= 0 else x_pos - offset,
            bar.get_y() + bar.get_height() / 2,
            f"{val:,.2f}",
            va="center", ha=ha, fontsize=9, color="#333",
        )

    ax.axvline(0, color="gray", linewidth=0.8, linestyle="--")
    ax.set_xlabel("NPV（万元）", fontsize=11)
    ax.set_title("各项目净现值 (NPV) 对比", fontsize=13, fontweight="bold")
    ax.invert_yaxis()
    fig.tight_layout()
    return fig


def plot_sensitivity(
    projects: list[dict],
    budget: float,
    discount_rate_pct: float,
    range_pct: float,
    steps: int,
    mutex_groups: list[list[str]],
    dependencies: dict[str, list[str]],
):
    """
    敏感性分析：折现率变化对最优组合总 NPV 和入选项目数的影响。

    对每个折现率采样点重新计算各项目的 NPV，再运行带约束的组合优化。
    """
    base_r = discount_rate_pct / 100
    rates = np.linspace(
        max(0.001, base_r - range_pct / 100),
        base_r + range_pct / 100,
        steps,
    )

    total_npvs = []
    combo_sizes = []
    combo_names_list = []

    for r in rates:
        temp_projects = []
        for p in projects:
            npv_r = calc_npv(p["investment"], p["cash_flows"], r)
            temp_projects.append({
                "name": p["name"], "investment": p["investment"],
                "npv": npv_r, "cash_flows": p["cash_flows"],
            })

        res = find_optimal_portfolio_with_constraints(temp_projects, budget, mutex_groups, dependencies)
        total_npvs.append(res["total_npv"])
        combo_sizes.append(len(res["selected"]))
        combo_names_list.append([p["name"] for p in res["selected"]])

    fig, ax1 = plt.subplots(figsize=(10, 5))

    line1, = ax1.plot(rates * 100, total_npvs, "b-o", markersize=5, linewidth=2, label="最优组合总NPV")
    ax1.axvline(
        discount_rate_pct, color="gray", linestyle="--", linewidth=1,
        label=f"当前折现率 {discount_rate_pct}%",
    )
    ax1.set_xlabel("折现率（%）", fontsize=11)
    ax1.set_ylabel("最优组合总NPV（万元）", fontsize=11, color="b")
    ax1.tick_params(axis="y", labelcolor="b")
    ax1.grid(True, alpha=0.3)

    ax2 = ax1.twinx()
    line2, = ax2.plot(rates * 100, combo_sizes, "r--s", markersize=5, linewidth=1.5, label="入选项目数")
    ax2.set_ylabel("入选项目数（个）", fontsize=11, color="r")
    ax2.tick_params(axis="y", labelcolor="r")
    ax2.set_ylim(bottom=0)

    lines = [line1, line2]
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper right")
    ax1.set_title(
        f"敏感性分析：折现率变化对最优组合的影响\n（含互斥与依赖约束，折现率波动 ±{range_pct} 个百分点）",
        fontsize=13, fontweight="bold",
    )

    # 标注组合构成变化位置
    prev_combo = None
    for i, (r_pct, names) in enumerate(zip(rates * 100, combo_names_list)):
        current = tuple(sorted(names))
        if prev_combo is not None and current != prev_combo:
            display_names = ", ".join(names[:3])
            if len(names) > 3:
                display_names += "..."
            ax1.annotate(
                f"组合变化\n{display_names}",
                xy=(r_pct, total_npvs[i]),
                xytext=(r_pct + 1, total_npvs[i] * 1.05),
                fontsize=7,
                arrowprops=dict(arrowstyle="->", color="gray", lw=0.8),
                bbox=dict(boxstyle="round,pad=0.3", fc="yellow", alpha=0.7),
            )
        prev_combo = current

    fig.tight_layout()
    return fig


# =============================================================================
# Streamlit 页面
# =============================================================================

st.set_page_config(page_title="投资组合选择系统（现实约束版）", layout="wide")

st.title("基于NPV与预算约束的多项目投资组合选择系统")
st.caption("决策理论与方法 · 课程作业 · 现实约束增强版（互斥 + 依赖）")

# ============================
# 侧边栏
# ============================
with st.sidebar:
    st.header("⚙ 全局参数")

    total_budget = st.number_input(
        "总预算（万元）", min_value=0.0, value=300.0, step=10.0,
    )
    discount_rate_pct = st.number_input(
        "折现率（%）", min_value=0.0, max_value=100.0, value=10.0, step=0.5,
    )
    discount_rate = discount_rate_pct / 100.0

    st.divider()

    # 加载示例（含预设约束）
    if st.button("📋 加载示例数据（6项目 + 预设约束）", use_container_width=True, type="primary"):
        st.session_state["example_loaded"] = True
        st.session_state["example_data"] = get_example_projects()
        st.session_state["example_mutex"], st.session_state["example_deps"] = get_example_constraints()

    st.divider()
    st.caption(
        "💡 **使用说明**\n"
        "1. 加载示例数据或手动输入项目\n"
        "2. 在「约束条件设置」中配置互斥组和依赖关系\n"
        "3. 查看带约束的优化结果\n"
        "4. 阅读决策报告中约束影响的详细分析"
    )

# ============================
# 主区域：项目输入
# ============================
st.header("📊 项目信息输入")

use_example = st.session_state.get("example_loaded", False)
example_data = st.session_state.get("example_data", [])

if use_example and example_data:
    st.success(f"已加载 {len(example_data)} 个示例项目（含预设约束），可在下方编辑修改。")
    default_projects = example_data
    num_projects = st.number_input(
        "调整项目数量", min_value=1, max_value=15, value=len(default_projects), step=1,
        key="num_projects_example",
    )
else:
    num_projects = st.number_input(
        "项目数量", min_value=1, max_value=15, value=3, step=1, key="num_projects_manual",
    )
    default_projects = [
        {"name": f"项目 {chr(65+i)}", "investment": 50.0, "cash_flows": [20.0, 30.0, 40.0]}
        for i in range(num_projects)
    ]

# 补齐/截断默认项目
while len(default_projects) < num_projects:
    idx = len(default_projects)
    default_projects.append(
        {"name": f"项目 {chr(65+idx)}", "investment": 50.0, "cash_flows": [20.0, 30.0, 40.0]}
    )
default_projects = default_projects[:num_projects]

# 渲染项目输入
projects_raw = []
for i in range(num_projects):
    dp = default_projects[i]
    default_cf_str = ", ".join(str(x) for x in dp.get("cash_flows", [20, 30, 40]))

    with st.expander(f"项目 {i+1}：{dp.get('name', '')}", expanded=(num_projects <= 4)):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("项目名称", value=dp.get("name", f"项目 {chr(65+i)}"), key=f"name_{i}")
        with col2:
            investment = st.number_input(
                "初始投资额（万元）", min_value=0.0, value=dp.get("investment", 50.0), step=1.0,
                key=f"invest_{i}",
            )

        cash_flow_str = st.text_input(
            "各年现金流（万元，英文逗号分隔）", value=default_cf_str, key=f"cf_{i}",
        )

        cash_flows = []
        parse_error = False
        if cash_flow_str.strip():
            try:
                cash_flows = [float(x.strip()) for x in cash_flow_str.split(",") if x.strip()]
            except ValueError:
                st.error("现金流格式错误！请使用数字并用英文逗号分隔。")
                parse_error = True

        if not parse_error and cash_flows and investment > 0:
            npv_val = calc_npv(investment, cash_flows, discount_rate)
            irr_val = calc_irr(investment, cash_flows)
            pp_val = calc_payback_period(investment, cash_flows)
            npvr_val = npv_val / investment

            mcols = st.columns(4)
            mcols[0].metric("NPV（万元）", f"{npv_val:,.2f}")
            mcols[1].metric("IRR", f"{irr_val*100:.1f}%" if irr_val is not None else "无解")
            mcols[2].metric("回收期（年）", f"{pp_val:.2f}" if pp_val is not None else "无法回收")
            mcols[3].metric("NPVR", f"{npvr_val:.4f}")

        projects_raw.append({
            "name": name, "investment": investment,
            "cash_flows": cash_flows, "parse_error": parse_error,
        })

# ============================
# 验证项目输入
# ============================
valid_projects = [
    p for p in projects_raw
    if p["cash_flows"] and not p["parse_error"] and p["investment"] > 0
]

if not valid_projects:
    st.warning("请至少为一个项目输入完整的现金流信息和初始投资。")
    st.stop()

# 收集所有有效项目名称（用于约束配置下拉框）
all_project_names = [p["name"] for p in valid_projects]

# ============================
# 约束条件设置（新增）
# ============================
st.header("🔗 约束条件设置")

# 加载预设约束（如果使用了示例数据）
example_mutex = st.session_state.get("example_mutex", [])
example_deps = st.session_state.get("example_deps", {})

st.markdown("设置项目间的现实约束关系，系统将在组合优化时自动排除违反约束的组合。")

col_mutex, col_dep = st.columns(2)

with col_mutex:
    st.subheader("互斥项目组")
    st.caption("同一互斥组内，最多只能选择 1 个项目。例如：智能产线 vs 传统产线，只能二选一。")

    num_mutex_groups = st.number_input(
        "互斥组数量", min_value=0, max_value=5, value=len(example_mutex) if use_example else 0,
        step=1, key="num_mutex",
    )

    mutex_groups = []
    for i in range(num_mutex_groups):
        # 预设值
        default_selection = example_mutex[i] if use_example and i < len(example_mutex) else []
        # 过滤掉不在当前项目列表中的默认值
        default_selection = [n for n in default_selection if n in all_project_names]

        selected = st.multiselect(
            f"互斥组 {i+1}（至少选 2 个项目）",
            options=all_project_names,
            default=default_selection,
            key=f"mutex_{i}",
        )
        mutex_groups.append(selected)

    # 过滤掉少于 2 个项目的组（无效互斥组）
    mutex_groups = [g for g in mutex_groups if len(g) >= 2]

with col_dep:
    st.subheader("项目依赖关系")
    st.caption("若选择某项目，则必须同时选择其依赖的前置项目。例如：仓储自动化依赖 ERP 系统。")

    num_dependencies = st.number_input(
        "依赖关系数量", min_value=0, max_value=10, value=len(example_deps) if use_example else 0,
        step=1, key="num_deps",
    )

    dependencies = {}
    dep_warnings = []

    for i in range(num_dependencies):
        # 预设值
        if use_example and i < len(example_deps):
            dep_items = list(example_deps.items())
            default_dep_proj = dep_items[i][0] if dep_items[i][0] in all_project_names else None
            default_prereqs = [
                p for p in dep_items[i][1] if p in all_project_names
            ]
        else:
            default_dep_proj = None
            default_prereqs = []

        # 找到默认值的索引
        try:
            default_proj_idx = all_project_names.index(default_dep_proj) if default_dep_proj else 0
        except ValueError:
            default_proj_idx = 0

        dependent = st.selectbox(
            f"依赖关系 {i+1}：哪个项目需要前置条件？",
            options=all_project_names,
            index=default_proj_idx,
            key=f"dep_proj_{i}",
        )

        # 前置项目不能是自身
        prereq_options = [n for n in all_project_names if n != dependent]
        prereq = st.multiselect(
            f"「{dependent}」依赖的前置项目（可多选）",
            options=prereq_options,
            default=[p for p in default_prereqs if p in prereq_options],
            key=f"dep_prereq_{i}",
        )

        if prereq:
            dependencies[dependent] = prereq

    # 约束配置阶段验证
    constraint_warnings = validate_constraints(mutex_groups, dependencies, all_project_names)
    if constraint_warnings:
        for w in constraint_warnings:
            st.warning(w)

# ============================
# 指标计算
# ============================
all_projects = [compute_project_metrics(p, discount_rate) for p in valid_projects]

# ============================
# 指标汇总表
# ============================
st.header("📋 项目评估指标汇总")
df_metrics = pd.DataFrame([
    {
        "项目名称": p["name"],
        "初始投资（万元）": f"{p['investment']:,.0f}",
        "现金流合计（万元）": f"{p['total_cf']:,.0f}",
        "NPV（万元）": f"{p['npv']:,.2f}",
        "IRR": f"{p['irr']*100:.1f}%" if p["irr"] is not None else "无解",
        "回收期（年）": f"{p['payback_period']:.2f}" if p["payback_period"] is not None else "无法回收",
        "NPVR": f"{p['npvr']:.4f}",
        "决策建议": "✓ 推荐" if p["npv"] > 0 else "✗ 不推荐",
    }
    for p in all_projects
])
st.dataframe(df_metrics, use_container_width=True, hide_index=True)

# ============================
# NPV 柱状图
# ============================
st.header("📈 各项目NPV对比")
fig_bar = plot_npv_bar_chart(all_projects)
st.pyplot(fig_bar)

# ============================
# 带约束的组合优化
# ============================
st.header("🎯 预算约束下的最优投资组合（含互斥与依赖约束）")

result = find_optimal_portfolio_with_constraints(
    all_projects, total_budget, mutex_groups, dependencies,
)

if not result["selected"]:
    st.error(
        f"在预算 {total_budget:,.0f} 万元和当前约束下，无可行组合。\n\n"
        f"共枚举 {result['total_combos']} 种组合，其中 "
        f"{result['budget_excluded']} 种超预算，"
        f"{result['mutex_excluded']} 种违反互斥约束，"
        f"{result['dependency_excluded']} 种违反依赖约束。\n\n"
        f"建议：增加预算、放宽约束、或调整项目参数。"
    )
    st.stop()

# ---- 约束筛选漏斗图（文本版） ----
st.subheader("组合筛选漏斗")
funnel_data = [
    ("全部非空组合", result["total_combos"], "#888"),
    ("预算内组合", result["total_combos"] - result["budget_excluded"], "#1f77b4"),
    ("满足互斥约束", result["total_combos"] - result["budget_excluded"] - result["mutex_excluded"], "#ff7f0e"),
    ("满足依赖约束（可行组合）", result["feasible_count"], "#2ca02c"),
]

# 用简单的文本进度条展示
max_width = result["total_combos"]
for label, count, color in funnel_data:
    pct = count / max_width if max_width > 0 else 0
    bar = "█" * int(pct * 40)
    st.markdown(
        f"<span style='color:{color};font-weight:bold;'>{label}</span>：**{count}** {bar}",
        unsafe_allow_html=True,
    )

st.divider()

# ---- 优化结果指标卡片 ----
col_a, col_b, col_c, col_d = st.columns(4)
with col_a:
    st.metric("入选项目数", f"{len(result['selected'])} 个")
with col_b:
    st.metric("总投资额", f"{result['total_investment']:,.2f} 万元")
with col_c:
    st.metric("总NPV", f"{result['total_npv']:,.2f} 万元")
with col_d:
    st.metric("预算使用率", f"{result['total_investment']/total_budget*100:.1f}%")

# ---- 推荐组合详情 ----
st.subheader("推荐组合详情")
df_combo = pd.DataFrame([
    {
        "项目名称": p["name"],
        "投资额（万元）": f"{p['investment']:,.0f}",
        "NPV（万元）": f"{p['npv']:,.2f}",
        "IRR": f"{p['irr']*100:.1f}%" if p["irr"] is not None else "无解",
        "NPVR": f"{p['npvr']:.4f}",
        "回收期（年）": f"{p['payback_period']:.2f}" if p["payback_period"] is not None else "无法回收",
    }
    for p in result["selected"]
])
st.dataframe(df_combo, use_container_width=True, hide_index=True)

# ---- 全部项目按NPVR排序 ----
st.subheader("全部项目按NPVR排序（辅助判断优先级）")
df_sorted = pd.DataFrame([
    {
        "排名": i + 1,
        "项目名称": p["name"],
        "NPV（万元）": f"{p['npv']:,.2f}",
        "投资额（万元）": f"{p['investment']:,.0f}",
        "NPVR": f"{p['npvr']:.4f}",
        "是否入选": "✓ 是" if p in result["selected"] else "否",
    }
    for i, p in enumerate(sorted(all_projects, key=lambda x: x["npvr"], reverse=True))
])
st.dataframe(df_sorted, use_container_width=True, hide_index=True)

# ---- 约束状态摘要 ----
if mutex_groups or dependencies:
    st.subheader("约束影响摘要")
    col_x1, col_x2 = st.columns(2)
    if mutex_groups:
        with col_x1:
            st.markdown("**互斥约束应用情况**")
            for i, group in enumerate(mutex_groups, 1):
                selected_in_group = [
                    p["name"] for p in result["selected"] if p["name"] in group
                ]
                not_selected = [
                    name for name in group if name not in selected_in_group
                ]
                st.markdown(
                    f"- 互斥组 {i}：{'、'.join(group)}\n"
                    f"  - 入选：**{'、'.join(selected_in_group) if selected_in_group else '（无）'}**\n"
                    f"  - 排除：{'、'.join(not_selected)}"
                )
    if dependencies:
        with col_x2:
            st.markdown("**依赖约束应用情况**")
            for proj, prereqs in dependencies.items():
                proj_selected = any(p["name"] == proj for p in result["selected"])
                prereqs_selected = all(
                    any(p["name"] == prereq for p in result["selected"])
                    for prereq in prereqs
                )
                if proj_selected:
                    st.markdown(
                        f"- 「{proj}」已入选 → 前置项目 "
                        f"{'、'.join(prereqs)} 均满足 ✅"
                    )
                else:
                    st.markdown(
                        f"- 「{proj}」未入选 → 依赖链不激活（无影响）"
                    )

# ============================
# 敏感性分析
# ============================
st.header("🔍 敏感性分析")
st.markdown("分析折现率变化时，最优组合总NPV和构成的变化趋势（含约束）。")

col_s1, col_s2 = st.columns(2)
with col_s1:
    sensitivity_range = st.slider(
        "折现率波动范围（±百分点）", min_value=1.0, max_value=10.0, value=5.0, step=0.5,
    )
with col_s2:
    sensitivity_steps = st.slider("采样点数", min_value=10, max_value=50, value=25, step=5)

fig_sens = plot_sensitivity(
    all_projects, total_budget, discount_rate_pct,
    sensitivity_range, sensitivity_steps, mutex_groups, dependencies,
)
st.pyplot(fig_sens)
st.caption(
    "蓝线：最优组合总NPV变化趋势。红线：入选项目数量变化。"
    "黄色标注点表示组合构成发生变化（如因折现率变化导致某项目从不值得变为值得投资）。"
)

# ============================
# 决策报告
# ============================
st.header("📝 决策分析报告")
report = generate_decision_report(
    result, all_projects, total_budget, discount_rate_pct, mutex_groups, dependencies,
)
st.markdown(report)

# ============================
# 页脚
# ============================
st.divider()
st.caption(
    "理论框架：在资本预算有限且存在项目间互斥/依赖关系的现实约束下，"
    "项目组合选择问题可建模为带约束的 0-1 整数规划。"
    "本系统通过枚举法精确求解，适用于项目数 ≤ 15 的决策场景。"
    " | 互斥约束反映战略替代关系，依赖约束反映技术/业务协同关系。"
)
