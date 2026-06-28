"""
extensions.py
设备更新决策 - 拓展功能模块
作者：C
"""

from calculator import calculate_delta_npv, annuity_pv_factor, pv_factor


def calculate_maintenance_increasing(old_device, new_device, discount_rate,
                                     maintenance_growth_rate=0.05):
    """
    拓展功能1：旧设备维护成本逐年递增
    更真实地反映旧设备随着使用年限增加，维修费用上升

    参数:
        old_device: 旧设备参数字典
        new_device: 新设备参数字典
        discount_rate: 折现率
        maintenance_growth_rate: 维护成本年增长率（默认5%）

    返回:
        npv: 考虑维护成本递增后的增量净现值
        delta_cashflows: 逐年增量现金流列表
    """
    years = max(old_device['remaining_years'], new_device['life_years'])

    # 计算逐年变化的年增量现金流
    delta_cashflows = []
    for t in range(1, years + 1):
        # 旧设备的年现金净流入每年下降（因维护成本上升）
        # 下降率 = maintenance_growth_rate
        old_cf_this_year = old_device['annual_cf'] * (1 - maintenance_growth_rate) ** (t - 1)
        delta_cf = new_device['annual_cf'] - old_cf_this_year
        delta_cashflows.append(delta_cf)

    # 计算增量NPV
    initial_investment = new_device['price'] - old_device['trade_in']
    npv = -initial_investment

    for t, cf in enumerate(delta_cashflows, start=1):
        npv += cf * pv_factor(discount_rate, t)

    # 残值处理
    old_salvage_pv = old_device['salvage'] * pv_factor(discount_rate, old_device['remaining_years'])
    new_salvage_pv = new_device['salvage'] * pv_factor(discount_rate, new_device['life_years'])
    npv += (new_salvage_pv - old_salvage_pv)

    return round(npv, 2), delta_cashflows


def compare_scenarios(old_device, new_device, discount_rate):
    """
    拓展功能2：对比不同场景的计算结果
    场景1：不考虑维护成本递增（标准）
    场景2：考虑维护成本递增（拓展）
    """
    # 标准场景
    standard_npv = calculate_delta_npv(old_device, new_device, discount_rate)

    # 拓展场景
    extended_npv, _ = calculate_maintenance_increasing(old_device, new_device, discount_rate)

    result = {
        'standard_npv': standard_npv,
        'extended_npv': extended_npv,
        'difference': round(extended_npv - standard_npv, 2),
        'conclusion': '考虑维护成本后，更新设备更划算' if extended_npv > standard_npv else '维护成本影响不大'
    }

    return result


# 测试函数（验证拓展功能）
if __name__ == "__main__":
    print("=" * 50)
    print("拓展功能测试")
    print("=" * 50)

    # 使用教材数据测试
    old = {
        'trade_in': 190,
        'annual_cf': 35,
        'salvage': 0,
        'remaining_years': 15
    }
    new = {
        'price': 440,
        'annual_cf': 78,
        'salvage': 20,
        'life_years': 15
    }

    # 测试维护成本递增
    npv_ext, cf_list = calculate_maintenance_increasing(old, new, 0.10)
    print(f"考虑维护成本递增后的 ΔNPV：{npv_ext} 万元")

    # 测试场景对比
    comparison = compare_scenarios(old, new, 0.10)
    print(f"标准场景 ΔNPV：{comparison['standard_npv']} 万元")
    print(f"拓展场景 ΔNPV：{comparison['extended_npv']} 万元")
    print(f"差异：{comparison['difference']} 万元")
    print(f"结论：{comparison['conclusion']}")