import streamlit as st
import numpy as np
import cadquery as cq
import plotly.graph_objects as go
import time

# --- APP CONFIG & STYLING ---
st.set_page_config(page_title="Jury Cam Designer", layout="wide")

# Custom CSS for a dark, professional look
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    div[data-testid="stMetricValue"] { font-size: 24px; color: #00d4ff; }
    .stTabs [data-baseweb="tab-list"] { gap: 24px; }
    .stTabs [data-baseweb="tab"] { 
        height: 50px; white-space: pre-wrap; background-color: #1e2130; 
        border-radius: 5px 5px 0px 0px; color: white;
    }
    .stTabs [aria-selected="true"] { background-color: #2e3b4e; border-bottom: 2px solid #00d4ff; }
    </style>
    """, unsafe_allow_html=True) # FIXED: Changed unsafe_allow_index to unsafe_allow_html

# --- SIDEBAR & CREDITS ---
with st.sidebar:
    st.title("Software Credits")
    st.info(f"**Advisor:** Prof. HAYRETTİN KARCI")
    
    with st.expander("👥 Development Team", expanded=True):
        st.write("**Ahmed Mohamed** (230207321)")
        st.write("**Mohamed Mohamed** (230207315)")
    
    st.caption("Reference: Myszka, 'Machines & Mechanisms'")
    st.divider()

    st.header("Simulation Engine")
    run_engine = st.toggle("Start Rotation", value=False)
    sim_speed = st.slider("RPM Factor", 1, 20, 10)
    
    st.divider()
    st.header("Geometric Specs")
    r0 = st.number_input("Base Radius (R0)", value=25.0)
    h = st.number_input("Total Lift (H)", value=20.0)
    offset = st.number_input("Follower Offset (e)", value=0.0)
    thickness = st.number_input("Cam Thickness", value=10.0)
    hole_dia = st.number_input("Shaft Diameter", value=8.0)

# --- MATH ENGINE ---
def get_kinematics(phi, beta, lift, motion_type, is_fall=False):
    theta = np.clip(phi / beta, 0, 1)
    if motion_type == "Constant Velocity":
        s, v, a = theta, 1/beta, 0
    elif motion_type == "Constant Acceleration":
        if theta <= 0.5:
            s, v, a = 2 * theta**2, 4 * theta / beta, 4 / beta**2
        else:
            s, v, a = 1 - 2 * (1 - theta)**2, 4 * (1 - theta) / beta, -4 / beta**2
    elif motion_type == "Harmonic":
        s = 0.5 * (1 - np.cos(np.pi * theta))
        v = (np.pi / (2 * beta)) * np.sin(np.pi * theta)
        a = (np.pi**2 / (2 * beta**2)) * np.cos(np.pi * theta)
    elif motion_type == "Cycloidal":
        s = theta - (1 / (2 * np.pi)) * np.sin(2 * np.pi * theta)
        v = (1 / beta) * (1 - np.cos(2 * np.pi * theta))
        a = (2 * np.pi / beta**2) * np.sin(2 * np.pi * theta)
    
    if is_fall: return lift * (1 - s), -lift * v, -lift * a
    return lift * s, lift * v, lift * a

# --- PRE-CALCULATION ---
scheme = st.sidebar.selectbox("Motion Law", ["Harmonic", "Cycloidal", "Constant Acceleration", "Constant Velocity"])
b_rise = np.radians(st.sidebar.slider("Rise Angle", 10, 180, 90))
b_dwell = np.radians(st.sidebar.slider("Upper Dwell", 0, 180, 30))
b_fall = np.radians(st.sidebar.slider("Fall Angle", 10, 180, 90))

angles = np.linspace(0, 2*np.pi, 360)
s_curve, v_curve, a_curve = [], [], []

for phi in angles:
    if phi < b_rise:
        s, v, a = get_kinematics(phi, b_rise, h, scheme)
    elif phi < (b_rise + b_dwell):
        s, v, a = h, 0, 0
    elif phi < (b_rise + b_dwell + b_fall):
        s, v, a = get_kinematics(phi - (b_rise + b_dwell), b_fall, h, scheme, is_fall=True)
    else:
        s, v, a = 0, 0, 0
    s_curve.append(s); v_curve.append(v); a_curve.append(a)

r_values = [r0 + s for s in s_curve]

# --- MAIN UI TABS ---
st.title("⚙️Cam Designer")
tab1, tab2, tab3 = st.tabs(["🎥 Live Simulation", "📊 Kinematic Analysis", "📦 3D Export"])

with tab1:
    col_sim, col_data = st.columns([2, 1])
    
    with col_data:
        st.subheader("Live Telemetry")
        l_metric = st.empty()
        a_metric = st.empty()
        v_metric = st.empty() 
        st.write("---")
        st.success(f"Current Law: **{scheme}**")
        st.warning("Istanbul Okan University | Mechatronics Dept.")

    with col_sim:
        plot_placeholder = st.empty()
        if 'total_frames' not in st.session_state: st.session_state.total_frames = 0
        if 'curr_deg' not in st.session_state: st.session_state.curr_deg = 0

        def draw_frame(deg):
            rad = np.radians(deg)
            x_vis = [r * np.cos(a - rad + np.pi/2) for a, r in zip(angles, r_values)]
            y_vis = [r * np.sin(a - rad + np.pi/2) for a, r in zip(angles, r_values)]
            idx = int(deg % 360)
            follower_y = r_values[idx]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=x_vis, y=y_vis, fill="toself", line=dict(color='#00d4ff', width=3)))
            fig.add_trace(go.Scatter(x=[offset, offset], y=[follower_y, follower_y + 40], mode='lines+markers', line=dict(color='#ff4b4b', width=8)))
            fig.add_trace(go.Scatter(x=[0], y=[0], marker=dict(size=12, color='white')))
            fig.update_layout(xaxis=dict(range=[-85, 85], visible=False), yaxis=dict(range=[-85, 115], visible=False), 
                              paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                              width=600, height=500, showlegend=False, margin=dict(l=0,r=0,t=0,b=0))
            return fig, follower_y, v_curve[idx]

        if run_engine:
            while run_engine:
                st.session_state.curr_deg = (st.session_state.curr_deg + sim_speed) % 360
                st.session_state.total_frames += 1
                fig, cur_s, cur_v = draw_frame(st.session_state.curr_deg)
                plot_placeholder.plotly_chart(fig, use_container_width=False, key=f"f_{st.session_state.total_frames}")
                l_metric.metric("Follower Lift", f"{cur_s - r0:.2f} mm")
                a_metric.metric("Angular Position", f"{st.session_state.curr_deg}°")
                v_metric.metric("Instant Velocity", f"{abs(cur_v):.2f} mm/rad")
                time.sleep(0.01)
        else:
            fig, _, _ = draw_frame(st.session_state.curr_deg)
            plot_placeholder.plotly_chart(fig, use_container_width=False, key="idle")

with tab2:
    st.subheader("S-V-A Diagrams")
    st.write("**Displacement Chart**")
    st.line_chart(s_curve)
    st.write("**Velocity Chart**")
    st.line_chart(v_curve)
    st.write("**Acceleration Chart**")
    st.line_chart(a_curve)

with tab3:
    st.subheader("Manufacturing & STL Generation")
    st.write("Click below to generate a high-fidelity STL file for 3D printing or CNC machining.")
    if st.button("🚀 Process 3D Geometry"):
        points = []
        for i, phi in enumerate(angles):
            r = r_values[i]
            adj = np.arcsin(offset/r) if offset != 0 else 0
            points.append((r * np.cos(phi + adj + np.pi/2), r * np.sin(phi + adj + np.pi/2)))
        try:
            cam_body = cq.Workplane("XY").polyline(points).close().extrude(thickness)
            if hole_dia > 0: cam_body = cam_body.faces(">Z").workplane().hole(hole_dia)
            cq.exporters.export(cam_body, "jury_cam.stl")
            st.success("Solid Model Processed Successfully!")
            with open("jury_cam.stl", "rb") as f:
                st.download_button("💾 Download .STL File", f, file_name="jury_cam_export.stl")
        except Exception as e: st.error(f"Modeling Error: {e}")

st.sidebar.markdown(f"""
    <div style="background-color:#1e2130; padding:10px; border-radius:5px; border:1px solid #00d4ff;">
        <p style="color:white; margin:0;">🔗 <b>Live Access:</b></p>
        <a href="https://your-link-here.streamlit.app" style="color:#00d4ff;">Project Web Link</a>
    </div>
""", unsafe_allow_html=True)

