"""
投资组合决策系统 - Streamlit主程序
多项目投资组合选择系统
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from core_algorithms import (
    Project, PortfolioOptimizer, compare_mutually_exclusive, 
    incremental_analysis, calculate_npv, calculate_irr, calculate_npvr
)
import json

st.set_page_config(
    page_title="投资组合决策系统",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #2ca02c;
        margin-top: 0.5rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    div[data-testid="stHorizontalBlock"] > div {
        min-width: 120px !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 16px;
        font-size: 14px;
    }
    section[data-testid="stSidebar"] > div > div {
        font-size: 14px;
    }
    .incremental-result {
        background-color: #f8f9fa;
        border-left: 4px solid #1f77b4;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    .key-metric {
        font-size: 1.2rem;
        font-weight: bold;
        color: #333;
    }
    .recommendation-box {
        background-color: #e8f5e9;
        border: 2px solid #4caf50;
        padding: 1rem;
        border-radius: 10px;
        margin-top: 1rem;
    }
    .warning-box {
        background-color: #fff3e0;
        border: 2px solid #ff9800;
        padding: 1rem;
        border-radius: 10px;
        margin-top: 1rem;
    }
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 100%;
    }
    section[data-testid="stSidebar"] {
        min-width: 250px !important;
        max-width: 280px !important;
    }
    .stTabs [data-baseweb="tab-panel"] {
        padding-top: 1rem;
    }
    .stPlotlyChart {
        height: 350px !important;
    }
    div[data-testid="stDataFrame"] {
        max-height: 400px;
        overflow: auto;
    }
    .stButton button {
        width: 100%;
    }
    .element-container {
        margin-bottom: 0.5rem;
    }
    .optimal-result {
        background-color: #e3f2fd;
        border: 2px solid #1976d2;
        padding: 1.5rem;
        border-radius: 10px;
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

if 'projects' not in st.session_state:
    st.session_state.projects = [
        {
            'name': '项目A-云计算平台',
            'initial_investment': 200.0,
            'cash_flows': [50.0, 60.0, 70.0, 65.0, 55.0],
            'discount_rate': 0.10,
            'dependencies': [],
            'mutually_exclusive': []
        },
        {
            'name': '项目B-智能仓储系统',
            'initial_investment': 150.0,
            'cash_flows': [30.0, 40.0, 55.0, 60.0, 50.0],
            'discount_rate': 0.10,
            'dependencies': [],
            'mutually_exclusive': ['项目E-电商物流中心']
        },
        {
            'name': '项目C-光伏发电站',
            'initial_investment': 250.0,
            'cash_flows': [70.0, 75.0, 80.0, 85.0, 90.0],
            'discount_rate': 0.10,
            'dependencies': [],
            'mutually_exclusive': []
        },
        {
            'name': '项目D-数据中心',
            'initial_investment': 300.0,
            'cash_flows': [60.0, 80.0, 110.0, 130.0, 120.0],
            'discount_rate': 0.10,
            'dependencies': ['项目A-云计算平台'],
            'mutually_exclusive': []
        },
        {
            'name': '项目E-电商物流中心',
            'initial_investment': 180.0,
            'cash_flows': [40.0, 50.0, 65.0, 70.0, 60.0],
            'discount_rate': 0.10,
            'dependencies': [],
            'mutually_exclusive': ['项目B-智能仓储系统']
        }
    ]
if 'budget' not in st.session_state:
    st.session_state.budget = 600.0
if 'default_discount_rate' not in st.session_state:
    st.session_state.default_discount_rate = 0.1
if 'editing_project' not in st.session_state:
    st.session_state.editing_project = None
if 'current_life_years' not in st.session_state:
    st.session_state.current_life_years = 5

def main():
    st.markdown('<h1 class="main-header">多项目投资组合选择系统</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align:center; color:#666;">基于NPV、IRR、NPVR的投资决策支持工具</p>', unsafe_allow_html=True)
    
    with st.sidebar:
        st.header("⚙️ 系统设置")
        st.session_state.budget = st.number_input(
            "预算约束（万元）", 
            min_value=100.0, 
            max_value=100000.0, 
            value=st.session_state.budget,
            step=100.0,
            help="投资组合优化的总预算上限"
        )
        
        st.session_state.default_discount_rate = st.number_input(
            "默认折现率",
            min_value=0.01,
            max_value=0.50,
            value=st.session_state.default_discount_rate,
            step=0.01,
            format="%.2f",
            help="新建项目时的默认折现率"
        )
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "项目管理", "单项目分析", "方案比较", "组合优化", "报告导出"
    ])
    
    with tab1:
        render_project_management()
    
    with tab2:
        render_single_analysis()
    
    with tab3:
        render_comparison()
    
    with tab4:
        render_optimization()
    
    with tab5:
        render_export()


def render_project_management():
    st.header("项目管理")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if st.session_state.editing_project is not None:
            st.subheader("编辑项目")
            edit_idx = st.session_state.editing_project
            proj = st.session_state.projects[edit_idx]
            
            with st.form("edit_form"):
                c1, c2 = st.columns(2)
                with c1:
                    edit_name = st.text_input("项目名称", value=proj['name'])
                    edit_investment = st.number_input("初始投资（万元）", min_value=1.0, value=proj['initial_investment'])
                with c2:
                    edit_discount = st.number_input(
                        "折现率", 
                        min_value=0.01, 
                        max_value=0.50, 
                        value=proj['discount_rate'],
                        step=0.01,
                        format="%.2f"
                    )
                    edit_life = st.slider("项目寿命期（年）", min_value=1, max_value=20, value=len(proj['cash_flows']), key="edit_life_slider")
                
                st.markdown("**各年现金流（万元）**")
                edit_cash_flows = []
                for i in range(edit_life):
                    default_val = proj['cash_flows'][i] if i < len(proj['cash_flows']) else 30.0 + i*5
                    cf = st.number_input(f"第{i+1}年", value=float(default_val), key=f"edit_cf_{i}", step=1.0)
                    edit_cash_flows.append(cf)
                
                existing_names = [p['name'] for j, p in enumerate(st.session_state.projects) if j != edit_idx]
                edit_deps = st.multiselect(
                    "依赖项目（可选）", 
                    options=existing_names,
                    default=proj.get('dependencies', []),
                    help="选择该项目依赖的前置项目"
                )
                
                edit_mutex = st.multiselect(
                    "互斥项目（可选）", 
                    options=existing_names,
                    default=proj.get('mutually_exclusive', []),
                    help="选择与该项目互斥的项目，这些项目不能同时出现在投资组合中"
                )
                
                c1, c2 = st.columns(2)
                with c1:
                    if st.form_submit_button("保存修改", type="primary"):
                        st.session_state.projects[edit_idx] = {
                            'name': edit_name,
                            'initial_investment': edit_investment,
                            'cash_flows': edit_cash_flows,
                            'discount_rate': edit_discount,
                            'dependencies': edit_deps,
                            'mutually_exclusive': edit_mutex
                        }
                        st.session_state.editing_project = None
                        st.success(f"项目 '{edit_name}' 已更新！")
                        st.rerun()
                with c2:
                    if st.form_submit_button("取消"):
                        st.session_state.editing_project = None
                        st.rerun()
        else:
            st.subheader("添加新项目")
            
            def update_life_years():
                st.session_state.current_life_years = st.session_state.add_life_slider
            
            life_years = st.slider(
                "项目寿命期（年）", 
                min_value=1, 
                max_value=20, 
                value=st.session_state.current_life_years, 
                key="add_life_slider",
                on_change=update_life_years
            )
            
            with st.form("project_form"):
                c1, c2 = st.columns(2)
                with c1:
                    project_name = st.text_input("项目名称", value=f"项目{len(st.session_state.projects)+1}")
                    initial_investment = st.number_input("初始投资（万元）", min_value=1.0, value=100.0)
                with c2:
                    discount_rate = st.number_input(
                        "折现率", 
                        min_value=0.01, 
                        max_value=0.50, 
                        value=st.session_state.default_discount_rate,
                        step=0.01,
                        format="%.2f",
                        help="可单独设置，默认使用系统默认折现率"
                    )
                
                st.markdown("**各年现金流（万元）**")
                cash_flows = []
                for i in range(st.session_state.current_life_years):
                    cf = st.number_input(f"第{i+1}年", value=30.0 + i*5, key=f"cf_{i}", step=1.0)
                    cash_flows.append(cf)
                
                existing_projects = [p['name'] for p in st.session_state.projects]
                dependencies = st.multiselect(
                    "依赖项目（可选）", 
                    options=existing_projects,
                    help="选择该项目依赖的前置项目"
                )
                
                mutually_exclusive = st.multiselect(
                    "互斥项目（可选）", 
                    options=existing_projects,
                    help="选择与该项目互斥的项目，这些项目不能同时出现在投资组合中"
                )
                
                submitted = st.form_submit_button("添加项目", type="primary")
                
                if submitted:
                    if not project_name:
                        st.error("请输入项目名称！")
                    elif any(p['name'] == project_name for p in st.session_state.projects):
                        st.error("项目名称已存在！")
                    else:
                        st.session_state.projects.append({
                            'name': project_name,
                            'initial_investment': initial_investment,
                            'cash_flows': cash_flows,
                            'discount_rate': discount_rate,
                            'dependencies': dependencies,
                            'mutually_exclusive': mutually_exclusive
                        })
                        st.success(f"项目 '{project_name}' 添加成功！")
                        st.rerun()
    
    with col2:
        st.subheader("快捷操作")
        
        if st.button("清空所有项目", use_container_width=True):
            st.session_state.projects = []
            st.session_state.editing_project = None
            st.rerun()
        
        st.markdown("---")
        st.subheader("项目统计")
        st.write(f"当前项目数: {len(st.session_state.projects)}")
        if st.session_state.projects:
            total_inv = sum(p['initial_investment'] for p in st.session_state.projects)
            st.write(f"总投资额: {total_inv:.2f} 万元")
    
    if st.session_state.projects:
        st.markdown("---")
        st.subheader("项目列表（点击编辑，点击删除）")
        
        for i, proj in enumerate(st.session_state.projects):
            with st.container():
                col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
                with col1:
                    st.write(f"**{proj['name']}**")
                with col2:
                    st.write(f"投资: {proj['initial_investment']:.2f}万元")
                with col3:
                    st.write(f"寿命: {len(proj['cash_flows'])}年")
                with col4:
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("编辑", key=f"edit_btn_{i}", help="编辑项目"):
                            st.session_state.editing_project = i
                            st.rerun()
                    with c2:
                        if st.button("删除", key=f"del_btn_{i}", help="删除项目"):
                            st.session_state.projects.pop(i)
                            if st.session_state.editing_project == i:
                                st.session_state.editing_project = None
                            st.rerun()


def render_single_analysis():
    st.header("单项目分析")
    
    if not st.session_state.projects:
        st.warning("请先在'项目管理'页面添加项目！")
        return
    
    project_names = [p['name'] for p in st.session_state.projects]
    selected_name = st.selectbox("选择要分析的项目", project_names)
    
    proj_data = next(p for p in st.session_state.projects if p['name'] == selected_name)
    project = Project(
        name=proj_data['name'],
        initial_investment=proj_data['initial_investment'],
        cash_flows=proj_data['cash_flows'],
        discount_rate=proj_data['discount_rate'],
        dependencies=proj_data.get('dependencies', []),
        mutually_exclusive=proj_data.get('mutually_exclusive', [])
    )
    
    if project.initial_investment > st.session_state.budget:
        st.error(f"警告：该项目初始投资 {project.initial_investment:.2f} 万元超出预算 {st.session_state.budget:.2f} 万元！")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("核心指标")
        
        m1, m2, m3, m4, m5 = st.columns(5)
        with m1:
            st.metric("NPV", f"{project.npv:.2f}万元", 
                     delta="可行" if project.npv > 0 else "不可行",
                     help="净现值，NPV>0表示项目可行")
        with m2:
            irr_display = f"{project.irr:.2%}" if project.irr else "N/A"
            st.metric("IRR", irr_display,
                     help="内部收益率，IRR>折现率表示项目可行")
        with m3:
            st.metric("PI", f"{project.profitability_index:.2f}",
                     help="盈利能力指数，PI>1表示项目可行")
        with m4:
            st.metric("NPVR", f"{project.npvr:.2f}",
                     help="净现值率，NPVR>0表示项目可行，反映单位投资创造的净现值")
        with m5:
            payback = f"{project.payback_period:.2f}年" if project.payback_period else "无法回收"
            st.metric("静态回收期", payback,
                     help="不考虑资金时间价值的投资回收期")
        
        st.markdown("---")
        st.subheader("决策建议")
        
        if project.npv > 0:
            if project.irr and project.irr > project.discount_rate:
                st.success(f"项目可行！NPV={project.npv:.2f}万元 > 0，IRR={project.irr:.2%} > 折现率{project.discount_rate:.2%}，NPVR={project.npvr:.2f}")
            else:
                st.warning(f"NPV为正但IRR低于折现率，建议进一步分析")
        else:
            st.error(f"项目不可行！NPV={project.npv:.2f}万元 < 0")
        
        st.markdown("---")
        st.subheader("详细数据")
        
        detail_df = pd.DataFrame({
            '年份': ['初始'] + [f'第{i+1}年' for i in range(len(project.cash_flows))],
            '现金流（万元）': [-project.initial_investment] + project.cash_flows,
            '折现因子': [1] + [1/((1+project.discount_rate)**(i+1)) for i in range(len(project.cash_flows))],
            '现值（万元）': [-project.initial_investment] + [project.cash_flows[i]/((1+project.discount_rate)**(i+1)) for i in range(len(project.cash_flows))]
        })
        st.dataframe(detail_df.style.format({'折现因子': '{:.4f}', '现值（万元）': '{:.2f}'}), 
                    use_container_width=True, hide_index=True)
    
    with col2:
        st.subheader("可视化分析")
        
        tab_viz1, tab_viz2, tab_viz3 = st.tabs(["现金流分析", "NPV构成", "关键指标"])
        
        with tab_viz1:
            fig1 = go.Figure()
            years = list(range(len(project.cash_flows) + 1))
            cash_flows_plot = [-project.initial_investment] + project.cash_flows
            
            colors = ['#E74C3C' if cf < 0 else '#27AE60' for cf in cash_flows_plot]
            
            fig1.add_trace(go.Bar(
                x=years,
                y=cash_flows_plot,
                marker_color=colors,
                text=[f'{cf:.1f}' for cf in cash_flows_plot],
                textposition='outside',
                name='现金流',
                marker_line_width=2,
                marker_line_color='white'
            ))
            
            cumulative = np.cumsum(cash_flows_plot)
            fig1.add_trace(go.Scatter(
                x=years,
                y=cumulative,
                mode='lines+markers',
                name='累计现金流',
                line=dict(color='#3498DB', width=3),
                marker=dict(size=10, color='#2980B9', line=dict(width=2, color='white'))
            ))
            
            fig1.update_layout(
                title='现金流与累计现金流',
                xaxis_title='年份',
                yaxis_title='金额（万元）',
                height=400,
                hovermode='x unified',
                plot_bgcolor='rgba(248,249,250,0.8)',
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            fig1.update_xaxes(gridcolor='white')
            fig1.update_yaxes(gridcolor='lightgray')
            st.plotly_chart(fig1, use_container_width=True)
        
        with tab_viz2:
            pv_values = [-project.initial_investment] + [project.cash_flows[i]/((1+project.discount_rate)**(i+1)) for i in range(len(project.cash_flows))]
            labels = ['初始投资'] + [f'第{i+1}年现值' for i in range(len(project.cash_flows))]
            colors_pie = ['#E74C3C'] + ['#3498DB', '#2ECC71', '#F39C12', '#9B59B6', '#1ABC9C', '#E67E22', '#16A085'][:len(project.cash_flows)]
            
            fig2 = go.Figure(data=[go.Pie(
                labels=labels,
                values=[abs(v) for v in pv_values],
                hole=0.4,
                marker_colors=colors_pie,
                textinfo='label+percent',
                textposition='outside',
                marker=dict(line=dict(color='white', width=2))
            )])
            
            fig2.update_layout(
                title='NPV构成（现值分布）',
                height=400,
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig2, use_container_width=True)
        
        with tab_viz3:
            metrics = ['NPV', 'IRR', 'PI', 'NPVR']
            values = [project.npv, (project.irr or 0) * 100, project.profitability_index, project.npvr]
            
            colors_radar = ['#3498DB', '#E74C3C', '#2ECC71', '#F39C12']
            
            fig3 = go.Figure()
            fig3.add_trace(go.Indicator(
                mode="gauge+number+delta",
                value=project.npv,
                title={'text': "NPV（万元）"},
                domain={'x': [0, 0.5], 'y': [0.5, 1]},
                gauge={
                    'axis': {'range': [-100, 100]},
                    'bar': {'color': "#3498DB"},
                    'steps': [
                        {'range': [-100, 0], 'color': "#FADBD8"},
                        {'range': [0, 100], 'color': "#D5F4E6"}],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 0}
                }
            ))
            
            fig3.add_trace(go.Indicator(
                mode="gauge+number",
                value=(project.irr or 0) * 100,
                title={'text': "IRR（%）"},
                domain={'x': [0.5, 1], 'y': [0.5, 1]},
                gauge={
                    'axis': {'range': [0, 30]},
                    'bar': {'color': "#E74C3C"},
                    'steps': [
                        {'range': [0, 10], 'color': "#FADBD8"},
                        {'range': [10, 30], 'color': "#D5F4E6"}],
                    'threshold': {
                        'line': {'color': "green", 'width': 4},
                        'thickness': 0.75,
                        'value': 10}
                }
            ))
            
            fig3.update_layout(
                height=400,
                grid={'rows': 2, 'columns': 2, 'pattern': "independent"}
            )
            st.plotly_chart(fig3, use_container_width=True)


def render_comparison():
    st.header("方案比较")
    
    if len(st.session_state.projects) < 2:
        st.warning("请至少添加2个项目才能进行比较！")
        return
    
    project_names = [p['name'] for p in st.session_state.projects]
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("项目方案比较")
        st.info("提示：选择要比较的项目，系统将计算各项目指标并进行排名")
        
        selected_for_compare = st.multiselect(
            "选择要比较的项目", 
            project_names,
            default=project_names[:min(3, len(project_names))]
        )
        
        if len(selected_for_compare) > 1:
            over_budget_projects = []
            projects_to_compare = []
            
            for name in selected_for_compare:
                proj_data = next(p for p in st.session_state.projects if p['name'] == name)
                if proj_data['initial_investment'] > st.session_state.budget:
                    over_budget_projects.append(name)
                else:
                    projects_to_compare.append(Project(
                        name=proj_data['name'],
                        initial_investment=proj_data['initial_investment'],
                        cash_flows=proj_data['cash_flows'],
                        discount_rate=proj_data['discount_rate']
                    ))
            
            if over_budget_projects:
                st.error(f"以下项目超出预算 {st.session_state.budget:.2f} 万元，无法进行比较：{', '.join(over_budget_projects)}")
                st.warning("请选择投资额在预算范围内的项目进行比较！")
            
            if len(projects_to_compare) > 1:
                comparison_result = compare_mutually_exclusive(projects_to_compare)
                
                st.markdown("---")
                st.markdown("### 比较结果")
                
                st.markdown("**排名结果**")
                st.write(f"按NPV排名: {' > '.join(comparison_result['ranking_by_npv'])}")
                st.write(f"按IRR排名: {' > '.join(comparison_result['ranking_by_irr'])}")
                st.write(f"按NPVR排名: {' > '.join(comparison_result['ranking_by_npvr'])}")
                
                comparison_df = pd.DataFrame(comparison_result['projects'])
                comparison_df = comparison_df.round(2)
                st.dataframe(comparison_df, use_container_width=True, hide_index=True)
                
                st.success(f"**推荐选择**: {comparison_result['best_by_npv']}（NPV最高）")
            elif len(selected_for_compare) == 1:
                st.warning("请至少选择2个项目进行比较")
    
    with col2:
        st.subheader("增量分析")
        st.info("增量分析用于比较两个互斥项目的优劣，通过计算增量投资的效益来决策")
        
        col_a, col_b = st.columns(2)
        with col_a:
            proj_a = st.selectbox("项目A", project_names, key="proj_a")
        with col_b:
            proj_b = st.selectbox("项目B", project_names, key="proj_b", index=1 if len(project_names) > 1 else 0)
        
        if st.button("进行增量分析", type="primary"):
            proj_data_a = next(p for p in st.session_state.projects if p['name'] == proj_a)
            proj_data_b = next(p for p in st.session_state.projects if p['name'] == proj_b)
            
            project_a = Project(
                name=proj_data_a['name'],
                initial_investment=proj_data_a['initial_investment'],
                cash_flows=proj_data_a['cash_flows'],
                discount_rate=proj_data_a['discount_rate']
            )
            project_b = Project(
                name=proj_data_b['name'],
                initial_investment=proj_data_b['initial_investment'],
                cash_flows=proj_data_b['cash_flows'],
                discount_rate=proj_data_b['discount_rate']
            )
            
            over_budget_projects = []
            if project_a.initial_investment > st.session_state.budget:
                over_budget_projects.append(project_a.name)
            if project_b.initial_investment > st.session_state.budget:
                over_budget_projects.append(project_b.name)
            
            if over_budget_projects:
                st.error(f"以下项目超出预算 {st.session_state.budget:.2f} 万元，无法进行比较：{', '.join(over_budget_projects)}")
                st.warning("请选择投资额在预算范围内的项目进行比较！")
            else:
                result = incremental_analysis(project_a, project_b)
                
                larger_project = project_b if project_b.initial_investment >= project_a.initial_investment else project_a
                smaller_project = project_a if project_b.initial_investment >= project_a.initial_investment else project_b
                
                st.markdown("---")
                st.markdown("### 增量分析结果")
                
                st.markdown(f"**比较对象**: {smaller_project.name}（投资较小） vs {larger_project.name}（投资较大）")
                
                st.markdown("---")
                st.markdown("#### 关键指标")
                
                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    st.metric("增量投资", f"{result['delta_investment']:.2f}万元", 
                             help=f"两项目投资差额：{larger_project.initial_investment:.2f} - {smaller_project.initial_investment:.2f}")
                with m2:
                    delta_npv_color = "可行" if result['delta_npv'] > 0 else "不可行"
                    st.metric("增量NPV", f"{result['delta_npv']:.2f}万元", delta=delta_npv_color,
                             help="增量投资的净现值，>0表示增量投资值得")
                with m3:
                    irr_str = f"{result['delta_irr']:.2%}" if result['delta_irr'] else "N/A"
                    st.metric("增量IRR", irr_str,
                             help="增量投资的内部收益率")
                with m4:
                    st.metric("增量NPVR", f"{result['delta_npvr']:.2f}",
                             help="增量NPV与增量投资的比值")
                
                st.markdown("---")
                st.markdown("#### 最终建议")
                
                if result['delta_npv'] > 0 and result['delta_irr'] and result['delta_irr'] > project_a.discount_rate:
                    st.markdown(f"""
                    <div class="recommendation-box">
                        <h4>推荐选择：{larger_project.name}</h4>
                        <p><strong>理由：</strong></p>
                        <ul>
                            <li>增量NPV = {result['delta_npv']:.2f}万元 > 0，增量投资能创造价值</li>
                            <li>增量IRR = {result['delta_irr']:.2%} > 折现率 {project_a.discount_rate:.2%}，增量投资收益率达标</li>
                            <li>增量NPVR = {result['delta_npvr']:.2f}，单位增量投资创造 {result['delta_npvr']:.2f} 元净现值</li>
                        </ul>
                        <p><strong>结论：</strong>多投资的{result['delta_investment']:.2f}万元是值得的，选择投资较大的项目。</p>
                    </div>
                    """, unsafe_allow_html=True)
                elif result['delta_npv'] > 0:
                    st.markdown(f"""
                    <div class="recommendation-box">
                        <h4>推荐选择：{larger_project.name}</h4>
                        <p><strong>理由：</strong></p>
                        <ul>
                            <li>增量NPV = {result['delta_npv']:.2f}万元 > 0，增量投资能创造价值</li>
                            <li>增量NPVR = {result['delta_npvr']:.2f}，单位增量投资创造 {result['delta_npvr']:.2f} 元净现值</li>
                        </ul>
                        <p><strong>结论：</strong>增量投资有正收益，建议选择投资较大的项目。</p>
                    </div>
                    """, unsafe_allow_html=True)
                elif result['delta_npv'] < 0:
                    st.markdown(f"""
                    <div class="warning-box">
                        <h4>推荐选择：{smaller_project.name}</h4>
                        <p><strong>理由：</strong></p>
                        <ul>
                            <li>增量NPV = {result['delta_npv']:.2f}万元 < 0，增量投资不经济</li>
                            <li>增量NPVR = {result['delta_npvr']:.2f}，增量投资会损失价值</li>
                        </ul>
                        <p><strong>结论：</strong>多投资的{result['delta_investment']:.2f}万元不值得，选择投资较小的项目。</p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.info(f"**两个项目无差异**：增量NPV=0，两个项目等效。")
    
    if len(selected_for_compare) > 1:
        st.markdown("---")
        st.markdown("### 可视化对比")
        
        names = [r['name'] for r in comparison_result['projects']]
        
        tab1, tab2 = st.tabs(["指标对比", "雷达图"])
        
        with tab1:
            col1, col2 = st.columns(2)
            
            project_colors = ['#E74C3C', '#3498DB', '#2ECC71', '#F39C12', '#9B59B6', '#1ABC9C', '#E67E22', '#16A085']
            
            with col1:
                fig_npv = go.Figure()
                npv_values = [r['npv'] for r in comparison_result['projects']]
                colors_npv = [project_colors[i % len(project_colors)] for i in range(len(names))]
                fig_npv.add_trace(go.Bar(
                    x=names, 
                    y=npv_values,
                    marker_color=colors_npv,
                    text=[f'{v:.2f}' for v in npv_values],
                    textposition='outside',
                    textfont=dict(size=16, color='black'),
                    marker_line_width=2,
                    marker_line_color='white'
                ))
                fig_npv.update_layout(
                    title='NPV对比（万元）',
                    xaxis_title='项目',
                    yaxis_title='NPV（万元）',
                    height=350,
                    margin=dict(t=60, b=40, l=40, r=40),
                    plot_bgcolor='rgba(248,249,250,0.8)',
                    font=dict(size=14)
                )
                fig_npv.update_yaxes(gridcolor='lightgray')
                fig_npv.update_xaxes(gridcolor='white')
                st.plotly_chart(fig_npv, use_container_width=True)
                
                fig_irr = go.Figure()
                irr_values = [r['irr'] if r['irr'] else 0 for r in comparison_result['projects']]
                colors_irr = [project_colors[i % len(project_colors)] for i in range(len(names))]
                fig_irr.add_trace(go.Bar(
                    x=names, 
                    y=irr_values,
                    marker_color=colors_irr,
                    text=[f'{v:.2%}' if v > 0 else 'N/A' for v in irr_values],
                    textposition='outside',
                    textfont=dict(size=16, color='black'),
                    marker_line_width=2,
                    marker_line_color='white'
                ))
                fig_irr.update_layout(
                    title='IRR对比',
                    xaxis_title='项目',
                    yaxis_title='IRR',
                    height=350,
                    margin=dict(t=60, b=40, l=40, r=40),
                    plot_bgcolor='rgba(248,249,250,0.8)',
                    font=dict(size=14)
                )
                fig_irr.update_yaxes(gridcolor='lightgray', tickformat='.0%')
                fig_irr.update_xaxes(gridcolor='white')
                st.plotly_chart(fig_irr, use_container_width=True)
                
                fig_pi = go.Figure()
                pi_values = [r['pi'] for r in comparison_result['projects']]
                colors_pi = [project_colors[i % len(project_colors)] for i in range(len(names))]
                fig_pi.add_trace(go.Bar(
                    x=names, 
                    y=pi_values,
                    marker_color=colors_pi,
                    text=[f'{v:.2f}' for v in pi_values],
                    textposition='outside',
                    textfont=dict(size=16, color='black'),
                    marker_line_width=2,
                    marker_line_color='white'
                ))
                fig_pi.update_layout(
                    title='PI对比（盈利能力指数）',
                    xaxis_title='项目',
                    yaxis_title='PI',
                    height=350,
                    margin=dict(t=60, b=40, l=40, r=40),
                    plot_bgcolor='rgba(248,249,250,0.8)',
                    font=dict(size=14)
                )
                fig_pi.update_yaxes(gridcolor='lightgray')
                fig_pi.update_xaxes(gridcolor='white')
                st.plotly_chart(fig_pi, use_container_width=True)
            
            with col2:
                fig_npvr = go.Figure()
                npvr_values = [r['npvr'] for r in comparison_result['projects']]
                colors_npvr = [project_colors[i % len(project_colors)] for i in range(len(names))]
                fig_npvr.add_trace(go.Bar(
                    x=names, 
                    y=npvr_values,
                    marker_color=colors_npvr,
                    text=[f'{v:.2f}' for v in npvr_values],
                    textposition='outside',
                    textfont=dict(size=16, color='black'),
                    marker_line_width=2,
                    marker_line_color='white'
                ))
                fig_npvr.update_layout(
                    title='NPVR对比（净现值率）',
                    xaxis_title='项目',
                    yaxis_title='NPVR',
                    height=350,
                    margin=dict(t=60, b=40, l=40, r=40),
                    plot_bgcolor='rgba(248,249,250,0.8)',
                    font=dict(size=14)
                )
                fig_npvr.update_yaxes(gridcolor='lightgray')
                fig_npvr.update_xaxes(gridcolor='white')
                st.plotly_chart(fig_npvr, use_container_width=True)
                
                fig_payback = go.Figure()
                payback_values = [r['payback_period'] if r['payback_period'] else 0 for r in comparison_result['projects']]
                colors_payback = [project_colors[i % len(project_colors)] for i in range(len(names))]
                fig_payback.add_trace(go.Bar(
                    x=names, 
                    y=payback_values,
                    marker_color=colors_payback,
                    text=[f'{v:.2f}年' if v > 0 else '无法回收' for v in payback_values],
                    textposition='outside',
                    textfont=dict(size=16, color='black'),
                    marker_line_width=2,
                    marker_line_color='white'
                ))
                fig_payback.update_layout(
                    title='静态回收期对比',
                    xaxis_title='项目',
                    yaxis_title='回收期（年）',
                    height=350,
                    margin=dict(t=60, b=40, l=40, r=40),
                    plot_bgcolor='rgba(248,249,250,0.8)',
                    font=dict(size=14)
                )
                fig_payback.update_yaxes(gridcolor='lightgray')
                fig_payback.update_xaxes(gridcolor='white')
                st.plotly_chart(fig_payback, use_container_width=True)
        
        with tab2:
            categories = ['NPV', 'IRR', 'PI', 'NPVR', '回收期']
            
            fig_radar = go.Figure()
            
            colors_radar = ['#E74C3C', '#3498DB', '#2ECC71', '#F39C12', '#9B59B6', '#1ABC9C', '#E67E22', '#16A085']
            
            for i, r in enumerate(comparison_result['projects']):
                npv_norm = (r['npv'] - min([p['npv'] for p in comparison_result['projects']])) / (max([p['npv'] for p in comparison_result['projects']]) - min([p['npv'] for p in comparison_result['projects']]) + 0.01)
                irr_norm = (r['irr'] if r['irr'] else 0) / (max([p['irr'] if p['irr'] else 0 for p in comparison_result['projects']]) + 0.01)
                pi_norm = (r['pi'] - min([p['pi'] for p in comparison_result['projects']])) / (max([p['pi'] for p in comparison_result['projects']]) - min([p['pi'] for p in comparison_result['projects']]) + 0.01)
                npvr_norm = (r['npvr'] - min([p['npvr'] for p in comparison_result['projects']])) / (max([p['npvr'] for p in comparison_result['projects']]) - min([p['npvr'] for p in comparison_result['projects']]) + 0.01)
                
                payback_list = [p['payback_period'] if p['payback_period'] else 999 for p in comparison_result['projects']]
                max_payback = max(payback_list)
                min_payback = min(payback_list)
                payback_norm = 1 - ((r['payback_period'] if r['payback_period'] else 999) - min_payback) / (max_payback - min_payback + 0.01)
                
                values = [npv_norm, irr_norm, pi_norm, npvr_norm, payback_norm]
                
                fig_radar.add_trace(go.Scatterpolar(
                    r=values + [values[0]],
                    theta=categories + [categories[0]],
                    fill='toself',
                    name=r['name'],
                    opacity=0.7,
                    line=dict(color=colors_radar[i % len(colors_radar)], width=3),
                    marker=dict(size=8, color=colors_radar[i % len(colors_radar)])
                ))
            
            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, 1]
                    )),
                showlegend=True,
                height=500,
                title='项目综合指标雷达图（归一化）'
            )
            st.plotly_chart(fig_radar, use_container_width=True)
            
            st.info("雷达图说明：各项指标已归一化处理，面积越大表示综合表现越好。回收期越短越好，因此归一化时做了反向处理。")


