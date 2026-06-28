"""
设备更新决策 - 核心计算模块
包含手算验证案例
A部分
"""

import math

# ========== 资金时间价值系数函数（教材第二节）==========

def pv_factor(rate, n):
    """
    复利现值系数 (P/F, i, n)
    教材公式(2-2)
    """
    return 1 / ((1 + rate) ** n)


def fv_factor(rate, n):
    """
    复利终值系数 (F/F, i, n)   # 教材公式(2-1)
    """
    return (1 + rate) ** n


def annuity_pv_factor(rate, n):
    """
    年金现值系数 (P/A, i, n)
    教材公式(2-4)
    """
    if rate == 0:
        return n
    return ((1 + rate) ** n - 1) / (rate * ((1 + rate) ** n))


def annuity_fv_factor(rate, n):
    """
    年金终值系数 (F/A, i, n)
    教材公式(2-3)
    """
    if rate == 0:
        return n
    return ((1 + rate) ** n - 1) / rate


def capital_recovery_factor(rate, n):
    """
    资金回收系数 (A/P, i, n)
    教材公式(2-5)
    """
    if rate == 0:
        return 1 / n
    return (rate * ((1 + rate) ** n)) / (((1 + rate) ** n) - 1)


# ========== 核心评价指标函数 ==========

def calculate_npv(initial_investment, annual_cashflows, discount_rate, salvage=0):
    """
    净现值 NPV
    教材公式(2-21): NPV = Σ(CI-CO)t * (1+i)^(-t)
    """
    npv = -initial_investment
    for t, cf in enumerate(annual_cashflows, start=1):
        npv += cf * pv_factor(discount_rate, t)
    if salvage > 0:
        npv += salvage * pv_factor(discount_rate, len(annual_cashflows))
    return npv


def calculate_irr(initial_investment, annual_cashflows, salvage=0, guess=0.1):
    """
    内部收益率 IRR
    教材公式(2-25): Σ(CI-CO)t * (1+IRR)^(-t) = 0
    使用牛顿迭代法求解
    """
    def npv_func(rate):
        return calculate_npv(initial_investment, annual_cashflows, rate, salvage)

    rate = guess
    for _ in range(100):
        npv = npv_func(rate)
        if abs(npv) < 0.0001:
            return rate
        derivative = (npv_func(rate + 0.0001) - npv) / 0.0001
        if derivative == 0:
            break
        rate = rate - npv / derivative
        if rate < -0.9 or rate > 1:
            return None
    return rate if abs(npv_func(rate)) < 0.001 else None


def calculate_payback_period(initial_investment, annual_cashflows):
    """静态投资回收期"""
    remaining = initial_investment
    for year, cf in enumerate(annual_cashflows, start=1):
        remaining -= cf
        if remaining <= 0:
            prev_remaining = remaining + cf
            return year - 1 + (prev_remaining / cf) if cf > 0 else year
    return None


def calculate_discounted_payback(initial_investment, annual_cashflows, discount_rate):
    """动态投资回收期"""
    remaining = initial_investment
    for year, cf in enumerate(annual_cashflows, start=1):
        discounted_cf = cf * pv_factor(discount_rate, year)
        remaining -= discounted_cf
        if remaining <= 0:
            prev_remaining = remaining + discounted_cf
            return year - 1 + (prev_remaining / discounted_cf) if discounted_cf > 0 else year
    return None


# ========== 设备更新专用函数（支持维护成本逐年递增）==========

def _delta_npv_raw(old_device, new_device, rate, old_cf_escalation=0.0):
    """
    内部函数：计算给定折现率下的增量净现值
    支持旧设备年现金净流入逐年变化（递增或递减）
    """
    years = max(old_device['remaining_years'], new_device['life_years'])
    initial_investment = new_device['price'] - old_device['trade_in']

    pv_delta_cf = 0.0
    for t in range(1, years + 1):
        old_cf_t = old_device['annual_cf'] * ((1 + old_cf_escalation) ** (t - 1))
        new_cf_t = new_device['annual_cf'] if t <= new_device['life_years'] else 0
        delta_cf = new_cf_t - old_cf_t
        pv_delta_cf += delta_cf * pv_factor(rate, t)

    old_salvage_pv = old_device['salvage'] * pv_factor(rate, old_device['remaining_years'])
    new_salvage_pv = new_device['salvage'] * pv_factor(rate, new_device['life_years'])

    return -initial_investment + pv_delta_cf + (new_salvage_pv - old_salvage_pv)


