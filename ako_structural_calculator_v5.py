#!/usr/bin/env python3
"""
陶粒混凝土墙板结构计算器 v5.0
阿格建筑科技有限公司
依据：GB 50010-2010(2015版), GB 50003-2011, JGJ/T 12-2019, GB 50009-2012, GB 50017-2017
更新：2026-05 - 同步扣子插件v2.1/v1.0/v1.1所有修正
"""

import math
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional


# ============================================
# 常数与材料数据库
# ============================================

# 混凝土材料参数库 (LC轻骨料混凝土)
CONCRETE_DB = {
    'LC7': {'f_ck': 7.0, 'f_c': 4.6, 'f_t': 0.65, 'E_c': 12.5, 'gamma': 7.0, 'beta_1': 0.85},
    'LC10': {'f_ck': 10.0, 'f_c': 6.5, 'f_t': 0.85, 'E_c': 15.0, 'gamma': 7.0, 'beta_1': 0.85},
}

# 钢筋材料参数
STEEL_DB = {
    'HPB300': {'fy': 270, 'Es': 210},
    'HRB400': {'fy': 360, 'Es': 200},
    'Q235': {'fy': 215, 'Es': 206},
    'Q355': {'fy': 305, 'Es': 206},
    'Q390': {'fy': 335, 'Es': 206},
    'Q420': {'fy': 360, 'Es': 206},
}

# 钢材参数 (GB 50017-2017 表4.4.1)
STEEL_COLUMN_DB = {
    'Q235': {'f_y': 235, 'f_u': 370, 'E': 206000, 'G': 79000, 'nu': 0.3},
    'Q355': {'f_y': 355, 'f_u': 470, 'E': 206000, 'G': 79000, 'nu': 0.3},
    'Q390': {'f_y': 390, 'f_u': 490, 'E': 206000, 'G': 79000, 'nu': 0.3},
    'Q420': {'f_y': 420, 'f_u': 520, 'E': 206000, 'G': 79000, 'nu': 0.3},
}

# 高厚比限值 (GB 50003-2011 思路，轻骨料×0.9折减)
BETA_LIMITS = {
    6: {'basic': 24, 'reduction': 0.9},
    7: {'basic': 22, 'reduction': 0.9},
    8: {'basic': 20, 'reduction': 0.9},
}

# 荷载分项系数 (GB 50009-2012)
LOAD_FACTORS = {'dead': 1.3, 'live': 1.5, 'wind': 1.5, 'seismic': 1.4}

# 地震影响系数最大值
ALPHA_MAX = {6: 0.04, 7: 0.08, 8: 0.16}

# 混凝土稳定系数表 (GB 50003-2011 附录D)
PHI_TABLE_WALL = [
    (4, 0.99), (6, 0.98), (8, 0.96), (10, 0.93), (12, 0.91), (14, 0.88),
    (16, 0.84), (18, 0.79), (20, 0.74), (22, 0.70), (24, 0.65), (26, 0.60),
    (28, 0.55), (30, 0.51),
]

# b类截面稳定系数表 (GB 50017-2017 附录D)
PHI_TABLE_B = [
    (0.0, 1.000), (0.1, 0.995), (0.2, 0.981), (0.3, 0.963), (0.4, 0.941),
    (0.5, 0.916), (0.6, 0.888), (0.7, 0.858), (0.8, 0.826), (0.9, 0.793),
    (1.0, 0.758), (1.1, 0.722), (1.2, 0.686), (1.3, 0.649), (1.4, 0.612),
    (1.5, 0.576), (1.6, 0.540), (1.7, 0.505), (1.8, 0.471), (1.9, 0.438),
    (2.0, 0.406), (2.1, 0.376), (2.2, 0.347), (2.3, 0.320), (2.4, 0.294),
    (2.5, 0.270), (2.6, 0.248), (2.7, 0.227), (2.8, 0.208), (2.9, 0.190),
    (3.0, 0.174), (3.1, 0.159), (3.2, 0.145), (3.3, 0.133), (3.4, 0.121),
    (3.5, 0.111), (3.6, 0.102), (3.7, 0.093), (3.8, 0.085), (3.9, 0.078),
    (4.0, 0.072),
]

# c类截面稳定系数表 (GB 50017-2017 附录D)
PHI_TABLE_C = [
    (0.0, 1.000), (0.1, 0.992), (0.2, 0.970), (0.3, 0.936), (0.4, 0.895),
    (0.5, 0.848), (0.6, 0.796), (0.7, 0.743), (0.8, 0.688), (0.9, 0.634),
    (1.0, 0.582), (1.1, 0.531), (1.2, 0.482), (1.3, 0.436), (1.4, 0.393),
    (1.5, 0.353), (1.6, 0.317), (1.7, 0.283), (1.8, 0.252), (1.9, 0.224),
    (2.0, 0.199), (2.1, 0.176), (2.2, 0.155), (2.3, 0.136), (2.4, 0.119),
    (2.5, 0.104), (2.6, 0.091), (2.7, 0.079), (2.8, 0.069), (2.9, 0.060),
    (3.0, 0.052), (3.1, 0.045), (3.2, 0.039), (3.3, 0.034), (3.4, 0.029),
    (3.5, 0.025), (3.6, 0.022), (3.7, 0.019), (3.8, 0.016), (3.9, 0.014),
    (4.0, 0.012),
]

