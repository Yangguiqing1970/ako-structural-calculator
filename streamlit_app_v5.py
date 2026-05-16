#!/usr/bin/env python3
"""
陶粒混凝土结构计算器 Streamlit 界面 v5.0
阿格建筑科技有限公司
在线访问地址：https://share.streamlit.io
"""

import streamlit as st
import pandas as pd
from ako_structural_calculator_v5 import (
    WallPanelCalculator, WallInput, WallResult,
    ColumnCalculator, ColumnInput, ColumnResult,
    RebarDesigner, RebarDesignScheme,
    CONCRETE_DB, STEEL_COLUMN_DB, SECTION_CLASS_DB
)


# ============================================
# 页面配置
# ============================================

st.set_page_config(
    page_title="阿格结构计算器 v5.0",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        color: #1a5276;
        text-align: center;
        padding: 1rem 0;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #2874a6;
        text-align: center;
        padding: 0.5rem 0;
    }
    .result-box {
        background-color: #eaf2f8;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3498db;
    }
    .warning-box {
        background-color: #fef9e7;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #f39c12;
    }
    .error-box {
        background-color: #fadbd8;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #e74c3c;
    }
    .success-box {
        background-color: #d5f5e3;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #27ae60;
    }
</style>
""", unsafe_allow_html=True)


# ============================================
# 工具函数
# ============================================

def check_mark(passed: bool) -> str:
    """返回勾或叉"""
    return "✅" if passed else "❌"

def ratio_mark(ratio: float, limit: float = 1.0) -> str:
    """根据比值返回标记"""
    if ratio <= limit * 0.8:
        return f"✅ {ratio:.3f}"
    elif ratio <= limit:
        return f"⚠️ {ratio:.3f}"
    else:
        return f"❌ {ratio:.3f}"


# ============================================
# Tab 1: 墙板结构验算
# ============================================

def render_wall_panel_tab():
    st.header("🏗️ 陶粒混凝土墙板结构验算")
    st.markdown("依据：GB 50010-2010(2015版), GB 50003-2011, JGJ/T 12-2019, GB 50009-2012")
    
    # 侧边栏参数输入
    with st.sidebar:
        with st.expander("📐 基本参数", expanded=True):
                wall_width = st.number_input("墙板宽度 (m)", min_value=1.0, max_value=10.0, value=3.0, step=0.1)
        wall_height = st.number_input("墙板高度 (m)", min_value=1.0, max_value=10.0, value=3.0, step=0.1)
        wall_thickness = st.selectbox("墙板厚度 (mm)", [150, 200, 250, 300], index=1, key="w_thickness")
        concrete_grade = st.selectbox("混凝土等级", ["LC7", "LC10"], index=1, key="w_grade",
                                       help="LC7: fc=4.6MPa, LC10: fc=6.5MPa")
        
        with st.expander("🏢 建筑参数", expanded=True):
                floors = st.selectbox("层数", [1, 2, 3], index=0, key="w_floors")
        floor_height = st.number_input("层高 (m)", min_value=2.0, max_value=6.0, value=3.0, step=0.1)
        
        with st.expander("📊 荷载参数", expanded=False):
                live_load = st.number_input("楼面活荷载 (kN/m²)", min_value=1.0, max_value=10.0, value=2.0, step=0.1)
        wind_pressure = st.number_input("基本风压 (kN/m²)", min_value=0.0, max_value=1.0, value=0.35, step=0.05)
        seismic_intensity = st.selectbox("抗震烈度", [6, 7, 8], index=0, key="w_seismic", format_func=lambda x: f"{x}度")
        
        with st.expander("🔧 方案选择", expanded=True):
                scheme = st.selectbox("结构方案", ["pure", "rebar_mesh", "steel_tube"],
                                      format_func=lambda x: {"pure": "纯墙板", "rebar_mesh": "墙板+钢筋网", "steel_tube": "墙板+钢管龙骨"}[x])
                w_min_rebar = st.selectbox("最小配筋率", [0.15, 0.20, 0.25, 0.30],
                                          index=1, key="w_min_rebar",
                                          format_func=lambda x: f"{x:.2f}%",
                                          help="GB 50010-2010(2015版)第8.5.1条，受压构件最小配筋率一侧0.20%，墙板取0.20%偏保守")
        
        # 钢筋/钢管参数（根据方案显示）
        mesh_diameter = 8.0
        mesh_spacing = 350.0
        mesh_layers = 2
        tube_outer_d = 60.0
        tube_thickness = 4.0
        tube_spacing = 1.0
        
        if scheme in ["rebar_mesh", "steel_tube"]:
            with st.expander("📏 钢筋网片参数", expanded=True):
                mesh_diameter = st.selectbox("钢筋直径 (mm)", [6, 8, 10, 12], index=1, key="w_md")
                mesh_spacing = st.selectbox("钢筋间距 (mm)", [100, 150, 200, 250, 300, 350, 400], index=3, key="w_ms")
                mesh_layers = st.selectbox("钢筋层数", [1, 2], index=1, key="w_ml")
        
        if scheme == "steel_tube":
            with st.expander("🔩 钢管龙骨参数", expanded=True):
                tube_outer_d = st.selectbox("钢管外径 (mm)", [40, 50, 60, 70, 80], index=2, key="w_tod")
                tube_thickness = st.selectbox("钢管壁厚 (mm)", [2, 3, 4, 5], index=1, key="w_tt")
                tube_spacing = st.select_slider("钢管间距 (m)", [0.5, 0.75, 1.0, 1.25, 1.5], value=1.0, key="w_ts")
        
        with st.expander("📦 连接盒参数", expanded=False):
            box_width = st.number_input("连接盒宽度 (mm)", min_value=50, max_value=300, value=150, step=10)
            box_length = st.number_input("连接盒长度 (mm)", min_value=50, max_value=500, value=250, step=10)
        
        calc_button = st.button("🧮 开始验算", type="primary", use_container_width=True, key="wall_calc_btn")
    
    # 主区域显示结果
    if calc_button or 'wall_result' in st.session_state:
        if calc_button:
            # 执行计算
            input_params = WallInput(
                wall_width=wall_width,
                wall_height=wall_height,
                wall_thickness=wall_thickness,
                concrete_grade=concrete_grade,
                floors=floors,
                floor_height=floor_height,
                live_load=live_load,
                wind_pressure=wind_pressure,
                seismic_intensity=seismic_intensity,
                scheme=scheme,
                mesh_diameter=mesh_diameter,
                mesh_spacing=mesh_spacing,
                mesh_layers=mesh_layers,
                tube_outer_d=tube_outer_d,
                tube_thickness=tube_thickness,
                tube_spacing=tube_spacing,
                box_width=box_width,
                box_length=box_length
            )
            calc = WallPanelCalculator(input_params)
            st.session_state['wall_result'] = calc.calculate()
        
        r = st.session_state['wall_result']
        
        # 基本参数概览
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("混凝土等级", r.fc, help="轴心抗压强度设计值")
        with col2:
            st.metric("高厚比 β", f"{r.beta:.2f}", help=f"限值: {r.beta_limit}")
        with col3:
            st.metric("稳定系数 φ", f"{r.phi:.3f}")
        with col4:
            st.metric("设计轴力 Nd", f"{r.Nd:.2f} kN/m")
        
        st.markdown("---")
        
        # 高厚比验算
        st.subheader("1️⃣ 高厚比验算")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**计算高厚比:** β = H₀/t = **{r.beta:.2f}**")
            st.write(f"**限值:** {r.beta_limit} (6/7/8度抗震，轻骨料×0.9)")
        with col2:
            if r.beta_pass:
                st.success(f"✅ 满足要求 (β={r.beta:.2f} ≤ {r.beta_limit})")
            else:
                st.error(f"❌ 不满足要求 (β={r.beta:.2f} > {r.beta_limit})")
        
        st.markdown("---")
        
        # 荷载统计
        st.subheader("2️⃣ 荷载统计")
        load_data = {
            "项目": ["墙板自重 (kN/m)", "楼板恒载 (kN/m)", "楼板活载 (kN/m)", 
                    "恒载标准值 Nk_dead", "活载标准值 Nk_live", "总标准值 Nk"],
            "数值": [f"{r.wall_self_weight:.2f}", f"{r.slab_dead:.2f}", f"{r.slab_live:.2f}",
                    f"{r.Nk_dead:.2f}", f"{r.Nk_live:.2f}", f"{r.Nk:.2f}"]
        }
        st.dataframe(pd.DataFrame(load_data), hide_index=True, use_container_width=True)
        
        st.markdown(f"""
        **设计轴力:** Nd = 1.3×{r.Nk_dead:.2f} + 1.5×{r.Nk_live:.2f} = **{r.Nd:.2f} kN/m**  
        **风弯矩:** Mw = {r.M_wind:.3f} kN·m/m  
        **地震弯矩:** Me = {r.M_seismic:.3f} kN·m/m  
        **组合弯矩:** Mh = max(Mw, Me) = **{r.M_h:.3f} kN·m/m**
        """)
        
        st.markdown("---")
        
        # 承载力验算
        st.subheader("3️⃣ 承载力验算")
        
        # 轴压验算
        col1, col2 = st.columns(2)
        with col1:
            st.write("**轴压承载力:**")
            st.write(f"- 混凝土: {r.Nu_concrete:.2f} kN/m")
            if r.Nu_rebar > 0:
                st.write(f"- 钢筋: +{r.Nu_rebar:.2f} kN/m")
            if r.Nu_tube > 0:
                st.write(f"- 钢管: +{r.Nu_tube:.2f} kN/m")
            st.write(f"**合计: {r.Nu_total:.2f} kN/m**")
        with col2:
            st.write("**轴压比验算:**")
            st.write(f"Nd/Nu = {r.Nd:.2f}/{r.Nu_total:.2f} = **{r.axial_ratio:.3f}**")
            if r.axial_ratio <= 0.9:
                st.success("✅ 轴压比满足要求")
            else:
                st.error("❌ 轴压比超限")
        
        # 抗弯验算
        col1, col2 = st.columns(2)
        with col1:
            st.write("**抗弯承载力:**")
            st.write(f"- 混凝土: {r.M_concrete:.3f} kN·m/m")
            if r.My_rebar > 0:
                st.write(f"- 钢筋: +{r.My_rebar:.3f} kN·m/m")
            if r.My_tube > 0:
                st.write(f"- 钢管: +{r.My_tube:.3f} kN·m/m")
            st.write(f"**合计: {r.Mcap_total:.3f} kN·m/m**")
        with col2:
            st.write("**弯矩比验算:**")
            st.write(f"Mh/Mu = {r.M_h:.3f}/{r.Mcap_total:.3f} = **{r.moment_ratio:.3f}**")
            if r.moment_ratio <= 0.9:
                st.success("✅ 弯矩比满足要求")
            else:
                st.error("❌ 弯矩比超限")
        
        # 压弯组合
        st.markdown("**压弯组合验算:**")
        pm_col1, pm_col2, pm_col3 = st.columns(3)
        with pm_col1:
            st.metric("N/Nu", f"{r.axial_ratio:.3f}")
        with pm_col2:
            st.metric("M/Mu", f"{r.moment_ratio:.3f}")
        with pm_col3:
            if r.PM_pass:
                st.success(f"✅ N/Nu+M/Mu = {r.PM_ratio:.3f} ≤ 1.0")
            else:
                st.error(f"❌ N/Nu+M/Mu = {r.PM_ratio:.3f} > 1.0")
        
        # 配筋率验算（仅钢筋网和钢管龙骨方案）
        if scheme in ["rebar_mesh", "steel_tube"] and r.rebar_ratio is not None:
            st.markdown("---")
            st.subheader("3️⃣ 配筋率验算")
            rebar_col1, rebar_col2, rebar_col3 = st.columns(3)
            with rebar_col1:
                st.write(f"实际配筋率: **{r.rebar_ratio:.3f}%**")
            with rebar_col2:
                st.write(f"最小配筋率: **{w_min_rebar:.2f}%**")
            with rebar_col3:
                if r.rebar_ratio >= w_min_rebar:
                    st.success(f"✅ 配筋率满足要求")
                else:
                    st.warning(f"⚠️ 配筋率不足！差 {(w_min_rebar - r.rebar_ratio):.3f}%")
        
        st.markdown("---")
        
        # 局压验算
        st.subheader("4️⃣ 局压验算（铸钢连接盒）")
        lc_col1, lc_col2, lc_col3 = st.columns(3)
        with lc_col1:
            st.write(f"局压提高系数: **βl = {r.beta_l:.2f}**")
        with lc_col2:
            st.write(f"单盒承载力: **{r.Nl_capacity_per_box:.2f} kN**")
        with lc_col3:
            st.write(f"单盒设计力: **{r.Nl_design_per_box:.2f} kN**")
        
        local_ratio_str = ratio_mark(r.local_ratio)
        if r.local_pass:
            st.success(f"局压比 {local_ratio_str} ≤ 1.0 ✅")
        else:
            st.error(f"局压比 {local_ratio_str} > 1.0 ❌")
        
        st.markdown("---")
        
        # 挠度验算
        st.subheader("5️⃣ 挠度验算")
        def_col1, def_col2, def_col3 = st.columns(3)
        with def_col1:
            st.write(f"计算挠度: **{r.deflection:.2f} mm**")
        with def_col2:
            st.write(f"限值 L/250: **{r.deflection_limit:.2f} mm**")
        with def_col3:
            st.write(f"挠度比: **{r.deflection_ratio:.3f}**")
        
        if r.deflection_pass:
            st.success("✅ 挠度满足要求")
        else:
            st.error("❌ 挠度超限")
        
        # 裂缝验算
        if r.crack_width > 0:
            st.subheader("6️⃣ 裂缝验算")
            crack_col1, crack_col2 = st.columns(2)
            with crack_col1:
                st.write(f"裂缝宽度: **{r.crack_width:.3f} mm**")
                st.write(f"限值: **0.3 mm**")
            with crack_col2:
                if r.crack_pass:
                    st.success(f"✅ 裂缝宽度满足要求")
                else:
                    st.error(f"❌ 裂缝宽度超限")
        
        st.markdown("---")
        
        # 方案对比
        st.subheader("7️⃣ 方案对比（独立计算）")
        
        compare_data = []
        for s in r.scheme_compare:
            row = {
                "方案": s['name'],
                "轴压比": f"{s['axial_ratio']:.3f}",
                "弯矩比": f"{s['moment_ratio']:.3f}",
                "配筋率": s.get('rebar_ratio', '-'),
                "造价": s['cost'],
                "适用": s['apply']
            }
            compare_data.append(row)
        
        st.dataframe(pd.DataFrame(compare_data), hide_index=True, use_container_width=True)
        
        st.markdown("---")
        
        # 综合评价
        st.subheader("📋 综合评价")
        if r.all_pass:
            st.success("🎉 **验算通过！** 当前方案可采用。")
        else:
            st.error("⚠️ **验算未通过。** 需调整参数或采用增强方案。")
        
        # 警告信息
        if r.warnings:
            st.markdown("### ⚠️ 注意事项")
            for w in r.warnings:
                if w.startswith("⚠"):
                    st.warning(w)
                else:
                    st.info(w)


# ============================================
# Tab 2: 轴心受压柱验算
# ============================================

def render_column_tab():
    st.header("🔩 轴心受压钢柱验算")
    st.markdown("依据：GB 50017-2017《钢结构设计标准》")
    
    # 侧边栏参数输入
    with st.sidebar:
        with st.expander("📐 基本参数", expanded=True):
            steel_grade = st.selectbox("钢材等级", ["Q235", "Q355", "Q390", "Q420"],
                                       help="Q235: fy=235MPa, Q355: fy=355MPa")
            
            section_type = st.selectbox("截面类型", 
                                       ["h_rolled", "h_welded_flame", "h_welded_rolled", "box"],
                                       format_func=lambda x: {
                                           "h_rolled": "H型钢(热轧)",
                                           "h_welded_flame": "H型钢(焰切)",
                                           "h_welded_rolled": "H型钢(轧制边)",
                                           "box": "箱形截面"
                                       }[x])
        
        with st.expander("📏 截面尺寸 (mm)", expanded=True):
            col_h, col_b = st.columns(2)
            with col_h:
                section_height = st.number_input("H(高度)", min_value=100, max_value=2000, value=300, step=10)
            with col_b:
                section_width = st.number_input("B(宽度)", min_value=100, max_value=2000, value=300, step=10)
            
            col_tf, col_tw = st.columns(2)
            with col_tf:
                flange_thickness = st.number_input("tf(翼缘厚)", min_value=5, max_value=100, value=10, step=1)
            with col_tw:
                web_thickness = st.number_input("tw(腹板厚)", min_value=5, max_value=100, value=8, step=1)
        
        with st.expander("📊 构件参数", expanded=True):
            member_length = st.number_input("构件长度 (m)", min_value=1.0, max_value=30.0, value=6.0, step=0.1)
            axial_force = st.number_input("轴力设计值 (kN)", min_value=10.0, max_value=50000.0, value=1000.0, step=10.0)
        
        with st.expander("🔗 支承条件", expanded=False):
            col_x, col_y = st.columns(2)
            with col_x:
                support_x = st.selectbox("x轴支承", ["pinned", "fixed"],
                                         format_func=lambda x: "固接" if x == "fixed" else "铰接")
            with col_y:
                support_y = st.selectbox("y轴支承", ["pinned", "fixed"],
                                         format_func=lambda x: "固接" if x == "fixed" else "铰接")
        
        calc_button = st.button("🧮 开始验算", type="primary", use_container_width=True, key="column_calc_btn")
    
    # 主区域显示结果
    if calc_button or 'column_result' in st.session_state:
        if calc_button:
            input_params = ColumnInput(
                steel_grade=steel_grade,
                section_type=section_type,
                section_height=section_height,
                section_width=section_width,
                flange_thickness=flange_thickness,
                web_thickness=web_thickness,
                member_length=member_length,
                axial_force=axial_force,
                support_x=support_x,
                support_y=support_y
            )
            calc = ColumnCalculator(input_params)
            st.session_state['column_result'] = calc.calculate()
        
        r = st.session_state['column_result']
        
        # 截面概览
        st.subheader("📐 截面特性")
        
        section_name = {
            "box": f"箱形 □{section_height}×{section_width}×{flange_thickness}",
            "h_rolled": f"H {section_height}×{section_width}×{flange_thickness}×{web_thickness}",
            "h_welded_flame": f"H焊(焰切) {section_height}×{section_width}×{flange_thickness}×{web_thickness}",
            "h_welded_rolled": f"H焊(轧制边) {section_height}×{section_width}×{flange_thickness}×{web_thickness}",
        }.get(section_type, "未知")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("钢材", r.fy, help="屈服强度 MPa")
        with col2:
            st.metric("截面积 A", f"{r.A:.0f}", help="mm²")
        with col3:
            st.metric("截面类别", r.section_class.upper(), help="b类或c类")
        with col4:
            st.metric("稳定系数 φ", f"{r.phi:.3f}")
        
        # 详细特性
        char_col1, char_col2 = st.columns(2)
        with char_col1:
            st.write("**惯性矩与回转半径:**")
            st.write(f"- Ix = {r.Ix/1e4:.1f} cm⁴, ix = {r.ix:.1f} mm")
            st.write(f"- Iy = {r.Iy/1e4:.1f} cm⁴, iy = {r.iy:.1f} mm")
        with char_col2:
            st.write("**截面模量与尺寸:**")
            st.write(f"- Wx = {r.Wx/1e3:.1f} cm³, Wy = {r.Wy/1e3:.1f} cm³")
            st.write(f"- b₁ = {r.b1:.0f} mm, h₀ = {r.h0:.0f} mm")
        
        st.markdown("---")
        
        # 长细比
        st.subheader("📏 长细比验算")
        sl_col1, sl_col2, sl_col3 = st.columns(3)
        with sl_col1:
            st.write(f"**λx = {r.lambda_x:.1f}** (μx={'0.5' if support_x=='fixed' else '1.0'})")
        with sl_col2:
            st.write(f"**λy = {r.lambda_y:.1f}** (μy={'0.5' if support_y=='fixed' else '1.0'})")
        with sl_col3:
            st.write(f"**λmax = {r.lambda_max:.1f}** (控制:{r.lambda_control})")
        
        st.write(f"正则化长细比: λn = {r.lambda_n:.3f}")
        
        if r.stiffness_pass:
            st.success(f"刚度验算: λmax={r.lambda_max:.1f} ≤ [{r.lambda_limit}] ✅")
        else:
            st.error(f"刚度验算: λmax={r.lambda_max:.1f} > [{r.lambda_limit}] ❌")
        
        st.markdown("---")
        
        # 强度验算
        st.subheader("💪 强度验算")
        str_col1, str_col2, str_col3 = st.columns(3)
        with str_col1:
            st.write(f"σ = {r.sigma:.1f} MPa")
        with str_col2:
            st.write(f"f = {r.fy} MPa")
        with str_col3:
            strength_str = ratio_mark(r.strength_ratio)
            if r.strength_pass:
                st.success(f"强度比 {strength_str} ≤ 1.0 ✅")
            else:
                st.error(f"强度比 {strength_str} > 1.0 ❌")
        
        st.markdown("---")
        
        # 稳定验算
        st.subheader("⚖️ 整体稳定验算")
        stab_col1, stab_col2 = st.columns(2)
        with stab_col1:
            st.write(f"N/(φAf) = **{r.stability_ratio:.3f}**")
        with stab_col2:
            if r.stability_pass:
                st.success("✅ 整体稳定满足")
            else:
                st.error("❌ 整体稳定不满足")
        
        if r.reduction_note:
            st.info(f"有效截面考虑: {r.reduction_note}")
            eff_str = ratio_mark(r.stability_ratio_eff)
            if r.eff_pass:
                st.success(f"有效截面稳定比 {eff_str} ≤ 1.0 ✅")
            else:
                st.error(f"有效截面稳定比 {eff_str} > 1.0 ❌")
        
        st.markdown("---")
        
        # 局部稳定
        st.subheader("📦 局部稳定验算")
        
        fl_col1, fl_col2 = st.columns(2)
        with fl_col1:
            st.write(f"**翼缘:** b₁/tf = {r.flange_ratio:.1f}/{r.flange_limit:.1f}")
            if r.flange_pass:
                st.success("✅ 翼缘宽厚比满足")
            else:
                st.error("❌ 翼缘宽厚比超限")
        
        with fl_col2:
            st.write(f"**腹板:** h₀/tw = {r.web_ratio:.1f}/{r.web_limit:.1f}")
            if r.web_pass:
                st.success("✅ 腹板高厚比满足")
            else:
                st.error("❌ 腹板高厚比超限")
        
        st.markdown("---")
        
        # 综合评价
        st.subheader("📋 综合评价")
        if r.all_pass:
            st.success("🎉 **验算通过！** 当前截面可采用。")
        else:
            st.error("⚠️ **验算未通过。** 需调整截面或增强。")
        
        # 建议
        if r.suggestions:
            st.markdown("### 💡 优化建议")
            for s in r.suggestions:
                if s.startswith("⚠"):
                    st.warning(s)
                else:
                    st.info(s)
        
        # 警告
        if r.warnings:
            st.markdown("### ⚠️ 注意事项")
            for w in r.warnings:
                if w.startswith("⚠"):
                    st.warning(w)
                else:
                    st.info(w)


# ============================================
# Tab 3: 墙板配筋设计
# ============================================

def render_rebar_design_tab():
    st.header("🎯 墙板配筋设计")
    st.markdown("依据：GB 50010-2010(2015版), GB 50003-2011, JGJ/T 12-2019")
    
    # 侧边栏参数输入
    with st.sidebar:
        with st.expander("📐 墙板参数", expanded=True):
            r_wall_width = st.number_input("墙板宽度 (m)", min_value=1.0, max_value=10.0, value=4.0, step=0.1, key="r_width")
            r_wall_height = st.number_input("墙板高度 (m)", min_value=1.0, max_value=10.0, value=10.0, step=0.1, key="r_height")
            r_wall_thickness = st.selectbox("墙板厚度 (mm)", [150, 200, 250, 300], index=1, key="r_thickness")
            r_concrete_grade = st.selectbox("混凝土等级", ["LC7", "LC10"], index=1, key="r_grade")
        
        with st.expander("🏢 建筑参数", expanded=True):
            r_floors = st.selectbox("层数", [1, 2, 3], index=2, key="r_floors")
            r_floor_height = st.number_input("层高 (m)", min_value=2.0, max_value=6.0, value=3.0, step=0.1, key="r_fh")
        
        with st.expander("📊 荷载参数", expanded=False):
            r_live_load = st.number_input("楼面活荷载 (kN/m²)", min_value=1.0, max_value=10.0, value=2.0, step=0.1, key="r_ll")
            r_wind_pressure = st.number_input("基本风压 (kN/m²)", min_value=0.0, max_value=1.0, value=0.35, step=0.05, key="r_wp")
            r_seismic_intensity = st.selectbox("抗震烈度", [6, 7, 8], index=0, key="r_seismic")
        
        with st.expander("🎯 设计目标", expanded=True):
            target_sf = st.number_input("目标安全系数", min_value=1.0, max_value=5.0, value=1.5, step=0.1, key="r_sf")
            r_min_rebar = st.selectbox("最小配筋率", [0.15, 0.20, 0.25, 0.30],
                                       index=1, key="r_min_rebar",
                                       format_func=lambda x: f"{x:.2f}%",
                                       help="GB 50010-2010(2015版)第8.5.1条，受压构件最小配筋率一侧0.20%，墙板取0.20%偏保守")
        
        design_button = st.button("🔍 开始设计", type="primary", use_container_width=True, key="rebar_design_btn")
    
    # 主区域显示结果
    if design_button or 'rebar_schemes' in st.session_state:
        if design_button:
            designer = RebarDesigner(
                wall_width=r_wall_width,
                wall_height=r_wall_height,
                wall_thickness=r_wall_thickness,
                concrete_grade=r_concrete_grade,
                floors=r_floors,
                floor_height=r_floor_height,
                live_load=r_live_load,
                wind_pressure=r_wind_pressure,
                seismic_intensity=r_seismic_intensity,
                target_safety_factor=target_sf,
                min_rebar_ratio=r_min_rebar
            )
            schemes, forces = designer.calculate()
            st.session_state['rebar_schemes'] = schemes
            st.session_state['rebar_forces'] = forces
            st.session_state['rebar_designer'] = designer
        
        schemes = st.session_state['rebar_schemes']
        forces = st.session_state['rebar_forces']
        designer = st.session_state['rebar_designer']
        
        # 基本信息
        st.subheader("📊 设计内力")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("设计轴力 Nd", f"{forces['Nd']:.2f} kN/m")
        with col2:
            st.metric("风弯矩 Mw", f"{forces['M_wind']:.3f} kN·m/m")
        with col3:
            st.metric("地震弯矩 Me", f"{forces['M_seismic']:.3f} kN·m/m")
        
        st.markdown(f"""
        **组合弯矩:** Mh = max(Mw, Me) = **{forces['M_h']:.3f} kN·m/m**  
        **无支撑高厚比:** β = {forces['beta_no_support']:.2f} (限值: {forces['beta_limit']}) → 需钢管龙骨支撑
        """)
        
        st.markdown("---")
        
        # 筛选结果
        valid_schemes = designer.filter_valid_schemes(schemes, min_rebar_ratio=r_min_rebar)
        
        st.subheader(f"📋 方案筛选结果")
        st.write(f"遍历组合总数: **{len(schemes)}种** | 满足安全系数且配筋率≥{r_min_rebar:.2f}%: **{len(valid_schemes)}种**")
        
        if valid_schemes:
            top_schemes = valid_schemes[:5]
            
            st.markdown("### 🏆 推荐方案 TOP5（按用钢量排序）")
            
            for i, scheme in enumerate(top_schemes):
                with st.expander(f"方案{i+1} {'⭐最优推荐' if i == 0 else ''}", expanded=i==0):
                    col_d, col_s, col_t = st.columns(3)
                    with col_d:
                        st.write(f"**钢筋:** Φ{scheme.rebar_d}mm @ {scheme.rebar_s}mm × {scheme.rebar_layers}层")
                    with col_s:
                        st.write(f"**钢管:** Φ{scheme.tube_od}×{scheme.tube_t}mm @ {scheme.tube_s}m")
                    with col_t:
                        st.write(f"**用钢量:** {scheme.steel_kg_per_m2:.2f} kg/m²")
                        st.write(designer.get_economy_rating(scheme.steel_kg_per_m2))
                    
                    st.markdown("---")
                    
                    perf_col1, perf_col2, perf_col3, perf_col4 = st.columns(4)
                    with perf_col1:
                        st.write(f"**高厚比:** β={scheme.beta:.2f}, φ={scheme.phi:.3f}")
                        st.write(check_mark(scheme.beta_pass) + " 高厚比验算")
                    with perf_col2:
                        st.write(f"**轴压安全系数:** {scheme.axial_SF:.2f}")
                        st.write(check_mark(scheme.axial_pass) + " 轴压验算")
                    with perf_col3:
                        st.write(f"**抗弯安全系数:** {scheme.bend_SF:.2f}")
                        st.write(check_mark(scheme.bend_pass) + " 抗弯验算")
                    with perf_col4:
                        st.write(f"**配筋率:** {scheme.rebar_ratio:.3f}%")
                        st.write(f"限值: {r_min_rebar:.2f}%")
            
            # 方案对比表格
            st.markdown("### 📊 TOP5 方案对比")
            compare_data = []
            for i, scheme in enumerate(top_schemes):
                compare_data.append({
                    "排名": i+1,
                    "钢筋": f"Φ{scheme.rebar_d}@{scheme.rebar_s}×{scheme.rebar_layers}层",
                    "钢管": f"Φ{scheme.tube_od}×{scheme.tube_t}@{scheme.tube_s}m",
                    "β": f"{scheme.beta:.2f}",
                    "轴压SF": f"{scheme.axial_SF:.2f}",
                    "抗弯SF": f"{scheme.bend_SF:.2f}",
                    "配筋率": f"{scheme.rebar_ratio:.3f}%",
                    "用钢量(kg/m²)": f"{scheme.steel_kg_per_m2:.2f}",
                    "经济性": designer.get_economy_rating(scheme.steel_kg_per_m2)
                })
            
            st.dataframe(pd.DataFrame(compare_data), hide_index=True, use_container_width=True)
        
        else:
            st.error("⚠️ 未找到满足目标安全系数的方案！")
            st.info("建议：增大钢筋直径、增加配筋层数、减小钢管间距或提高混凝土等级。")
            
            # 显示最佳方案
            best_axial = max(schemes, key=lambda x: x.axial_SF)
            best_bend = max(schemes, key=lambda x: x.bend_SF)
            
            col_best1, col_best2 = st.columns(2)
            with col_best1:
                st.write("**轴压安全系数最高方案:**")
                st.write(f"Φ{best_axial.rebar_d}@{best_axial.rebar_s}×{best_axial.rebar_layers}层 + Φ{best_axial.tube_od}×{best_axial.tube_t}@{best_axial.tube_s}m")
                st.write(f"轴压SF={best_axial.axial_SF:.2f}，用钢{best_axial.steel_kg_per_m2:.2f} kg/m²")
            with col_best2:
                st.write("**抗弯安全系数最高方案:**")
                st.write(f"Φ{best_bend.rebar_d}@{best_bend.rebar_s}×{best_bend.rebar_layers}层 + Φ{best_bend.tube_od}×{best_bend.tube_t}@{best_bend.tube_s}m")
                st.write(f"抗弯SF={best_bend.bend_SF:.2f}，用钢{best_bend.steel_kg_per_m2:.2f} kg/m²")
        
        st.markdown("---")
        st.info("💡 **设计说明:** 轴压承载力 Nu = φ×(fc×Ac + fy_HPB300×As + fy_Q235×At)，抗弯承载力 Mu = ft×W + fy×As×z + fy×Wt")


# ============================================
# 主程序
# ============================================

def main():
    st.markdown('<p class="main-header">🏗️ 阿格建筑科技 - 结构计算器 v5.0</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">陶粒混凝土墙板 · 钢柱验算 · 配筋设计</p>', unsafe_allow_html=True)
    
    # 创建标签页
    tab1, tab2, tab3 = st.tabs([
        "🧱 墙板结构验算",
        "🔩 轴心受压柱验算", 
        "🎯 墙板配筋设计"
    ])
    
    with tab1:
        render_wall_panel_tab()
    
    with tab2:
        render_column_tab()
    
    with tab3:
        render_rebar_design_tab()
    
    # 页脚
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #888; padding: 1rem;">
        <p>阿格建筑科技有限公司 © 2026</p>
        <p>依据：GB 50010-2010, GB 50003-2011, JGJ/T 12-2019, GB 50009-2012, GB 50017-2017</p>
        <p>⚠️ 本计算为方案阶段估算，详细设计需注册结构工程师确认</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