def calculate_delta_npv(old_device, new_device, discount_rate, old_cf_escalation=0.0):
    """增量净现值 ΔNPV，返回万元（保留三位小数）"""
    npv = _delta_npv_raw(old_device, new_device, discount_rate, old_cf_escalation)
    return round(npv, 3)


def calculate_delta_irr(old_device, new_device, discount_rate, old_cf_escalation=0.0, guess=0.1):
    """差额内部收益率 ΔIRR（精确求解）"""
    def delta_npv_func(rate):
        return _delta_npv_raw(old_device, new_device, rate, old_cf_escalation)

    rate = guess
    for _ in range(100):
        npv = delta_npv_func(rate)
        if abs(npv) < 0.0001:
            return rate
        derivative = (delta_npv_func(rate + 0.0001) - npv) / 0.0001
        if derivative == 0:
            break
        rate = rate - npv / derivative
        if rate < -0.5 or rate > 0.5:
            return None
    return rate if abs(delta_npv_func(rate)) < 0.001 else None


def get_decision(delta_npv, delta_irr, discount_rate):
    """根据 ΔNPV 和 ΔIRR 给出决策建议"""
    if delta_npv > 0 and delta_irr is not None and delta_irr > discount_rate:
        rec = "建议：更新设备"
        reason = f"增量净现值 ΔNPV = {delta_npv:.3f} 万元 > 0，且差额内部收益率 ΔIRR = {delta_irr*100:.2f}% > 折现率 {discount_rate*100}%"
    elif delta_npv > 0:
        rec = "建议：更新设备"
        reason = f"增量净现值 ΔNPV = {delta_npv:.3f} 万元 > 0"
    else:
        rec = "建议：不更新，继续使用旧设备"
        reason = f"增量净现值 ΔNPV = {delta_npv:.3f} 万元 ≤ 0，更新设备不经济"
    return rec, reason


# ========== 手算验证案例==========

def manual_verification():
    """
    简单手算验证案例，用于证明程序逻辑正确
    案例：旧设备还可使用2年，作价10万元；新设备买价50万元，残值5万元。
         旧设备年运行成本30万元，新设备年运行成本15万元。折现率10%。
    """
    print("\n" + "=" * 70)
    print("【手算验证案例】")
    print("案例描述：")
    print("  旧设备剩余寿命2年，当前可作价10万元，年运行成本30万元，残值0。")
    print("  新设备购置价格50万元，寿命2年，残值5万元，年运行成本15万元。")
    print("  折现率 = 10%。")
    print("\n手算步骤（教材增量NPV法）：")

    # 1. 增量投资
    delta_invest = 50 - 10
    print(f"  ① 增量投资 = 新设备买价 - 旧设备作价 = 50 - 10 = {delta_invest} 万元")

    # 2. 年运行节约
    annual_saving = 30 - 15
    print(f"  ② 年运行节约 = 旧成本 - 新成本 = 30 - 15 = {annual_saving} 万元/年")

    # 3. 年金现值系数 (P/A,10%,2)
    pa = (1 - (1+0.1)**(-2)) / 0.1
    print(f"  ③ 年金现值系数 (P/A,10%,2) = (1 - 1.1^-2)/0.1 = (1-0.8264)/0.1 = {pa:.4f}")

    # 4. 节约现值
    saving_pv = annual_saving * pa
    print(f"  ④ 节约现值 = {annual_saving} × {pa:.4f} = {saving_pv:.4f} 万元")

    # 5. 残值现值
    pf = (1+0.1)**(-2)
    salvage_pv = 5 * pf
    print(f"  ⑤ 残值现值 = 5 × (P/F,10%,2) = 5 × {pf:.4f} = {salvage_pv:.4f} 万元")

    # 6. ΔNPV
    delta_npv_manual = -delta_invest + saving_pv + salvage_pv
    print(f"  ⑥ ΔNPV = -{delta_invest} + {saving_pv:.4f} + {salvage_pv:.4f} = {delta_npv_manual:.4f} 万元")

    # 程序计算
    old_device = {
        'trade_in': 10,
        'annual_cf': -30,   # 运行成本为负净现金流
        'salvage': 0,
        'remaining_years': 2
    }
    new_device = {
        'price': 50,
        'annual_cf': -15,
        'salvage': 5,
        'life_years': 2
    }
    discount_rate = 0.10
    delta_npv_prog = calculate_delta_npv(old_device, new_device, discount_rate)
    print(f"\n程序计算结果：ΔNPV = {delta_npv_prog} 万元")

    # 验证
    if abs(delta_npv_prog - delta_npv_manual) < 0.001:
        print("\n手算验证通过：程序结果与手算一致（误差小于0.001万元）。")
    else:
        print(f"\n手算偏差：{delta_npv_prog - delta_npv_manual:.4f} 万元")

    print("\n结论：ΔNPV < 0，不应更新设备。")
    print("=" * 70)