# 截面分类
SECTION_CLASS_DB = {
    'h_rolled': 'b',
    'h_welded_flame': 'b',
    'h_welded_rolled': 'c',
    'box': 'b',
}

# 配筋设计参数
REBAR_DIAMETERS = [6, 8, 10, 12]
REBAR_SPACINGS = [100, 150, 200, 250, 300, 400]
REBAR_LAYERS = [2]
TUBE_OUTER_DIAMETERS = [40, 50, 60, 70, 80]
TUBE_THICKNESSES = [2, 3, 4, 5]
TUBE_SPACINGS = [0.5, 0.75, 1.0, 1.25, 1.5]
STEEL_DENSITY = 7850  # kg/m³


# ============================================
# 工具函数
# ============================================

def interpolate_wall_phi(beta: float) -> float:
    """线性插值计算墙板稳定系数φ"""
    if beta <= PHI_TABLE_WALL[0][0]:
        return PHI_TABLE_WALL[0][1]
    
    for i in range(len(PHI_TABLE_WALL) - 1):
        if beta >= PHI_TABLE_WALL[i][0] and beta < PHI_TABLE_WALL[i + 1][0]:
            t = (beta - PHI_TABLE_WALL[i][0]) / (PHI_TABLE_WALL[i + 1][0] - PHI_TABLE_WALL[i][0])
            return PHI_TABLE_WALL[i][1] + t * (PHI_TABLE_WALL[i + 1][1] - PHI_TABLE_WALL[i][1])
    
    last = PHI_TABLE_WALL[-1]
    return max(0.30, last[1] - 0.05 * (beta - last[0]))


def interpolate_column_phi(lambda_n: float, section_class: str) -> float:
    """线性插值计算钢柱稳定系数φ"""
    table = PHI_TABLE_C if section_class == 'c' else PHI_TABLE_B
    
    if lambda_n <= table[0][0]:
        return table[0][1]
    
    if lambda_n >= table[-1][0]:
        last = table[-1]
        return last[1] * math.exp(-0.3 * (lambda_n - last[0]))
    
    for i in range(len(table) - 1):
        if lambda_n >= table[i][0] and lambda_n < table[i + 1][0]:
            t = (lambda_n - table[i][0]) / (table[i + 1][0] - table[i][0])
            return table[i][1] + t * (table[i + 1][1] - table[i][1])
    
    return 0.5


# ============================================
# 数据类定义
# ============================================

@dataclass
class WallInput:
    """墙板输入参数"""
    wall_width: float = 3.0          # 墙板宽度 (m)
    wall_height: float = 3.0          # 墙板高度 (m)
    wall_thickness: float = 200      # 墙板厚度 (mm)
    concrete_grade: str = 'LC10'      # 混凝土等级
    floors: int = 1                   # 层数
    floor_height: float = 3.0        # 层高 (m)
    live_load: float = 2.0            # 楼面活荷载 (kN/m²)
    wind_pressure: float = 0.35      # 基本风压 (kN/m²)
    seismic_intensity: int = 6        # 抗震烈度
    scheme: str = 'pure'             # 方案类型: pure / rebar_mesh / steel_tube
    
    # 钢筋网片参数
    mesh_diameter: float = 8.0        # 钢筋直径 (mm)
    mesh_spacing: float = 350.0       # 间距 (mm)
    mesh_layers: int = 2              # 层数
    
    # 钢管龙骨参数
    tube_outer_d: float = 60.0        # 钢管外径 (mm)
    tube_thickness: float = 4.0      # 壁厚 (mm)
    tube_spacing: float = 1.0         # 间距 (m)
    
    # 连接盒参数
    box_width: float = 150.0          # 连接盒宽度 (mm)
    box_length: float = 250.0        # 连接盒长度 (mm)


@dataclass
class WallResult:
    """墙板验算结果"""
    # 基本参数
    fc: float = 0.0
    ft: float = 0.0
    gamma_c: float = 0.0
    beta: float = 0.0
    phi: float = 0.0
    beta_limit: float = 0.0
    
    # 荷载
    wall_self_weight: float = 0.0
    slab_dead: float = 0.0
    slab_live: float = 0.0
    Nk_dead: float = 0.0
    Nk_live: float = 0.0
    Nk: float = 0.0
    Nd: float = 0.0
    
    # 弯矩
    M_wind: float = 0.0
    M_seismic: float = 0.0
    M_h: float = 0.0
    
    # 承载力
    Nu_concrete: float = 0.0
    Nu_rebar: float = 0.0
    Nu_tube: float = 0.0
    Nu_total: float = 0.0
    
    M_concrete: float = 0.0
    My_rebar: float = 0.0
    My_tube: float = 0.0
    Mcap_total: float = 0.0
    
    # 比值
    axial_ratio: float = 0.0
    moment_ratio: float = 0.0
    PM_ratio: float = 0.0
    
    # 局压验算
    beta_l: float = 0.0
    Nl_capacity_per_box: float = 0.0
    Nl_design_per_box: float = 0.0
    local_ratio: float = 0.0
    
    # 挠度验算
    deflection: float = 0.0
    deflection_limit: float = 0.0
    deflection_ratio: float = 0.0
    
    # 裂缝验算
    crack_width: float = 0.0
    crack_ratio: float = 0.0
    
    # 配筋信息
    rebar_info: str = ""
    tube_info: str = ""
    rebar_ratio: float = None  # 配筋率 %
    
    # 验算结论
    beta_pass: bool = False
    PM_pass: bool = False
    local_pass: bool = False
    deflection_pass: bool = False
    crack_pass: bool = False
    all_pass: bool = False
    
    # 警告
    warnings: List[str] = field(default_factory=list)
    
    # 方案对比
    scheme_compare: List[Dict] = field(default_factory=list)


