"""
AI解释模块 - 使用OpenAI API对决策结果进行智能分析
"""

import json
from typing import Dict, List, Optional
from openai import OpenAI


def generate_ai_explanation(
    api_key: str,
    results: List[Dict],
    recommendation: Optional[Dict],
    budget: float,
    discount_rate: float,
    base_url: Optional[str] = None
) -> str:
    """
    调用OpenAI API生成决策结果的智能分析解释
    
    Parameters:
        api_key: OpenAI API密钥
        results: 各方案评估结果列表
        recommendation: 推荐方案（可能为None）
        budget: 预算上限
        discount_rate: 折现率
        base_url: API基础URL（可选，用于兼容第三方API）
    
    Returns:
        AI生成的解释文本
    """
    if not api_key:
        return "请先配置OpenAI API密钥以获取AI智能分析。"
    
    try:
        # 构建客户端
        client_kwargs = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)
        
        # 构建方案数据摘要
        plans_summary = []
        for r in results:
            plan_info = {
                "方案名称": r['plan_name'],
                "初始投资": f"{r['investment']:.2f}元",
                "月销售量": f"{r['monthly_sales']:.0f}件",
                "单价": f"{r['price']:.2f}元",
                "单位变动成本": f"{r['var_cost']:.2f}元",
                "月固定成本": f"{r['fixed_cost']:.2f}元",
                "月利润": f"{r['monthly_profit']:.2f}元",
                "年利润": f"{r['annual_profit']:.2f}元",
                "盈亏平衡点销售量": f"{r['bep_sales']:.0f}件/月",
                "是否达到盈亏平衡": "是" if r['is_bep_reached'] else "否",
                "NPV": f"{r['npv']:.2f}元",
                "IRR": f"{r['irr']*100:.2f}%",
                "投资回收期": f"{r['payback_period']:.1f}个月" if r['payback_period'] != float('inf') else "无法回收",
                "总投资回报率": f"{r['total_return_rate']*100:.2f}%",
                "NPV是否为正": "是" if r['is_npv_positive'] else "否",
                "IRR是否高于折现率": "是" if r['is_irr_above_discount'] else "否"
            }
            plans_summary.append(plan_info)
        
        # 构建推荐信息
        if recommendation:
            rec_info = {
                "推荐方案": recommendation['plan_name'],
                "推荐理由": "该方案在满足预算约束、NPV>0、IRR>折现率、销售量超过盈亏平衡点的所有方案中，NPV最大"
            }
        else:
            rec_info = "当前没有符合条件的推荐方案"
        
        # 构建提示词
        prompt = f"""你是一位智能决策分析专家。请根据以下校园智能售货机选址决策分析结果，提供专业的分析解释和建议。

【决策背景】
校园智能售货机选址决策，共有{len(results)}个备选方案。
预算上限：{budget:.2f}元
折现率：{discount_rate*100:.1f}%

【各方案详细数据】
{json.dumps(plans_summary, ensure_ascii=False, indent=2)}

【推荐结果】
{json.dumps(rec_info, ensure_ascii=False, indent=2) if isinstance(rec_info, dict) else rec_info}

请从以下几个方面进行分析（使用中文回答）：
1. **整体分析**：简要概述各方案的整体表现
2. **关键指标对比**：对比各方案的NPV、IRR、投资回收期等关键指标
3. **盈亏平衡分析**：分析各方案的盈亏平衡情况
4. **风险分析**：分析各方案的潜在风险
5. **最终建议**：给出明确的决策建议和理由

请用专业但易懂的语言，帮助决策者理解这些数据背后的含义。"""
        
        # 调用API（兼容新旧版本openai库）
        try:
            # 新版 openai >= 1.0 使用 chat.completions.create
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            explanation = response.choices[0].message.content
        except AttributeError:
            # 旧版 openai < 1.0 使用 completions.create
            response = client.completions.create(
                model="gpt-4o-mini",
                prompt=prompt,
                temperature=0.7,
                max_tokens=2000
            )
            explanation = response.choices[0].text
        
        return explanation
        
    except Exception as e:
        return f"AI分析生成失败：{str(e)}"
