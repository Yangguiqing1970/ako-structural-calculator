# 阿格建筑科技 - 结构计算器

陶粒混凝土墙板结构计算器网页版，在线访问地址：https://share.streamlit.io

## 功能模块

### 1. 墙板结构验算
- 高厚比验算
- 荷载统计（恒载+活载）
- 轴压承载力验算
- 抗弯承载力验算
- 压弯组合验算
- 局压验算（铸钢连接盒）
- 挠度验算
- 裂缝验算
- 三方案对比（纯墙板/钢筋网/钢管龙骨）

### 2. 轴心受压柱验算
- H型钢/箱形截面支持
- 截面特性计算
- 长细比验算
- 强度验算
- 整体稳定验算
- 局部稳定验算（翼缘+腹板）
- 刚度验算

### 3. 墙板配筋设计
- 自动遍历所有配筋组合
- 按用钢量排序推荐
- 经济性评级

## 依据规范

- GB 50010-2010(2015版) 混凝土结构设计规范
- GB 50003-2011 砌体结构设计规范
- JGJ/T 12-2019 轻骨料混凝土应用技术标准
- GB 50009-2012 建筑结构荷载规范
- GB 50017-2017 钢结构设计标准

## 部署步骤

### 方法一：Streamlit Cloud（推荐，免费）

1. **创建GitHub仓库**
   - 登录 GitHub：https://github.com
   - 创建新仓库，命名为 `ako-structural-calculator`
   - 将以下文件上传到仓库：
     - `streamlit_app_v5.py`
     - `ako_structural_calculator_v5.py`
     - `requirements.txt`
     - `.streamlit/config.toml`

2. **连接 Streamlit Cloud**
   - 访问 https://share.streamlit.io
   - 使用 GitHub 账号登录
   - 点击 "New app"
   - 选择刚才创建的仓库
   - 设置 Main file path: `streamlit_app_v5.py`
   - 点击 "Deploy!"

3. **获得在线链接**
   - 部署成功后，获得永久URL，格式如：
   - `https://yourusername-ako-structural-calculator-main-xxxxx.streamlit.app`

### 方法二：本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 运行应用
streamlit run streamlit_app_v5.py

# 浏览器打开 http://localhost:8501
```

## 文件说明

```
├── streamlit_app_v5.py          # Streamlit 网页界面
├── ako_structural_calculator_v5.py  # 计算核心逻辑
├── requirements.txt             # Python 依赖
├── .streamlit/
│   └── config.toml             # Streamlit 配置
└── README.md                   # 本文件
```

## 核心修正（v4.0 → v5.0）

| 修正项 | v4.0(错) | v5.0(正确) |
|--------|----------|------------|
| LC7 fc | 5.7 MPa | 4.6 MPa |
| LC7 ft | 0.57 MPa | 0.65 MPa |
| LC10 fc | 8.0 MPa | 6.5 MPa |
| LC10 ft | 0.80 MPa | 0.85 MPa |
| 容重 γ | 16 kN/m³ | 7 kN/m³ |
| 荷载分项系数 | 1.35 | 1.3(恒)/1.5(活) |
| 地震作用 | 缺失 | 底部剪力法 |
| 局压验算 | 缺失 | 铸钢连接盒 |
| 挠度验算 | 缺失 | 风荷载挠度 |

## 联系方式

- 公司：阿格建筑科技有限公司
- 咨询：https://yangguiqing1970.github.io

## 免责声明

⚠️ 本计算工具为方案阶段估算，详细施工图设计必须由注册结构工程师进行复核确认，并承担相应法律责任。