def render_optimization():
    st.header("投资组合优化")
    
    if not st.session_state.projects:
        st.warning("请先在'项目管理'页面添加项目！")
        return
    
    projects = []
    for proj_data in st.session_state.projects:
        projects.append(Project(
            name=proj_data['name'],
            initial_investment=proj_data['initial_investment'],
            cash_flows=proj_data['cash_flows'],
            discount_rate=proj_data['discount_rate'],
            dependencies=proj_data.get('dependencies', []),
            mutually_exclusive=proj_data.get('mutually_exclusive', [])
        ))
    
    optimizer = PortfolioOptimizer(projects, st.session_state.budget)
    
    st.markdown("---")
    st.subheader("算法执行结果")
    
    st.info("""
    **算法说明：**
    - **贪心法**：快速近似方法，按NPVR排序依次选择项目。在项目存在依赖关系时，可能无法找到最优解。
    - **穷举法**：枚举所有可能的组合，保证找到全局最优解。**推荐使用穷举法结果作为最终决策依据。**
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 贪心法（NPVR排序）")
        greedy_result = optimizer.greedy_optimize_by_npvr()
        
        st.markdown("**执行步骤：**")
        st.markdown("1. 计算每个项目的NPVR")
        st.markdown("2. 按NPVR降序排列项目")
        st.markdown("3. 依次选入项目，预算不够则跳过")
        
        st.markdown("**输出结果：**")
        st.metric("选中项目数", len(greedy_result[0]))
        st.metric("总投资额", f"{greedy_result[1]:.2f}万元")
        st.metric("总NPV", f"{greedy_result[2]:.2f}万元")
        st.metric("预算利用率", f"{greedy_result[1]/st.session_state.budget*100:.1f}%")
        
        if greedy_result[0]:
            st.write("**选中项目:**")
            for name in greedy_result[0]:
                proj = next(p for p in st.session_state.projects if p['name'] == name)
                st.write(f"- {name}: 投资{proj['initial_investment']}万元")
    
    with col2:
        st.markdown("### 穷举法（最优解）")
        exhaustive_result = optimizer.exhaustive_optimize()
        
        st.markdown("**执行步骤：**")
        st.markdown("1. 枚举所有可能的项目组合")
        st.markdown("2. 筛选满足预算约束的组合")
        st.markdown("3. 选择NPV最大的组合")
        
        st.markdown("**输出结果：**")
        st.metric("选中项目数", len(exhaustive_result[0]))
        st.metric("总投资额", f"{exhaustive_result[1]:.2f}万元")
        st.metric("总NPV", f"{exhaustive_result[2]:.2f}万元")
        st.metric("预算利用率", f"{exhaustive_result[1]/st.session_state.budget*100:.1f}%")
        
        if exhaustive_result[0]:
            st.write("**选中项目:**")
            for name in exhaustive_result[0]:
                proj = next(p for p in st.session_state.projects if p['name'] == name)
                st.write(f"- {name}: 投资{proj['initial_investment']}万元")
    
    st.markdown("---")
    st.subheader("两种算法比较")
    
    comparison = optimizer.compare_methods()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("NPV差异", 
                 f"{comparison['npv_difference_npvr_vs_exhaustive']:.2f}万元",
                 help="穷举法NPV - 贪心法NPV")
    with col2:
        if comparison['is_same_npvr']:
            st.metric("结果一致性", "两种方法结果相同")
        else:
            st.metric("结果一致性", "两种方法结果不同")
    with col3:
        if comparison['exhaustive']['total_npv'] > 0:
            efficiency = comparison['greedy_npvr']['total_npv']/comparison['exhaustive']['total_npv']*100
            st.metric("贪心有效率", f"{efficiency:.1f}%")
        else:
            st.metric("贪心有效率", "N/A")
    
    st.markdown("""
    **比较说明：**
    - **NPV差异**：穷举法NPV减去贪心法NPV，差值为0表示贪心法找到了最优解
    - **结果一致性**：两种方法选中的项目是否完全相同
    - **贪心有效率**：贪心法NPV占穷举法NPV的百分比，100%表示贪心法有效
    """)
    
    st.markdown("---")
    st.subheader("组合优化最优方案")
    
    if exhaustive_result[0]:
        optimal_projects = []
        total_npv = 0
        total_investment = 0
        for name in exhaustive_result[0]:
            proj = next(p for p in st.session_state.projects if p['name'] == name)
            project = Project(
                name=proj['name'],
                initial_investment=proj['initial_investment'],
                cash_flows=proj['cash_flows'],
                discount_rate=proj['discount_rate']
            )
            optimal_projects.append({
                'name': name,
                'investment': proj['initial_investment'],
                'npv': project.npv,
                'npvr': project.npvr,
                'irr': project.irr
            })
            total_npv += project.npv
            total_investment += proj['initial_investment']
        
        st.markdown(f"""
        <div class="optimal-result">
            <h4>最优投资组合</h4>
            <p><strong>选中项目：</strong>{', '.join(exhaustive_result[0])}</p>
            <p><strong>项目数量：</strong>{len(exhaustive_result[0])}个</p>
            <p><strong>总投资额：</strong>{total_investment:.2f}万元</p>
            <p><strong>总NPV：</strong>{total_npv:.2f}万元</p>
            <p><strong>预算利用率：</strong>{total_investment/st.session_state.budget*100:.1f}%</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("**各项目关键指标：**")
        optimal_df = pd.DataFrame(optimal_projects)
        optimal_df = optimal_df.round(2)
        st.dataframe(optimal_df, use_container_width=True, hide_index=True)
    else:
        st.warning("没有找到满足预算约束的项目组合！")
    
    st.markdown("---")
    st.subheader("NPV对比图")
    
    fig = go.Figure()
    
    methods = ['贪心法(NPVR)', '穷举法']
    npvs = [greedy_result[2], exhaustive_result[2]]
    
    fig.add_trace(go.Bar(
        name='总NPV',
        x=methods,
        y=npvs,
        marker_color=['purple', 'seagreen'],
        text=[f'{npv:.2f}' for npv in npvs],
        textposition='outside'
    ))
    
    fig.update_layout(
        title='两种方法NPV对比',
        xaxis_title='方法',
        yaxis_title='总NPV（万元）',
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)


def render_export():
    st.header("报告导出")
    
    if not st.session_state.projects:
        st.warning("请先添加项目！")
        return
    
    st.subheader("项目汇总")
    
    summary_data = []
    for proj_data in st.session_state.projects:
        project = Project(
            name=proj_data['name'],
            initial_investment=proj_data['initial_investment'],
            cash_flows=proj_data['cash_flows'],
            discount_rate=proj_data['discount_rate'],
            dependencies=proj_data.get('dependencies', []),
            mutually_exclusive=proj_data.get('mutually_exclusive', [])
        )
        summary_data.append({
            '项目名称': project.name,
            '初始投资(万元)': project.initial_investment,
            '寿命期(年)': project.life_years,
            '折现率': f"{project.discount_rate:.2%}",
            'NPV(万元)': f"{project.npv:.2f}",
            'IRR': f"{project.irr:.2%}" if project.irr else "N/A",
            'PI': f"{project.profitability_index:.2f}",
            'NPVR': f"{project.npvr:.2f}",
            '静态回收期(年)': f"{project.payback_period:.2f}" if project.payback_period else "无法回收",
            '依赖项目': ', '.join(project.dependencies) if project.dependencies else '无',
            '互斥项目': ', '.join(project.mutually_exclusive) if project.mutually_exclusive else '无'
        })
    
    summary_df = pd.DataFrame(summary_data)
    st.dataframe(summary_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.subheader("指标说明")
    st.markdown("""
    - **NPV（净现值）**: 项目寿命期内各年现金流折现值的总和，NPV>0表示项目可行
    - **IRR（内部收益率）**: 使NPV=0的折现率，IRR>折现率表示项目可行
    - **PI（盈利能力指数）**: 现金流现值与初始投资的比值，PI>1表示项目可行
    - **NPVR（净现值率）**: NPV与初始投资的比值，反映单位投资创造的净现值，NPVR>0表示项目可行
    - **静态回收期**: 不考虑资金时间价值，累计现金流等于初始投资所需的时间
    """)
    
    st.markdown("---")
    st.subheader("决策建议")
    
    projects = []
    for proj_data in st.session_state.projects:
        projects.append(Project(
            name=proj_data['name'],
            initial_investment=proj_data['initial_investment'],
            cash_flows=proj_data['cash_flows'],
            discount_rate=proj_data['discount_rate'],
            dependencies=proj_data.get('dependencies', []),
            mutually_exclusive=proj_data.get('mutually_exclusive', [])
        ))
    
    feasible_projects = [p for p in projects if p.npv > 0]
    
    if not feasible_projects:
        st.warning("当前所有项目的NPV均为负值，建议重新评估项目参数或调整折现率。")
    else:
        st.success(f"共有 {len(feasible_projects)} 个可行项目（NPV>0）")
        
        best_npv = max(projects, key=lambda p: p.npv)
        st.info(f"**NPV最高项目**: {best_npv.name}（NPV={best_npv.npv:.2f}万元）")
        
        best_npvr = max(projects, key=lambda p: p.npvr)
        st.info(f"**NPVR最高项目**: {best_npvr.name}（NPVR={best_npvr.npvr:.2f}）")
        
        optimizer = PortfolioOptimizer(projects, st.session_state.budget)
        optimal_result = optimizer.exhaustive_optimize()
        
        if optimal_result[0]:
            st.markdown("### 最优投资组合建议")
            
            total_investment = optimal_result[1]
            total_npv = optimal_result[2]
            budget_utilization = total_investment / st.session_state.budget * 100
            
            st.markdown(f"""
            <div class="optimal-result">
                <h4>推荐投资组合</h4>
                <p><strong>选中项目：</strong>{', '.join(optimal_result[0])}</p>
                <p><strong>项目数量：</strong>{len(optimal_result[0])}个</p>
                <p><strong>总投资额：</strong>{total_investment:.2f}万元</p>
                <p><strong>总NPV：</strong>{total_npv:.2f}万元</p>
                <p><strong>预算利用率：</strong>{budget_utilization:.1f}%</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("**组合优势分析：**")
            if budget_utilization >= 90:
                st.success(f"预算利用率高达{budget_utilization:.1f}%，资金使用效率优秀")
            elif budget_utilization >= 70:
                st.info(f"预算利用率为{budget_utilization:.1f}%，资金使用效率良好")
            else:
                st.warning(f"预算利用率仅为{budget_utilization:.1f}%，建议考虑增加投资项目或调整预算")
            
            if len(optimal_result[0]) == len(feasible_projects):
                st.success("所有可行项目均被选中，投资组合完整")
            else:
                st.info(f"在{len(feasible_projects)}个可行项目中选择了{len(optimal_result[0])}个，优化了资源配置")
        else:
            st.warning("在当前预算约束下，无法找到满足条件的投资组合。建议增加预算或调整项目参数。")
    
    st.markdown("---")
    st.subheader("导出选项")
    
    report_content = []
    report_content.append("=" * 80)
    report_content.append("投资组合决策系统 - 综合分析报告")
    report_content.append("=" * 80)
    report_content.append("")
    report_content.append("一、项目汇总")
    report_content.append("-" * 80)
    
    for proj_data in st.session_state.projects:
        project = Project(
            name=proj_data['name'],
            initial_investment=proj_data['initial_investment'],
            cash_flows=proj_data['cash_flows'],
            discount_rate=proj_data['discount_rate'],
            dependencies=proj_data.get('dependencies', []),
            mutually_exclusive=proj_data.get('mutually_exclusive', [])
        )
        report_content.append(f"\n项目名称: {project.name}")
        report_content.append(f"  初始投资: {project.initial_investment:.2f}万元")
        report_content.append(f"  寿命期: {project.life_years}年")
        report_content.append(f"  折现率: {project.discount_rate:.2%}")
        report_content.append(f"  NPV: {project.npv:.2f}万元")
        report_content.append(f"  IRR: {project.irr:.2%}" if project.irr else "  IRR: N/A")
        report_content.append(f"  PI: {project.profitability_index:.2f}")
        report_content.append(f"  NPVR: {project.npvr:.2f}")
        report_content.append(f"  静态回收期: {project.payback_period:.2f}年" if project.payback_period else "  静态回收期: 无法回收")
        report_content.append(f"  依赖项目: {', '.join(project.dependencies) if project.dependencies else '无'}")
        report_content.append(f"  互斥项目: {', '.join(project.mutually_exclusive) if project.mutually_exclusive else '无'}")
        report_content.append(f"  可行性: {'可行' if project.npv > 0 else '不可行'}")
    
    report_content.append("\n" + "=" * 80)
    report_content.append("二、决策建议与分析")
    report_content.append("=" * 80)
    
    feasible_projects = [p for p in projects if p.npv > 0]
    
    if not feasible_projects:
        report_content.append("\n当前所有项目的NPV均为负值，建议重新评估项目参数或调整折现率。")
    else:
        report_content.append(f"\n共有 {len(feasible_projects)} 个可行项目（NPV>0）")
        
        best_npv = max(projects, key=lambda p: p.npv)
        report_content.append(f"\nNPV最高项目: {best_npv.name}（NPV={best_npv.npv:.2f}万元）")
        
        best_npvr = max(projects, key=lambda p: p.npvr)
        report_content.append(f"NPVR最高项目: {best_npvr.name}（NPVR={best_npvr.npvr:.2f}）")
        
        optimizer = PortfolioOptimizer(projects, st.session_state.budget)
        optimal_result = optimizer.exhaustive_optimize()
        
        if optimal_result[0]:
            report_content.append("\n" + "-" * 80)
            report_content.append("最优投资组合建议")
            report_content.append("-" * 80)
            
            total_investment = optimal_result[1]
            total_npv = optimal_result[2]
            budget_utilization = total_investment / st.session_state.budget * 100
            
            report_content.append(f"\n推荐投资组合:")
            report_content.append(f"  选中项目: {', '.join(optimal_result[0])}")
            report_content.append(f"  项目数量: {len(optimal_result[0])}个")
            report_content.append(f"  总投资额: {total_investment:.2f}万元")
            report_content.append(f"  总NPV: {total_npv:.2f}万元")
            report_content.append(f"  预算利用率: {budget_utilization:.1f}%")
            
            report_content.append("\n组合优势分析:")
            if budget_utilization >= 90:
                report_content.append(f"  预算利用率高达{budget_utilization:.1f}%，资金使用效率优秀")
            elif budget_utilization >= 70:
                report_content.append(f"  预算利用率为{budget_utilization:.1f}%，资金使用效率良好")
            else:
                report_content.append(f"  预算利用率仅为{budget_utilization:.1f}%，建议考虑增加投资项目或调整预算")
            
            if len(optimal_result[0]) == len(feasible_projects):
                report_content.append("  所有可行项目均被选中，投资组合完整")
            else:
                report_content.append(f"  在{len(feasible_projects)}个可行项目中选择了{len(optimal_result[0])}个，优化了资源配置")
        else:
            report_content.append("\n在当前预算约束下，无法找到满足条件的投资组合。建议增加预算或调整项目参数。")
    
    report_content.append("\n" + "=" * 80)
    report_content.append("三、指标说明")
    report_content.append("=" * 80)
    report_content.append("\n- NPV（净现值）: 项目寿命期内各年现金流折现值的总和，NPV>0表示项目可行")
    report_content.append("- IRR（内部收益率）: 使NPV=0的折现率，IRR>折现率表示项目可行")
    report_content.append("- PI（盈利能力指数）: 现金流现值与初始投资的比值，PI>1表示项目可行")
    report_content.append("- NPVR（净现值率）: NPV与初始投资的比值，反映单位投资创造的净现值，NPVR>0表示项目可行")
    report_content.append("- 静态回收期: 不考虑资金时间价值，累计现金流等于初始投资所需的时间")
    report_content.append("\n" + "=" * 80)
    report_content.append("报告生成时间: " + pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S'))
    report_content.append("=" * 80)
    
    report_text = "\n".join(report_content)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        csv = summary_df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="导出CSV",
            data=csv,
            file_name="投资组合分析报告.csv",
            mime="text/csv"
        )
    
    with col2:
        json_data = json.dumps([p for p in st.session_state.projects], ensure_ascii=False, indent=2)
        st.download_button(
            label="导出JSON",
            data=json_data,
            file_name="投资组合数据.json",
            mime="application/json"
        )
    
    with col3:
        st.download_button(
            label="导出完整报告",
            data=report_text.encode('utf-8'),
            file_name="投资组合决策分析报告.txt",
            mime="text/plain"
        )


if __name__ == "__main__":
    main()