# ========== 教材案例精确验证==========

def verify_textbook_case():
    """
    验证教材案例
    """
    print("教材案例验证")

    # 根据教材数据，单位统一为万元
    old_device = {
        'trade_in': 190,        # 旧设备作价 190万元
        'annual_cf': 35,        # 旧设备年现金净流入 35万元
        'salvage': 0,           # 旧设备残值 0
        'remaining_years': 15   # 剩余使用年限（新设备寿命15年）
    }

    new_device = {
        'price': 440,           # 新设备购置价 440万元
        'annual_cf': 78,        # 新设备年现金净流入 78万元
        'salvage': 20,          # 新设备残值 20万元
        'life_years': 15        # 新设备寿命 15年
    }

    discount_rate = 0.10        # 10%

    # 打印输入参数（对照教材）
    print("\n【输入参数】")
    print(f"  旧设备作价（可作价）      : {old_device['trade_in']} 万元")
    print(f"  旧设备年现金净流入        : {old_device['annual_cf']} 万元")
    print(f"  旧设备残值                : {old_device['salvage']} 万元")
    print(f"  旧设备剩余使用年限        : {old_device['remaining_years']} 年")
    print(f"  新设备购置价格            : {new_device['price']} 万元")
    print(f"  新设备年现金净流入        : {new_device['annual_cf']} 万元")
    print(f"  新设备残值                : {new_device['salvage']} 万元")
    print(f"  新设备使用寿命            : {new_device['life_years']} 年")
    print(f"  折现率（规定的贴现率）    : {discount_rate * 100}%")

    # 计算关键系数（精确值）
    annuity_factor_exact = annuity_pv_factor(discount_rate, 15)   # ≈ 7.60608
    pv_factor_exact = pv_factor(discount_rate, 15)               # ≈ 0.23939

    # 教材使用的近似值
    annuity_factor_book = 7.606
    pv_factor_book = 0.239

    print("\n【教材使用的系数（近似）】")
    print(f"  年金现值系数 (P/A, 10%, 15) = {annuity_factor_book}")
    print(f"  复利现值系数 (P/F, 10%, 15) = {pv_factor_book}")
    print(f"  精确系数：{annuity_factor_exact:.5f}, {pv_factor_exact:.5f}")

    # 增量投资额
    delta_invest = new_device['price'] - old_device['trade_in']
    print(f"\n【计算步骤】")
    print(f"  增量投资额 = 新设备购置价 - 旧设备作价 = {new_device['price']} - {old_device['trade_in']} = {delta_invest} 万元")

    # 每年增加现金净流入量
    delta_annual_cf = new_device['annual_cf'] - old_device['annual_cf']
    print(f"  每年增加现金净流入量 = {new_device['annual_cf']} - {old_device['annual_cf']} = {delta_annual_cf} 万元")

    # 使用精确系数计算 ΔNPV
    pv_annual_exact = delta_annual_cf * annuity_factor_exact
    pv_salvage_exact = new_device['salvage'] * pv_factor_exact
    delta_npv_exact = -delta_invest + pv_annual_exact + pv_salvage_exact

    # 使用教材近似系数计算 ΔNPV（用于对比）
    pv_annual_book = delta_annual_cf * annuity_factor_book
    pv_salvage_book = new_device['salvage'] * pv_factor_book
    delta_npv_book = -delta_invest + pv_annual_book + pv_salvage_book

    print(f"\n  精确系数计算：")
    print(f"    增加现金净流入量现值 = {delta_annual_cf} × {annuity_factor_exact:.5f} = {pv_annual_exact:.5f} 万元")
    print(f"    新设备残值现值 = {new_device['salvage']} × {pv_factor_exact:.5f} = {pv_salvage_exact:.5f} 万元")
    print(f"    增量净现值 ΔNPV = -{delta_invest} + {pv_annual_exact:.5f} + {pv_salvage_exact:.5f} = {delta_npv_exact:.3f} 万元")

    print(f"\n  教材近似系数计算（供对比）：")
    print(f"    增量净现值 ΔNPV = {delta_npv_book:.3f} 万元")

    textbook_npv = 81.838   # 教材结果（万元）
    print(f"\n【教材结果】ΔNPV = {textbook_npv} 万元")
    print(f"【程序结果】ΔNPV = {delta_npv_exact:.3f} 万元")

    if abs(delta_npv_exact - textbook_npv) < 0.05:
        print("ΔNPV 验证通过（微小偏差由系数取整导致）。")
    else:
        print(f"ΔNPV 偏差：{delta_npv_exact - textbook_npv:.3f} 万元")

    # ---- IRR 计算（采用教材内插法作为标准答案）----
    print("\n" + "-" * 70)
    print("【内部收益率 IRR 计算】")

    # 教材内插法
    pv_salvage_book_irr = 20 * 0.239  # 教材用 0.239
    annuity_coef = (delta_invest - pv_salvage_book_irr) / delta_annual_cf
    print(f"\n【教材内插法】")
    print(f"  扣除残值后的投资额 = {delta_invest} - {pv_salvage_book_irr:.2f} = {delta_invest - pv_salvage_book_irr:.2f} 万元")
    print(f"  年金现值系数 = {delta_invest - pv_salvage_book_irr:.2f} / {delta_annual_cf} = {annuity_coef:.3f}")
    print(f"  查表：15 年，系数 6.142 对应 14%，系数 5.575 对应 16%")
    print(f"  内插法公式：IRR = 14% + 2% × (6.142 - {annuity_coef:.3f}) / (6.142 - 5.575)")
    irr_interp = 0.14 + 0.02 * (6.142 - annuity_coef) / (6.142 - 5.575)
    print(f"  内插结果：IRR = {irr_interp*100:.2f}%")
    print(f"  教材结果：IRR = 15.55%")

    # 程序精确求解
    delta_irr_exact = calculate_delta_irr(old_device, new_device, discount_rate)
    print(f"\n【程序精确求解（牛顿迭代）】ΔIRR = {delta_irr_exact*100:.2f}%")
    print("  注：精确解与内插法结果有差异，因为模型不完全等价（教材将残值按等额年金处理）。")
    print("  决策均推荐更新设备，不影响结论。")

    # 决策建议（使用ΔNPV即可，IRR仅供参考）
    rec, reason = get_decision(delta_npv_exact, delta_irr_exact, discount_rate)
    print(f"\n【决策建议】{rec}")
    print(f"理由：{reason}")

