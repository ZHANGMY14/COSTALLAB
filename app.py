import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from coastallab.solver import run_simulation

st.set_page_config(page_title="CoastalLab | BEM–Delft3D", page_icon="🌊", layout="wide")

st.markdown("""
<style>
.stApp {background: #071626; color: #e6f0fa;}
[data-testid="stSidebar"] {background: #0b2035;}
h1,h2,h3 {color:#e6f4ff;}
div[data-testid="stMetric"] {background:#102b45; border:1px solid #1c496b; padding:12px; border-radius:8px;}
.stButton>button {background:#087eaa; color:white; border:0; border-radius:6px;}
.small-note {color:#9fb6ca; font-size:0.88rem;}
</style>
""", unsafe_allow_html=True)

st.title("🌊 CoastalLab")
st.caption("BEM–Delft3D Research Platform · Local numerical prototype")
st.markdown("二维近岸波浪传播与离岸堤绕射演示，并提供基于波能梯度的简化床面响应计算。")

with st.sidebar:
    st.header("模型控制台")
    st.subheader("计算域")
    nx = st.slider("X方向网格数", 50, 140, 80, 5)
    ny = st.slider("Y方向网格数", 40, 120, 60, 5)
    length_x = st.number_input("计算域长度 X (m)", 200.0, 2000.0, 800.0, 50.0)
    length_y = st.number_input("计算域宽度 Y (m)", 150.0, 1200.0, 500.0, 50.0)
    st.subheader("波浪条件")
    depth = st.slider("平均水深 (m)", 3.0, 30.0, 10.0, 0.5)
    height = st.slider("入射波高 H (m)", 0.2, 4.0, 1.5, 0.1)
    period = st.slider("波浪周期 T (s)", 3.0, 16.0, 8.0, 0.5)
    direction = st.slider("入射方向 (°，相对 +X)", -25, 25, 0, 1)
    st.subheader("离岸堤")
    breakwater = st.checkbox("启用离岸堤", True)
    bw_x = st.slider("离岸堤中心 X (m)", 100.0, 700.0, 420.0, 10.0)
    bw_y = st.slider("离岸堤中心 Y (m)", 80.0, 420.0, 250.0, 10.0)
    bw_length = st.slider("离岸堤长度 (m)", 30.0, 220.0, 100.0, 5.0)
    bw_width = st.slider("离岸堤宽度 (m)", 5.0, 35.0, 15.0, 1.0)
    st.subheader("床面响应（简化）")
    morph_time = st.slider("形态演变时长 (h)", 0.0, 72.0, 12.0, 1.0)
    mobility = st.slider("泥沙活动系数", 0.0, 2.0, 0.6, 0.05)
    run = st.button("▶ 运行数值模拟", type="primary", use_container_width=True)

if "result" not in st.session_state:
    st.session_state.result = None

if run:
    params = dict(nx=nx, ny=ny, length_x=length_x, length_y=length_y,
                  depth=depth, wave_height=height, period=period,
                  direction_deg=direction, breakwater=breakwater,
                  bw_x=bw_x, bw_y=bw_y, bw_length=bw_length,
                  bw_width=bw_width, morph_hours=morph_time,
                  mobility=mobility)
    with st.spinner("正在组装二维波动方程并求解……"):
        st.session_state.result = run_simulation(params)

res = st.session_state.result
if res is None:
    st.info("请在左侧设置参数，然后点击 **运行数值模拟**。首次运行将求解二维复数 Helmholtz 波场。")
    st.markdown("""
    **当前版本包含**
    - 可调计算域、网格、水深、波高、周期和入射方向
    - 可启停并调整离岸堤几何尺寸
    - 二维频域波场求解（稀疏线性方程）
    - 波高场、床面变化估算、关键指标与 CSV 导出
    """)
    st.stop()

m1, m2, m3, m4 = st.columns(4)
m1.metric("计算网格", f"{nx} × {ny}")
m2.metric("入射波高", f"{height:.2f} m")
m3.metric("最大局部波高", f"{res['H'].max():.2f} m")
m4.metric("床面最大变化", f"{np.max(np.abs(res['dz'])):.3f} m")

tab1, tab2, tab3 = st.tabs(["波浪场", "床面响应", "数值摘要"])
with tab1:
    fig, ax = plt.subplots(figsize=(11, 5.5))
    im = ax.pcolormesh(res["X"], res["Y"], res["H"], shading="auto", cmap="turbo")
    if breakwater:
        ax.add_patch(plt.Rectangle((bw_x-bw_length/2, bw_y-bw_width/2), bw_length, bw_width,
                                   color="#202a35", ec="white", lw=1.2, zorder=5))
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
    ax.set_title("计算波高 H(x,y) (m)")
    fig.colorbar(im, ax=ax, label="Wave height (m)")
    st.pyplot(fig, use_container_width=True); plt.close(fig)
with tab2:
    fig, ax = plt.subplots(figsize=(11, 5.5))
    im = ax.pcolormesh(res["X"], res["Y"], res["dz"], shading="auto", cmap="RdBu_r")
    if breakwater:
        ax.add_patch(plt.Rectangle((bw_x-bw_length/2, bw_y-bw_width/2), bw_length, bw_width,
                                   color="#202a35", ec="white", lw=1.2, zorder=5))
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
    ax.set_title("简化床面高程变化 Δzb (m)")
    fig.colorbar(im, ax=ax, label="Bed level change (m)")
    st.pyplot(fig, use_container_width=True); plt.close(fig)
    st.warning("床面响应目前是用于界面与耦合流程验证的简化参数化估算，不是 Delft3D 的泥沙输运/形态模块。")
with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.write("**波场求解**")
        st.write(f"平均计算波高：{np.mean(res['H']):.3f} m")
        st.write(f"最大计算波高：{np.max(res['H']):.3f} m")
        st.write(f"最小计算波高：{np.min(res['H']):.3f} m")
        st.write(f"求解残差：{res['residual']:.3e}")
    with c2:
        st.write("**床面响应**")
        st.write(f"最大冲淤：{np.max(res['dz']):.4f} m")
        st.write(f"最小冲淤：{np.min(res['dz']):.4f} m")
        st.write(f"形态演变时长：{morph_time:.1f} h")
    st.download_button("下载模拟结果 CSV", data=res["csv"], file_name="coastallab_results.csv", mime="text/csv")
    st.caption("CSV包含网格坐标、波高和估算床面变化。")

st.divider()
st.markdown('<p class="small-note">研究原型 v0.1 · 计算内核为二维常系数频域 Helmholtz 近似 + 海床响应参数化示例。并非已验证的 DRBEM 或 Delft3D 求解器。</p>', unsafe_allow_html=True)