@dataclass
class ColumnInput:
    """钢柱输入参数"""
    steel_grade: str = 'Q355'
    section_type: str = 'h_rolled'
    section_height: float = 300
    section_width: float = 300
    flange_thickness: float = 10
    web_thickness: float = 8
    member_length: float = 6.0
    axial_force: float = 1000.0
    support_x: str = 'pinned'
    support_y: str = 'pinned'


@dataclass
class ColumnResult:
    """钢柱验算结果"""
    A: float = 0.0
    Ix: float = 0.0
    Iy: float = 0.0
    ix: float = 0.0
    iy: float = 0.0
    Wx: float = 0.0
    Wy: float = 0.0
    h0: float = 0.0
    b1: float = 0.0
    
    L0x: float = 0.0
    L0y: float = 0.0
    lambda_x: float = 0.0
    lambda_y: float = 0.0
    lambda_max: float = 0.0
    lambda_n: float = 0.0
    lambda_control: str = ""
    
    fy: float = 0.0
    E: float = 0.0
    epsilon: float = 0.0
    
    section_class: str = ""
    phi: float = 0.0
    
    sigma: float = 0.0
    strength_ratio: float = 0.0
    stability_ratio: float = 0.0
    
    flange_ratio: float = 0.0
    flange_limit: float = 0.0
    flange_pass: bool = False
    web_ratio: float = 0.0
    web_limit: float = 0.0
    web_pass: bool = False
    local_pass: bool = False
    
    Aeff: float = 0.0
    stability_ratio_eff: float = 0.0
    eff_pass: bool = False
    reduction_note: str = ""
    
    lambda_limit: float = 150.0
    stiffness_pass: bool = False
    
    strength_pass: bool = False
    stability_pass: bool = False
    all_pass: bool = False
    
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


@dataclass
class RebarDesignScheme:
    """配筋设计方案"""
    id: int = 0
    rebar_d: int = 0
    rebar_s: int = 0
    rebar_layers: int = 0
    tube_od: int = 0
    tube_t: int = 0
    tube_s: float = 0.0
    
    H0: float = 0.0
    beta: float = 0.0
    phi: float = 0.0
    
    axial_SF: float = 0.0
    bend_SF: float = 0.0
    steel_kg_per_m2: float = 0.0
    
    rebar_ratio: float = 0.0  # 配筋率 %
    rebar_ratio_pass: bool = False  # 配筋率是否满足最小要求
    
    axial_pass: bool = False
    bend_pass: bool = False
    beta_pass: bool = False


# ============================================
# 墙板结构验算类
# ============================================

