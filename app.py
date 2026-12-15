import streamlit as st
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="실리콘 전자 이동 시뮬레이터", page_icon="⚛️", layout="wide")
st.title("실리콘 결정 구조에 따른 전자 이동 시뮬레이션")
st.caption("교육용 개념 모델 · Python / Streamlit")

st.info(
    "이 프로그램은 실제 양자역학적 전자 상태를 계산하지 않습니다. "
    "전기장에 따른 이동 방향성과 결정 결함에 의한 산란을 단순화한 확률 모델입니다. "
    "격자는 실제 다이아몬드 입방 구조를 정확히 재현한 그림이 아닌 2차원 모식도입니다."
)

with st.sidebar:
    st.header("시뮬레이션 설정")
    defect_pct = st.slider("결정 결함 비율 (%)", 0, 30, 8)
    field = st.slider("전기장 세기 (상대값)", 0.0, 1.0, 0.6, 0.05)
    n_e = st.slider("전자 수", 1, 30, 12)
    n_steps = st.slider("이동 단계 수", 10, 100, 60, 5)
    seed = st.number_input("난수 시드", 0, 99999, 12)
    run = st.button("시뮬레이션 실행", type="primary")

def simulate(mask, field_strength, count, steps, rng):
    h, w = mask.shape
    paths, distances, collisions = [], [], []
    p_right = 0.5 + 0.45 * field_strength
    for _ in range(count):
        x, y = 1, int(rng.integers(1, h - 1))
        path, hit = [(x, y)], 0
        for _ in range(steps):
            dx = 1 if rng.random() < p_right else -1
            dy = int(rng.choice([-1, 0, 1], p=[0.25, 0.5, 0.25]))
            nx, ny = int(np.clip(x + dx, 0, w - 1)), int(np.clip(y + dy, 0, h - 1))
            if mask[ny, nx] and rng.random() < 0.9:
                hit += 1
                dx, dy = [(1, 0), (-1, 0), (0, 1), (0, -1)][int(rng.integers(4))]
                nx, ny = int(np.clip(x + dx, 0, w - 1)), int(np.clip(y + dy, 0, h - 1))
            x, y = nx, ny
            path.append((x, y))
        paths.append(path)
        distances.append(x - 1)
        collisions.append(hit)
    return paths, np.array(distances), np.array(collisions)

if "result" not in st.session_state:
    st.session_state.result = None

if run or st.session_state.result is None:
    rng = np.random.default_rng(int(seed))
    rows, cols = 13, 25
    mask = np.zeros((rows, cols), dtype=bool)
    candidates = [(y, x) for y in range(1, rows - 1) for x in range(3, cols - 1)]
    n_defects = int(len(candidates) * defect_pct / 100)
    if n_defects:
        for idx in rng.choice(len(candidates), size=n_defects, replace=False):
            y, x = candidates[int(idx)]
            mask[y, x] = True
    paths, distances, hits = simulate(mask, field, n_e, n_steps, rng)
    st.session_state.result = (mask, paths, distances, hits)

mask, paths, distances, hits = st.session_state.result

col1, col2 = st.columns([1.7, 1])
with col1:
    st.subheader("① 결정 격자와 전자 이동 경로")
    fig = go.Figure()
    ax, ay = [], []
    for y in range(mask.shape[0]):
        for x in range(mask.shape[1]):
            ax.append(x + (0.5 if y % 2 else 0))
            ay.append(y)
    fig.add_trace(go.Scatter(
        x=ax, y=ay, mode="markers",
        marker=dict(size=9, color="#9aa4b2"),
        name="실리콘 원자(모식도)", hoverinfo="skip"
    ))
    dy, dx = np.where(mask)
    if len(dx):
        fig.add_trace(go.Scatter(
            x=dx + np.where(dy % 2, 0.5, 0), y=dy, mode="markers",
            marker=dict(size=13, symbol="x", color="#e45756"),
            name="결정 결함"
        ))
    palette = ["#2563eb", "#16a34a", "#9333ea", "#ea580c", "#0891b2",
               "#be123c", "#4d7c0f", "#7c3aed", "#0f766e", "#c2410c"]
    for i, path in enumerate(paths):
        px = [x + (0.5 if y % 2 else 0) for x, y in path]
        py = [y for x, y in path]
        c = palette[i % len(palette)]
        fig.add_trace(go.Scatter(
            x=px, y=py, mode="lines+markers",
            line=dict(width=1.7, color=c), marker=dict(size=4, color=c),
            name=f"전자 {i+1}", opacity=0.8
        ))
    fig.add_annotation(x=0.5, y=1.08, xref="paper", yref="paper",
                       text="전기장에 따른 평균적인 이동 방향  →",
                       showarrow=False, font=dict(color="#2563eb", size=13))
    fig.update_layout(
        height=500, margin=dict(l=10, r=10, t=55, b=10),
        xaxis_title="격자 위치(모식 단위)", yaxis_title="격자 위치(모식 단위)",
        xaxis=dict(showgrid=False, range=[-1, 26]),
        yaxis=dict(showgrid=False, range=[-1, 14], scaleanchor="x", scaleratio=1),
        legend=dict(orientation="h", y=-0.2), plot_bgcolor="white"
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("② 결과 요약")
    st.metric("전자당 평균 오른쪽 순이동", f"{np.mean(distances):.1f} 격자")
    st.metric("전자당 평균 산란 횟수", f"{np.mean(hits):.1f} 회")
    st.metric("결함 지점 수", f"{int(mask.sum())} 개")
    hist = go.Figure(go.Histogram(x=distances, nbinsx=10, marker_color="#3b82f6"))
    hist.update_layout(title="전자별 순이동 거리 분포",
                       xaxis_title="오른쪽 방향 순이동 거리(격자)",
                       yaxis_title="전자 수", height=270,
                       margin=dict(l=10, r=10, t=45, b=10))
    st.plotly_chart(hist, use_container_width=True)

st.subheader("③ 결과 해석")
st.markdown(
    f"- 전기장 세기: **{field:.2f}** (값이 커질수록 오른쪽 이동 편향이 커집니다.)\n"
    f"- 결함 비율 설정: **{defect_pct}%** (결함 지점에 도달하면 진행 방향이 무작위로 바뀝니다.)\n"
    "- 결함 비율을 바꾸며 평균 산란 횟수와 순이동 거리의 변화를 비교해 보세요."
)
st.warning(
    "주의: 실제 실리콘의 전자 이동도는 온도, 도핑 농도, 결정 방향, 포논 산란, "
    "에너지 밴드 구조 등 여러 요인의 영향을 받습니다. 이 모형의 수치를 실제 이동도나 "
    "CPU·GPU 성능으로 직접 환산할 수는 없습니다."
)
with st.expander("탐구 보고서에 활용할 수 있는 설명"):
    st.write(
        "실리콘 결정 격자를 2차원 모식도로 나타내고, 전기장에 의해 전자가 한 방향으로 "
        "이동하려는 경향과 결정 결함에서 진행 방향이 바뀌는 산란 현상을 확률적으로 구현하였다. "
        "결함 비율에 따른 평균 순이동 거리와 산란 횟수를 비교하여 결정의 불완전성이 "
        "전하 운반자의 이동에 영향을 줄 수 있음을 시각적으로 관찰하도록 설계하였다."
    )
st.caption("사용 기술: Python · Streamlit · NumPy · Plotly")
