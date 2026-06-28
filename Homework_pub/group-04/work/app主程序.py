"""
多项目投资组合选择系统 - Streamlit 主程序
成员B负责：界面开发 + 可视化

【修复版本 v3】
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

# 导入算法模块
try:
    from models import (
        calculate_npv, calculate_irr, calculate_npv_ratio,
        greedy_selection, exhaustive_selection,
        calculate_risk_metrics, calculate_risk_adjusted_npv
    )
except ImportError as e:
    st.error(f"无法导入 models.py: {e}")
    st.stop()

# ========== 页面配置 ==========
st.set_page_config(
    page_title="多项目投资组合选择系统",
    page_icon="📊",
    layout="wide"
)

# ========== 默认数据 ==========
DEFAULT_PROJECTS = [
    {"id": "A", "name": "生产线升级", "investment": 200, "cashflows": [60, 60, 60, 60, 60], "life": 5},
    {"id": "B", "name": "仓库扩建", "investment": 300, "cashflows": [80, 80, 80, 80, 80], "life": 5},
    {"id": "C", "name": "研发投入", "investment": 150, "cashflows": [50, 50, 50, 50, 50], "life": 5},
    {"id": "D", "name": "营销推广", "investment": 250, "cashflows": [70, 70, 70, 70, 70], "life": 5},
]

# ========== Session初始化 ==========
if 'projects_raw' not in st.session_state:
    st.session_state.projects_raw = DEFAULT_PROJECTS.copy()

# ========== 工具函数 ==========
def parse_cashflows(text):
    """解析现金流文本"""
    if isinstance(text, list):
        return [float(x) for x in text]
    if not text or pd.isna(text):
        return [60, 60, 60, 60, 60]
    text = str(text).strip()
    # 尝试列表格式 [1,2,3]
    if text.startswith('['):
        try:
            import ast
            return [float(x) for x in ast.literal_eval(text)]
        except:
            pass
    # 尝试逗号分隔 1,2,3
    try:
        return [float(x.strip()) for x in text.split(',') if x.strip()]
    except:
        return [60, 60, 60, 60, 60]

def get_projects():
    """获取项目数据（从data_editor转换）"""
    editor_key = "project_editor"
    if editor_key in st.session_state:
        df = st.session_state[editor_key]
        if isinstance(df, pd.DataFrame):
            projects = []
            for _, row in df.iterrows():
                if pd.isna(row.get('id')) or str(row.get('id')).strip() == '':
                    continue
                cf = parse_cashflows(row.get('cashflows', []))
                life = int(row.get('life', len(cf))) if not pd.isna(row.get('life')) else len(cf)
                projects.append({
                    'id': str(row.get('id', '')).strip(),
                    'name': str(row.get('name', '')).strip(),
                    'investment': float(row.get('investment', 0)) if not pd.isna(row.get('investment')) else 0,
                    'cashflows': cf,
                    'life': life
                })
            return projects
    return DEFAULT_PROJECTS.copy()

def calc_metrics(projects, rate, risk_adj=False, beta=1.0):
    """计算指标"""
    results = []
    for p in projects:
        try:
            cf = list(p.get('cashflows', []))
            inv = float(p.get('investment', 0))
            life = int(p.get('life', len(cf)))
            
            if not cf or inv <= 0:
                continue
            
            while len(cf) < life:
                cf.append(0)
            
            rates_list = [rate] * life
            npv = calculate_npv(cf, rates_list, inv)
            irr = calculate_irr(cf, inv) or 0
            npvr = calculate_npv_ratio(npv, inv) if inv else 0
            risk = calculate_risk_metrics(cf)
            
            if risk_adj:
                npv = calculate_risk_adjusted_npv(cf, rate, inv, beta=beta)
            
            results.append({
                'id': p['id'],
                'name': p['name'],
                'investment': inv,
                'life': life,
                'npv': npv,
                'irr': irr,
                'npvr': npvr,
                'std': risk['std'],
                'cv': risk['cv'],
                'cashflows': cf[:life]
            })
        except Exception as e:
            continue
    return results

# ========== 侧边栏 ==========
with st.sidebar:
    st.title("⚙️ 参数设置")
    
    # 操作按钮
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 重置", use_container_width=True):
            st.session_state.projects_raw = DEFAULT_PROJECTS.copy()
            st.rerun()
    with col2:
        if st.button("🗑️ 清空", use_container_width=True):
            st.session_state.projects_raw = []
            st.rerun()
    
    st.divider()
    st.header("📁 项目列表")
    st.caption("💡 直接编辑表格")
    
    # 项目数据编辑器
    display_df = pd.DataFrame(st.session_state.projects_raw)
    if display_df.empty:
        display_df = pd.DataFrame(DEFAULT_PROJECTS)
    
    # 确保列存在
    for col in ['id', 'name', 'investment', 'cashflows', 'life']:
        if col not in display_df.columns:
            display_df[col] = [''] * len(display_df) if len(display_df) > 0 else ['']
    
    # 转换cashflows为字符串显示
    display_df['cashflows'] = display_df['cashflows'].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )
    
    edited_df = st.data_editor(
        display_df,
        num_rows="dynamic",
        column_config={
            "id": st.column_config.TextColumn("编号", width="small"),
            "name": st.column_config.TextColumn("名称", width="medium"),
            "investment": st.column_config.NumberColumn("投资(万)", min_value=0, step=10, format="%.0f"),
            "cashflows": st.column_config.TextColumn("现金流格式[60,60,60]", width="large"),
            "life": st.column_config.NumberColumn("寿命", min_value=1, max_value=30, width="small"),
        },
        hide_index=True,
        key="project_editor"
    )
    
    st.divider()
    st.header("💰 预算与折现率")
    budget = st.number_input("总预算(万)", min_value=0, value=500, step=50, key="budget")
    discount_rate = st.slider("基准折现率(%)", 1, 20, 10, key="rate") / 100
    
    st.divider()
    st.header("📋 约束条件")
    mutex_input = st.text_input("互斥组 (如:A,B)", value="A,B", key="mutex")
    deps_input = st.text_input("依赖关系 (如:C;D)", value="C;D", key="deps")
    
    # 解析约束
    mutex_groups = []
    parts = [p.strip() for p in mutex_input.replace('，', ',').split(',')]
    if len(parts) >= 2:
        mutex_groups = [parts]
    
    dependencies = []
    for dep in deps_input.replace('，', ',').split(','):
        ps = [p.strip() for p in dep.split(';')]
        if len(ps) == 2:
            dependencies.append((ps[0], ps[1]))
    
    st.divider()
    st.header("📉 风险参数")
    use_risk = st.checkbox("启用风险调整", key="risk")
    beta = 1.0
    if use_risk:
        beta = st.slider("Beta系数", 0.5, 2.0, 1.0, 0.1, key="beta")

# ========== 获取数据并计算 ==========
projects = get_projects()
metrics = calc_metrics(projects, discount_rate, use_risk, beta)

# ========== 主界面 ==========
st.title("📊 多项目投资组合选择系统")
st.markdown("**智能决策理论与方法 · 第2章作业**")

tabs = st.tabs(["📋 项目概览", "⚡ 算法对比", "📈 敏感性分析", "🔗 依赖网络图"])

# -------- Tab1: 项目概览 --------
with tabs[0]:
    st.header("项目指标一览")
    
    if metrics:
        # 指标表格
        df = pd.DataFrame(metrics)[['id', 'name', 'investment', 'life', 'npv', 'irr', 'npvr', 'cv']]
        df.columns = ['编号', '名称', '投资(万)', '寿命', 'NPV(万)', 'IRR', 'NPVR', '变异系数']
        df['NPV(万)'] = df['NPV(万)'].round(2)
        df['IRR'] = df['IRR'].apply(lambda x: f"{x*100:.2f}%")
        df['NPVR'] = df['NPVR'].round(4)
        df['变异系数'] = df['变异系数'].round(4)
        st.dataframe(df, hide_index=True, use_container_width=True)
        
        # 统计
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("项目数量", len(metrics))
        with col2:
            st.metric("总投资需求", f"{sum(p['investment'] for p in metrics):.0f}万")
        with col3:
            st.metric("NPV总和", f"{sum(p['npv'] for p in metrics):.2f}万")
        with col4:
            st.metric("NPV>0", f"{len([p for p in metrics if p['npv']>0])}个")
        
        # NPV图
        fig = px.bar(df, x='编号', y='NPV(万)', title="各项目NPV对比", color='NPV(万)', color_continuous_scale='RdYlGn')
        fig.add_hline(y=0, line_dash="dash", line_color="gray")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("请在左侧添加项目数据")

# -------- Tab2: 算法对比 --------
with tabs[1]:
    st.header("⚡ 贪心法 vs 穷举法")
    
    if metrics:
        algo_projs = [{'id': p['id'], 'name': p['name'], 'investment': p['investment'], 
                       'cashflows': p['cashflows'], 'life': p['life']} for p in metrics]
        
        # 运行算法
        greedy_npv, greedy_cost, greedy_res = 0, 0, []
        exhaustive_npv, exhaustive_cost, exhaustive_res = 0, 0, []
        
        try:
            greedy_res, greedy_npv, greedy_cost = greedy_selection(
                algo_projs, budget, discount_rate, mutex_groups, dependencies
            )
        except:
            pass
        
        try:
            exhaustive_res, exhaustive_npv, exhaustive_cost = exhaustive_selection(
                algo_projs, budget, discount_rate, mutex_groups, dependencies
            )
        except:
            pass
        
        # 结果展示
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("⚡ 贪心法")
            if greedy_res:
                st.write(f"**选中:** {', '.join([p['id'] for p in greedy_res])}")
                st.write(f"**投资:** {greedy_cost:.0f}万 | **NPV:** {greedy_npv:.2f}万")
            else:
                st.warning("无可行解")
        
        with col2:
            st.subheader("🔍 穷举法")
            if exhaustive_res:
                st.write(f"**选中:** {', '.join([p['id'] for p in exhaustive_res])}")
                st.write(f"**投资:** {exhaustive_cost:.0f}万 | **NPV:** {exhaustive_npv:.2f}万")
            else:
                st.warning("无可行解")
        
        # 对比结论
        if greedy_res and exhaustive_res:
            diff = exhaustive_npv - greedy_npv
            if abs(diff) < 0.01:
                st.success("✅ 两种算法结果相同")
            elif diff > 0:
                st.warning(f"🔴 穷举法更优，多赚 {diff:.2f}万")
            else:
                st.info(f"🟢 贪心法更优！")
        
        # 对比图
        fig = go.Figure()
        fig.add_trace(go.Bar(name='贪心法', x=['NPV(万)', '投资(万)'], 
                            y=[greedy_npv, greedy_cost], marker_color='#FF6B6B'))
        fig.add_trace(go.Bar(name='穷举法', x=['NPV(万)', '投资(万)'], 
                            y=[exhaustive_npv, exhaustive_cost], marker_color='#4ECDC4'))
        fig.update_layout(title="算法对比", barmode='group', height=350)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("请先添加项目数据")

# -------- Tab3: 敏感性分析 --------
with tabs[2]:
    st.header("📈 敏感性分析")
    
    if metrics:
        rate_range = st.slider("折现率范围(%)", 1, 25, (5, 15), key="rate_range")
        r_min, r_max = rate_range[0]/100, rate_range[1]/100
        
        # 折线图数据
        sens_data = []
        for r in np.linspace(r_min, r_max, 50):
            for p in metrics:
                cf = p['cashflows'][:p['life']]
                npv = calculate_npv(cf, [r]*p['life'], p['investment'])
                sens_data.append({'折现率': f"{r*100:.1f}%", '项目': p['name'], 'NPV': npv})
        
        fig = px.line(pd.DataFrame(sens_data), x='折现率', y='NPV', color='项目', title="NPV vs 折现率")
        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, use_container_width=True)
        
        # IRR
        st.subheader("🎯 各项目IRR")
        for p in metrics:
            irr = calculate_irr(p['cashflows'], p['investment'])
            if irr and 0 < irr < 1:
                st.write(f"**{p['name']}**: {irr*100:.2f}%")
    else:
        st.info("请先添加项目数据")

# -------- Tab4: 依赖网络图 --------
with tabs[3]:
    st.header("🔗 项目关系图")
    
    if metrics:
        fig = go.Figure()
        for p in metrics:
            color = '#4ECDC4' if p['npv'] > 0 else '#FF6B6B'
            size = 20 + p['investment'] / 20
            fig.add_trace(go.Scatter(
                x=[p['npvr']], y=[0],
                mode='markers+text',
                marker=dict(size=size, color=color),
                text=[f"{p['id']}<br>{p['name']}<br>NPV:{p['npv']:.1f}"],
                textposition="top center",
                name=p['id'],
                hoverinfo='text'
            ))
        
        # 依赖箭头
        for pre_id, post_id in dependencies:
            pre = next((p for p in metrics if p['id']==pre_id), None)
            post = next((p for p in metrics if p['id']==post_id), None)
            if pre and post:
                fig.add_annotation(x=pre['npvr'], y=0, ax=post['npvr'], ay=0,
                    xref='x', yref='y', axref='x', ayref='y',
                    showarrow=True, arrowhead=2, arrowcolor='orange')
        
        fig.update_layout(title="项目关系（X=NPVR，大小=投资，颜色=NPV）", 
                         showlegend=False, height=350)
        st.plotly_chart(fig, use_container_width=True)
        
        col1, col2 = st.columns(2)
        col1.markdown("🟢 绿色: NPV>0 | 🔴 红色: NPV<0")
    else:
        st.info("请先添加项目数据")
    
    st.divider()
    st.markdown("""
    | 约束 | 说明 |
    |------|------|
    | 预算约束 | 总投资 ≤ 预算 |
    | 互斥 | 同组只能选一个 |
    | 依赖 | 选后者必须先选前者 |
    """)

st.divider()
st.caption("多项目投资组合选择系统 | 智能决策理论与方法 | 成员B开发")