class WallPanelCalculator:
    """陶粒混凝土墙板结构验算计算器 (v5.0)"""
    
    def __init__(self, input_params: WallInput):
        self.input = input_params
    
    def calculate(self) -> WallResult:
        """执行完整验算"""
        r = WallResult()
        inp = self.input
        
        # 1. 基本参数
        mat = CONCRETE_DB[inp.concrete_grade]
        r.fc = mat['f_c']
        r.ft = mat['f_t']
        r.gamma_c = mat['gamma']
        
        t = inp.wall_thickness / 1000
        H = inp.floor_height
        L = inp.wall_width
        
        # 2. 高厚比验算
        H0 = 1.0 * H
        r.beta = H0 / t
        limit_data = BETA_LIMITS[inp.seismic_intensity]
        r.beta_limit = limit_data['basic'] * limit_data['reduction']
        r.phi = interpolate_wall_phi(r.beta)
        r.beta_pass = r.beta <= r.beta_limit
        
        # 3. 荷载计算
        r.wall_self_weight = r.gamma_c * t * H
        slab_concrete_load = 25 * 0.15
        slab_finish_load = 1.25
        slab_dead_per_area = slab_concrete_load + slab_finish_load
        r.slab_dead = slab_dead_per_area * L
        r.slab_live = inp.live_load * L
        
        r.Nk_dead = inp.floors * r.wall_self_weight + inp.floors * r.slab_dead
        r.Nk_live = inp.floors * r.slab_live
        r.Nd = LOAD_FACTORS['dead'] * r.Nk_dead + LOAD_FACTORS['live'] * r.Nk_live
        r.Nk = r.Nk_dead + r.Nk_live
        
        # 风荷载
        wk = inp.wind_pressure
        w = wk * 1.0 * 1.0
        q_wind = w * H
        r.M_wind = q_wind * H ** 2 / 8
        
        # 地震作用
        alpha_max = ALPHA_MAX[inp.seismic_intensity]
        Geq = r.Nk_dead * 0.85
        F_ek = alpha_max * Geq
        r.M_seismic = F_ek * H * 0.6
        
        r.M_h = max(r.M_wind, r.M_seismic)
        
        # 4. 材料面积计算
        Ac_mm2 = inp.wall_thickness * 1000
        As_total = 0.0
        r.Nu_rebar = 0.0
        r.My_rebar = 0.0
        r.rebar_info = ""
        tube_count_per_m = 0
        
        if inp.scheme in ['rebar_mesh', 'steel_tube']:
            d = inp.mesh_diameter
            s = inp.mesh_spacing
            n_layers = inp.mesh_layers
            As_single = math.pi * (d / 2) ** 2
            n_bars_per_m = int(1000 / s)
            As_total = As_single * n_bars_per_m * n_layers
            fy = STEEL_DB['HPB300']['fy']
            r.Nu_rebar = As_total * fy / 1000
            h0 = inp.wall_thickness - 20
            z = h0 - 20
            r.My_rebar = (As_total / 2) * fy * z / 1e6
            r.rebar_info = f"Φ{d}@{s}×{n_layers}层，As={As_total:.1f}mm²/m"
            # 计算配筋率: ρ = As_total / (thickness × 1000)
            r.rebar_ratio = (As_total / Ac_mm2) * 100  # 百分比
        
        r.Nu_tube = 0.0
        r.My_tube = 0.0
        r.tube_info = ""
        
        if inp.scheme == 'steel_tube':
            D = inp.tube_outer_d
            t_tube = inp.tube_thickness
            d_inner = D - 2 * t_tube
            A_single = math.pi * ((D / 2) ** 2 - (d_inner / 2) ** 2)
            fy_tube = STEEL_DB['Q235']['fy']
            tube_count_per_m = max(1, int(1.0 / inp.tube_spacing))
            A_tube_total = A_single * tube_count_per_m
            r.Nu_tube = A_tube_total * fy_tube / 1000
            I_single = math.pi * (D ** 4 - d_inner ** 4) / 64
            I_total = I_single * tube_count_per_m
            W_tube = I_total / (D / 2)
            r.My_tube = W_tube * fy_tube / 1e6
            r.tube_info = f"Φ{D}×{t_tube} Q235@{inp.tube_spacing}m，{tube_count_per_m}根/m"
        
        # 5. 承载力计算
        r.Nu_concrete = r.phi * r.fc * Ac_mm2 / 1000
        W_concrete = 1000 * inp.wall_thickness ** 2 / 6
        r.M_concrete = r.ft * W_concrete / 1e6
        r.Nu_total = r.Nu_concrete + r.Nu_rebar + r.Nu_tube
        r.Mcap_total = r.M_concrete + r.My_rebar + r.My_tube
        
        # 6. 偏心受压验算
        e0 = r.Nd > 0 and r.M_h / r.Nd or 0
        ea = max(t / 30, 0.020)
        ei = e0 + ea
        r.axial_ratio = r.Nu_total > 0 and r.Nd / r.Nu_total or 999
        r.moment_ratio = r.Mcap_total > 0 and r.M_h / r.Mcap_total or 999
        r.PM_ratio = r.axial_ratio + r.moment_ratio
        r.PM_pass = r.PM_ratio <= 1.0
        
        # 7. 局压验算
        a_box = inp.box_width / 1000
        b_box = inp.box_length / 1000
        Al_mm2 = a_box * b_box * 1e6
        Ab_mm2 = min(3 * Al_mm2, Ac_mm2)
        r.beta_l = math.sqrt(Ab_mm2 / Al_mm2)
        fl = 0.85 * r.fc * r.beta_l
        Nl_capacity = 0.9 * fl * Al_mm2 / 1000
        box_count_per_m = tube_count_per_m if inp.scheme == 'steel_tube' else max(1, int(1.0 / 2.0))
        r.Nl_design_per_box = r.Nd / box_count_per_m if box_count_per_m > 0 else r.Nd
        r.Nl_capacity_per_box = Nl_capacity
        r.local_ratio = r.Nl_capacity_per_box > 0 and r.Nl_design_per_box / r.Nl_capacity_per_box or 999
        r.local_pass = r.local_ratio <= 1.0
        
        # 8. 挠度验算
        q_line = w * 1.0
        q_N_per_m = q_line * 1000
        I_mm4 = 1000 * inp.wall_thickness ** 3 / 12
        Ec = mat['E_c'] * 1000
        B_stiffness = 0.85 * Ec * I_mm4
        EI_Nm2 = B_stiffness / 1e6
        f_m = 5 * q_N_per_m * H ** 4 / (384 * EI_Nm2)
        r.deflection = f_m * 1000
        r.deflection_limit = H * 1000 / 250
        r.deflection_ratio = r.deflection_limit > 0 and r.deflection / r.deflection_limit or 0
        r.deflection_pass = r.deflection_ratio <= 1.0
        
        # 9. 裂缝验算
        r.crack_width = 0.0
        r.crack_ratio = 0.0
        if inp.scheme != 'pure' and As_total > 0:
            sigma_s = r.Nk * 1000 / As_total
            psi = 1.0
            c = 20
            deq = inp.mesh_diameter
            rho_te = As_total / (inp.wall_thickness * 1000)
            rho_te_eff = max(rho_te, 0.01)
            r.crack_width = (1.9 * psi * sigma_s / STEEL_DB['HPB300']['Es'] * 
                            (1.9 * c + 0.08 * deq / rho_te_eff))
            r.crack_ratio = r.crack_width / 0.3
        r.crack_pass = r.crack_width == 0 or r.crack_width <= 0.3
        
        # 10. 警告
        r.warnings = []
        if r.beta > r.beta_limit * 0.9:
            r.warnings.append('高厚比接近限值，建议减小层高或增加墙厚')
        if not r.beta_pass:
            r.warnings.append('⚠ 高厚比超限，需增大墙厚或减小层高')
        if inp.floors >= 3 and inp.scheme == 'pure':
            r.warnings.append('3层承重墙建议采用配筋或钢管增强方案')
        if inp.floors >= 3 and inp.concrete_grade == 'LC7':
            r.warnings.append('3层建议选用LC10混凝土')
        if r.axial_ratio > 0.8:
            r.warnings.append(f'轴压比偏高({r.axial_ratio:.3f})，建议增加墙厚或提高混凝土等级')
        if not r.PM_pass:
            r.warnings.append('⚠ 压弯相关不满足，需增强配筋或加大截面')
        if r.local_ratio > 0.8:
            r.warnings.append('连接盒局压接近限值，建议增大连接盒或分散荷载')
        if not r.local_pass:
            r.warnings.append('⚠ 连接盒局压不满足，需增大盒体或分散荷载')
        if r.crack_width > 0.3:
            r.warnings.append(f'裂缝宽度超限({r.crack_width:.3f}mm)，需加密配筋')
        if not r.deflection_pass:
            r.warnings.append('⚠ 挠度超限，建议增加墙厚或减小跨度')
        if r.deflection_ratio > 0.8:
            r.warnings.append('挠度接近限值，建议增加墙厚')
        r.warnings.append('【重要】本计算为方案阶段估算，施工图设计必须由注册结构工程师复核确认')
        
        # 11. 方案对比
        r.scheme_compare = self._calc_scheme_compare(inp, mat, Ac_mm2, W_concrete)
        
        r.all_pass = r.PM_pass and r.beta_pass and r.local_pass and r.deflection_pass and r.crack_pass
        
        return r
    
    def _calc_scheme_compare(self, inp: WallInput, mat: Dict, Ac_mm2: float, 
                            W_concrete: float) -> List[Dict]:
        """计算三方案对比"""
        compare = []
        
        # 纯墙板
        t = inp.wall_thickness / 1000
        H = inp.floor_height
        wall_self = mat['gamma'] * t * H
        slab_dead = (25 * 0.15 + 1.25) * inp.wall_width
        slab_live = inp.live_load * inp.wall_width
        Nk_dead_pure = inp.floors * wall_self + inp.floors * slab_dead
        Nk_live_pure = inp.floors * slab_live
        Nd_pure = LOAD_FACTORS['dead'] * Nk_dead_pure + LOAD_FACTORS['live'] * Nk_live_pure
        
        beta = H / t
        phi_pure = interpolate_wall_phi(beta)
        Nu_concrete_pure = phi_pure * mat['f_c'] * Ac_mm2 / 1000
        M_concrete = mat['f_t'] * W_concrete / 1e6
        
        M_h_pure = self._calc_combined_moment(inp, Nk_dead_pure, H)
        
        compare.append({
            'name': '纯墙板',
            'axial_Nd': Nd_pure,
            'axial_Nu': Nu_concrete_pure,
            'axial_ratio': Nd_pure / Nu_concrete_pure if Nu_concrete_pure > 0 else 999,
            'moment_Mh': M_h_pure,
            'moment_Mu': M_concrete,
            'moment_ratio': M_h_pure / M_concrete if M_concrete > 0 else 999,
            'cost': '低',
            'apply': '1层/小跨'
        })
        
        # 钢筋网方案
        d = inp.mesh_diameter
        s = inp.mesh_spacing
        n_layers = inp.mesh_layers
        As_single = math.pi * (d / 2) ** 2
        n_bars = int(1000 / s)
        As_total = As_single * n_bars * n_layers
        fy = STEEL_DB['HPB300']['fy']
        Nu_rebar = As_total * fy / 1000
        h0 = inp.wall_thickness - 20
        z = h0 - 20
        My_rebar = (As_total / 2) * fy * z / 1e6
        
        Nu_mesh = Nu_concrete_pure + Nu_rebar
        M_mesh = M_concrete + My_rebar
        
        # 计算钢筋网方案配筋率
        rebar_ratio_mesh = (As_total / Ac_mm2) * 100  # 百分比
        
        compare.append({
            'name': '墙板+钢筋网',
            'axial_Nd': Nd_pure,
            'axial_Nu': Nu_mesh,
            'axial_ratio': Nd_pure / Nu_mesh if Nu_mesh > 0 else 999,
            'moment_Mh': M_h_pure,
            'moment_Mu': M_mesh,
            'moment_ratio': M_h_pure / M_mesh if M_mesh > 0 else 999,
            'rebar_ratio': f"{rebar_ratio_mesh:.3f}%",
            'cost': '中',
            'apply': '2层/标准跨'
        })
        
        # 钢管龙骨方案
        D = inp.tube_outer_d
        t_tube = inp.tube_thickness
        d_inner = D - 2 * t_tube
        A_single = math.pi * ((D / 2) ** 2 - (d_inner / 2) ** 2)
        fy_tube = STEEL_DB['Q235']['fy']
        tube_cnt = max(1, int(1.0 / inp.tube_spacing))
        A_tube = A_single * tube_cnt
        Nu_tube = A_tube * fy_tube / 1000
        I_single = math.pi * (D ** 4 - d_inner ** 4) / 64
        I_total = I_single * tube_cnt
        W_tube = I_total / (D / 2)
        My_tube = W_tube * fy_tube / 1e6
        
        Nu_tube_total = Nu_mesh + Nu_tube
        M_tube_total = M_mesh + My_tube
        
        compare.append({
            'name': '墙板+钢管龙骨',
            'axial_Nd': Nd_pure,
            'axial_Nu': Nu_tube_total,
            'axial_ratio': Nd_pure / Nu_tube_total if Nu_tube_total > 0 else 999,
            'moment_Mh': M_h_pure,
            'moment_Mu': M_tube_total,
            'moment_ratio': M_h_pure / M_tube_total if M_tube_total > 0 else 999,
            'rebar_ratio': f"{rebar_ratio_mesh:.3f}%",  # 钢管龙骨方案也配钢筋网，配筋率相同
            'cost': '高',
            'apply': '3层/大跨'
        })
        
        return compare
    
    def _calc_combined_moment(self, inp: WallInput, Nk_dead: float, H: float) -> float:
        """计算组合弯矩"""
        wk = inp.wind_pressure
        w = wk * 1.0 * 1.0
        M_wind = w * H ** 2 / 8
        alpha_max = ALPHA_MAX[inp.seismic_intensity]
        Geq = Nk_dead * 0.85
        F_ek = alpha_max * Geq
        M_seismic = F_ek * H * 0.6
        return max(M_wind, M_seismic)