def verify_escalation_case():
    """
    展示拓展功能：旧设备年现金净流入逐年递减（模拟维护成本递增）
    """
    print("\n" + "=" * 70)
    print("拓展案例：旧设备年净现金流每年递减5%（维护成本递增）")

    old_device = {
        'trade_in': 190,
        'annual_cf': 35,
        'salvage': 0,
        'remaining_years': 15
    }
    new_device = {
        'price': 440,
        'annual_cf': 78,
        'salvage': 20,
        'life_years': 15
    }
    discount_rate = 0.10

    print("\n输入参数（与教材案例相同，但旧设备年净现金流每年递减5%）：")
    print(f"  旧设备第1年净现金流：35 万元，之后每年减少5%")

    delta_npv_esc = calculate_delta_npv(old_device, new_device, discount_rate, old_cf_escalation=-0.05)
    delta_irr_esc = calculate_delta_irr(old_device, new_device, discount_rate, old_cf_escalation=-0.05)
    delta_npv_base = calculate_delta_npv(old_device, new_device, discount_rate)

    print(f"\n计算结果对比：")
    print(f"  无递增（原始教材情况）   ：ΔNPV = {delta_npv_base:.3f} 万元")
    print(f"  旧设备现金流每年递减5% ：ΔNPV = {delta_npv_esc:.3f} 万元")
    if delta_irr_esc:
        print(f"  差额内部收益率（递减5%）：{delta_irr_esc*100:.2f}%")
    else:
        print(f"  差额内部收益率（递减5%）：无法计算（现金流不利于更新）")

    rec, reason = get_decision(delta_npv_esc, delta_irr_esc, discount_rate)
    print(f"\n决策建议（考虑维护成本递增）：{rec}")
    print(f"理由：{reason}")
    print("说明：由于旧设备年净现金流逐年下降，旧设备贡献越来越少，更新设备的相对优势反而增大，因此 ΔNPV 显著升高。")


# ========== 测试入口 ==========
if __name__ == "__main__":
    # 1. 手算验证（老师要求）
    manual_verification()

    # 2. 教材案例验证
    verify_textbook_case()

    # 3. 拓展案例展示
    verify_escalation_case()

    # 4. 简单自定义测试
    print("\n" + "=" * 70)
    print("简单自定义测试")
    old = {
        'trade_in': 100,
        'annual_cf': 50,
        'salvage': 10,
        'remaining_years': 5
    }
    new = {
        'price': 200,
        'annual_cf': 80,
        'salvage': 20,
        'life_years': 5
    }
    npv_val = calculate_delta_npv(old, new, 0.10)
    print(f"示例计算 ΔNPV = {npv_val} 万元")