# ============================================
# 轴心受压柱验算类
# ============================================

class ColumnCalculator:
    """轴心受压钢柱验算计算器 (v5.0)"""
    
    def __init__(self, input_params: ColumnInput):
        self.input = input_params
    
    def calculate(self) -> ColumnResult:
        """执行完整验算"""
        r = ColumnResult()
        inp = self.input
        
        steel = STEEL_COLUMN_DB[inp.steel_grade]
        r.fy = steel['f_y']
        r.E = steel['E']
        r.epsilon = math.sqrt(235 / r.fy)
        
        H = inp.section_height
        B = inp.section_width
        tf = inp.flange_thickness
        tw = inp.web_thickness
        
        if inp.section_type == 'box':
            r.A = B * H - (B - 2 * tw) * (H - 2 * tf)
            r.Ix = B * H ** 3 / 12 - (B - 2 * tw) * (H - 2 * tf) ** 3 / 12
            r.Iy = H * B ** 3 / 12 - (H - 2 * tf) * (B - 2 * tw) ** 3 / 12
            r.h0 = H - 2 * tf
            r.b1 = (B - 2 * tw) / 2
        else:
            r.A = 2 * B * tf + (H - 2 * tf) * tw
            r.Ix = B * H ** 3 / 12 - (B - tw) * (H - 2 * tf) ** 3 / 12
            r.Iy = 2 * tf * B ** 3 / 12 + (H - 2 * tf) * tw ** 3 / 12
            r.h0 = H - 2 * tf
            r.b1 = (B - tw) / 2
        
        r.ix = math.sqrt(r.Ix / r.A)
        r.iy = math.sqrt(r.Iy / r.A)
        r.Wx = r.Ix / (H / 2)
        r.Wy = r.Iy / (B / 2)
        
        mu_x = 0.5 if inp.support_x == 'fixed' else 1.0
        mu_y = 0.5 if inp.support_y == 'fixed' else 1.0
        L = inp.member_length * 1000
        r.L0x = mu_x * L
        r.L0y = mu_y * L
        r.lambda_x = r.L0x / r.ix
        r.lambda_y = r.L0y / r.iy
        r.lambda_max = max(r.lambda_x, r.lambda_y)
        r.lambda_control = "x轴(强轴)" if r.lambda_x >= r.lambda_y else "y轴(弱轴)"
        
        r.lambda_n = (r.lambda_max / math.pi) * math.sqrt(r.fy / r.E)
        r.section_class = SECTION_CLASS_DB.get(inp.section_type, 'b')
        r.phi = interpolate_column_phi(r.lambda_n, r.section_class)
        
        N = inp.axial_force * 1000
        r.sigma = N / r.A
        r.strength_ratio = r.sigma / r.fy
        r.strength_pass = r.strength_ratio <= 1.0
        
        r.stability_ratio = N / (r.phi * r.A * r.fy)
        r.stability_pass = r.stability_ratio <= 1.0
        
        r.flange_ratio = r.b1 / tf
        r.flange_limit = 13 * r.epsilon
        r.flange_pass = r.flange_ratio <= r.flange_limit
        
        if inp.section_type == 'box':
            r.web_limit = 40 * r.epsilon
        else:
            r.web_limit = (25 + 0.5 * r.lambda_max) * r.epsilon
        r.web_ratio = r.h0 / tw
        r.web_pass = r.web_ratio <= r.web_limit
        r.local_pass = r.flange_pass and r.web_pass
        
        r.Aeff = r.A
        r.reduction_note = ""
        if not r.flange_pass or not r.web_pass:
            if not r.web_pass:
                h_eff = r.web_limit * tw
                A_web_eff = h_eff * tw
                A_web_orig = r.h0 * tw
                r.Aeff = r.A - (A_web_orig - A_web_eff)
                r.reduction_note = f"腹板有效，Aeff={r.Aeff:.0f}mm² (折减{(r.A - r.Aeff) / r.A * 100:.1f}%)"
            if not r.flange_pass:
                b_eff = r.flange_limit * tf
                A_fr_orig = 2 * r.b1 * tf
                A_fr_eff = 2 * b_eff * tf
                r.Aeff = r.Aeff - (A_fr_orig - A_fr_eff)
                r.reduction_note += ("；" if r.reduction_note else "") + f"翼缘有效，Aeff={r.Aeff:.0f}mm²"
            r.stability_ratio_eff = N / (r.phi * r.Aeff * r.fy)
            if r.stability_ratio_eff > 1.0:
                r.warnings.append(f"有效截面下整体稳定仍不满足(比={r.stability_ratio_eff:.3f})，需增大截面")
        r.eff_pass = r.Aeff == r.A or r.stability_ratio_eff <= 1.0
        
        r.stiffness_pass = r.lambda_max <= r.lambda_limit
        
        r.all_pass = r.strength_pass and r.stability_pass and r.local_pass and r.stiffness_pass
        
        r.warnings = []
        if r.strength_ratio > 0.9:
            r.warnings.append(f"强度比{r.strength_ratio:.3f}接近限值")
        if r.stability_ratio > 0.9:
            r.warnings.append(f"稳定比{r.stability_ratio:.3f}接近限值")
        if not r.flange_pass:
            r.warnings.append(f"翼缘宽厚比{r.flange_ratio:.1f}>{r.flange_limit:.1f}，需加厚翼缘或减小外伸")
        if not r.web_pass:
            r.warnings.append(f"腹板高厚比{r.web_ratio:.1f}>{r.web_limit:.1f}，需加厚腹板或设置加劲肋")
        if not r.stiffness_pass:
            r.warnings.append(f"长细比λ={r.lambda_max:.1f}>{r.lambda_limit}，需减小计算长度或增大回转半径")
        if r.lambda_max > 200:
            r.warnings.append("长细比过大，施工运输易变形，建议设置支撑")
        r.warnings.append("【重要】本计算为方案阶段估算，施工图需注册结构工程师签字确认")
        
        r.suggestions = []
        if not r.stability_pass:
            r.suggestions.append(f"建议增大截面高度或改用{'Q355' if inp.steel_grade == 'Q235' else '更高强度钢材'}")
        if not r.flange_pass:
            r.suggestions.append("建议：增大翼缘厚度或减小截面宽度")
        if not r.web_pass:
            r.suggestions.append("建议：增大腹板厚度或设置纵向加劲肋")
        if not r.stiffness_pass:
            r.suggestions.append("建议：设置侧向支撑减小计算长度")
        if r.stability_ratio < 0.5 and r.strength_ratio < 0.5 and r.local_pass:
            r.suggestions.append("⚠️ 截面过于保守，建议优化经济性")
        
        return r


# ============================================
# 墙板配筋设计类
# ============================================

class RebarDesigner:
    """陶粒混凝土墙板配筋设计器 (v5.0)"""
    
    def __init__(self, 
                 wall_width: float = 4.0,
                 wall_height: float = 10.0,
                 wall_thickness: float = 200,
                 concrete_grade: str = 'LC10',
                 floors: int = 3,
                 floor_height: float = 3.0,
                 live_load: float = 2.0,
                 wind_pressure: float = 0.35,
                 seismic_intensity: int = 6,
                 target_safety_factor: float = 1.5,
                 min_rebar_ratio: float = 0.20):
        self.wall_width = wall_width
        self.wall_height = wall_height
        self.wall_thickness = wall_thickness
        self.concrete_grade = concrete_grade
        self.floors = floors
        self.floor_height = floor_height
        self.live_load = live_load
        self.wind_pressure = wind_pressure
        self.seismic_intensity = seismic_intensity
        self.target_safety_factor = target_safety_factor
        self.min_rebar_ratio = min_rebar_ratio
    
    def calculate(self) -> Tuple[List[RebarDesignScheme], Dict]:
        """执行配筋设计"""
        schemes: List[RebarDesignScheme] = []
        
        t = self.wall_thickness / 1000
        h = self.wall_thickness
        mat = CONCRETE_DB[self.concrete_grade]
        fc = mat['f_c']
        ft = mat['f_t']
        gamma_c = mat['gamma']
        H = self.floor_height
        L = self.wall_width
        cover = 20
        h0 = h - cover
        
        wall_self_weight = gamma_c * t * H
        slab_dead = (25 * 0.15 + 1.25) * L
        slab_live = self.live_load * L
        
        Nk_dead = self.floors * wall_self_weight + self.floors * slab_dead
        Nk_live = self.floors * slab_live
        Nd = LOAD_FACTORS['dead'] * Nk_dead + LOAD_FACTORS['live'] * Nk_live
        
        wk = self.wind_pressure
        w = wk * 1.0 * 1.0
        M_wind = w * H ** 2 / 8
        
        alpha_max = ALPHA_MAX[self.seismic_intensity]
        Geq = Nk_dead * 0.85
        F_ek = alpha_max * Geq
        M_seismic = F_ek * H * 0.6
        
        M_h = max(M_wind, M_seismic)
        
        beta_limit_data = BETA_LIMITS[self.seismic_intensity]
        beta_limit = beta_limit_data['basic'] * beta_limit_data['reduction']
        
        scheme_id = 0
        for rebar_d in REBAR_DIAMETERS:
            for rebar_s in REBAR_SPACINGS:
                for rebar_layers in REBAR_LAYERS:
                    for tube_od in TUBE_OUTER_DIAMETERS:
                        for tube_t in TUBE_THICKNESSES:
                            for tube_s in TUBE_SPACINGS:
                                scheme_id += 1
                                
                                H0 = min(self.floor_height, tube_s * 2)
                                beta = H0 / t
                                phi = interpolate_wall_phi(beta)
                                beta_pass = beta <= beta_limit
                                
                                Ac_mm2 = self.wall_thickness * 1000
                                Nu_concrete = phi * fc * Ac_mm2 / 1000
                                
                                As_per_m = self._calc_rebar_area(rebar_d, rebar_s) * rebar_layers
                                Nu_rebar = As_per_m * STEEL_DB['HPB300']['fy'] / 1000
                                
                                A_tube = self._calc_tube_area(tube_od, tube_t)
                                tube_count = max(1, int(1.0 / tube_s))
                                A_tube_per_m = A_tube * tube_count
                                Nu_tube = A_tube_per_m * STEEL_DB['Q235']['fy'] / 1000
                                
                                Nu_total = Nu_concrete + Nu_rebar + Nu_tube
                                axial_SF = Nd > 0 and Nu_total / Nd or 999
                                
                                W_concrete = 1000 * self.wall_thickness ** 2 / 6
                                M_concrete = ft * W_concrete / 1e6
                                
                                z = h0 - cover
                                My_rebar = (As_per_m / 2) * STEEL_DB['HPB300']['fy'] * z / 1e6
                                
                                I_tube = self._calc_tube_I(tube_od, tube_t)
                                I_total = I_tube * tube_count
                                W_tube = I_total / (tube_od / 2)
                                My_tube = W_tube * STEEL_DB['Q235']['fy'] / 1e6
                                
                                Mc_total = M_concrete + My_rebar + My_tube
                                bend_SF = M_h > 0 and Mc_total / M_h or 999
                                
                                steel_rebar = self._calc_rebar_weight(rebar_d, rebar_s, rebar_layers)
                                steel_tube = self._calc_tube_weight(tube_od, tube_t, tube_s)
                                total_steel = steel_rebar + steel_tube
                                
                                # 配筋率计算: ρ = As_total / (thickness × 1000)
                                Ac_mm2 = self.wall_thickness * 1000
                                rebar_ratio = (As_per_m / Ac_mm2) * 100  # 转换为百分比
                                rebar_ratio_pass = rebar_ratio >= self.min_rebar_ratio
                                
                                schemes.append(RebarDesignScheme(
                                    id=scheme_id,
                                    rebar_d=rebar_d,
                                    rebar_s=rebar_s,
                                    rebar_layers=rebar_layers,
                                    tube_od=tube_od,
                                    tube_t=tube_t,
                                    tube_s=tube_s,
                                    H0=H0,
                                    beta=beta,
                                    phi=phi,
                                    axial_SF=axial_SF,
                                    bend_SF=bend_SF,
                                    steel_kg_per_m2=total_steel,
                                    rebar_ratio=rebar_ratio,
                                    rebar_ratio_pass=rebar_ratio_pass,
                                    axial_pass=axial_SF >= self.target_safety_factor,
                                    bend_pass=bend_SF >= self.target_safety_factor,
                                    beta_pass=beta_pass
                                ))
        
        forces = {
            'Nd': Nd,
            'M_wind': M_wind,
            'M_seismic': M_seismic,
            'M_h': M_h,
            'beta_no_support': self.floor_height / t,
            'beta_limit': beta_limit
        }
        
        return schemes, forces
    
    @staticmethod
    def _calc_rebar_area(d: int, spacing: int) -> float:
        n = int(1000 / spacing)
        As_single = math.pi * d * d / 4
        return As_single * n
    
    @staticmethod
    def _calc_tube_area(od: int, t: int) -> float:
        id_val = od - 2 * t
        return math.pi * (od * od - id_val * id_val) / 4
    
    @staticmethod
    def _calc_tube_I(od: int, t: int) -> float:
        id_val = od - 2 * t
        return math.pi * (od ** 4 - id_val ** 4) / 64
    
    @staticmethod
    def _calc_rebar_weight(d: int, spacing: int, layers: int) -> float:
        area_per_bar = math.pi * d * d / 4
        n_per_dir = 1000 / spacing
        total_length = n_per_dir * 2 * layers
        volume = area_per_bar * total_length / 1e6
        return volume * STEEL_DENSITY
    
    @staticmethod
    def _calc_tube_weight(od: int, t: int, spacing: float) -> float:
        tube_area = RebarDesigner._calc_tube_area(od, t)
        tube_length = 1 / spacing
        volume = tube_area * tube_length / 1e6
        return volume * STEEL_DENSITY
    
    @staticmethod
    def get_economy_rating(steel_kg: float) -> str:
        if steel_kg < 15:
            return "⭐ 极经济"
        elif steel_kg < 25:
            return "⭐⭐ 经济"
        elif steel_kg < 35:
            return "⭐⭐⭐ 一般"
        elif steel_kg < 50:
            return "⭐⭐⭐⭐ 较高"
        else:
            return "⭐⭐⭐⭐⭐ 高"
    
    def filter_valid_schemes(self, schemes: List[RebarDesignScheme], 
                             min_rebar_ratio: float = None) -> List[RebarDesignScheme]:
        """过滤满足所有要求的方案"""
        if min_rebar_ratio is None:
            min_rebar_ratio = self.min_rebar_ratio
        
        valid = [s for s in schemes 
                 if s.axial_pass and s.bend_pass and s.beta_pass and s.rebar_ratio >= min_rebar_ratio]
        return sorted(valid, key=lambda x: x.steel_kg_per_m2)
