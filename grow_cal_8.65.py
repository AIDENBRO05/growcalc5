import streamlit as st
import pandas as pd
import math

# --- CONFIG & STYLING ---
st.set_page_config(page_title="GrowMaster Pro v8", page_icon="🌿", layout="centered")
st.markdown("""
    <style>
    .stApp { background-color: #0e1117; color: #e0e0e0; }
    /* Mobile Button Styling */
    div.stButton > button:first-child { 
        background-color: #00E676; color: black; font-weight: 800; 
        border-radius: 12px; height: 3.5em; width: 100%; border: none;
    }
    /* Card Styling */
    div[data-testid="stMetric"] { 
        background-color: #1f2937; border-radius: 10px; padding: 10px; border: 1px solid #333; 
    }
    </style>
""", unsafe_allow_html=True)

# --- SESSION STATE ---
if 'devices' not in st.session_state:
    st.session_state.devices = [
        {"name": "Main LED", "watts": 480, "phase": "Both", "veg_h": 18.0, "flo_h": 12.0, "duty": 100},
        {"name": "Inline Fan", "watts": 45, "phase": "Both", "veg_h": 24.0, "flo_h": 24.0, "duty": 100},
        {"name": "Clip Fans", "watts": 30, "phase": "Both", "veg_h": 24.0, "flo_h": 24.0, "duty": 100}
    ]

# --- DATA ---
PRESETS = {
    "LED Light": 480, "Inline Fan 4in": 30, "Inline Fan 6in": 60,
    "Humidifier": 40, "Dehumidifier (Sm)": 280, "Dehumidifier (Lg)": 600,
    "AC Unit": 1000, "Heater": 750, "Cure Fridge": 150
}

# TENT SIZES: (Width_ft, Depth_ft, Height_ft)
TENT_DB = {
    "2x2x4 (Compact)": (2, 2, 4), 
    "2x2x5 (Tall Compact)": (2, 2, 5),
    "2x4x5 (Closet)": (2, 4, 5), 
    "3x3x6 (Standard)": (3, 3, 6),
    "3x3x7 (Tall)": (3, 3, 7),
    "4x4x6.5 (Standard)": (4, 4, 6.5), 
    "4x4x8 (Gorilla)": (4, 4, 8),
    "5x5x8 (Gorilla)": (5, 5, 8), 
    "4x8x6.5 (Wide)": (4, 8, 6.5),
    "Custom": (0, 0, 0)
}

# --- TABS ---
t_yield, t_energy, t_rosin, t_plan = st.tabs(["📊 Yield", "⚡ Energy", "🍯 Rosin", "🎯 Plan"])

# ==========================================
# TAB 1: YIELD (HEIGHT AWARE)
# ==========================================
with t_yield:
    st.caption("Yield Engine with Vertical Limit Logic")
    
    c1, c2 = st.columns(2)
    with c1:
        watts = st.number_input("Light True Watts (W)", value=480, step=50)
        
        # Tent Selector
        t_name = st.selectbox("Tent Size", list(TENT_DB.keys()), index=5)
        if t_name == "Custom":
            cust_w = st.number_input("Width (ft)", 4.0)
            cust_d = st.number_input("Depth (ft)", 4.0)
            cust_h = st.number_input("Height (ft)", 6.5)
            t_w, t_d, t_h = cust_w, cust_d, cust_h
        else:
            t_w, t_d, t_h = TENT_DB[t_name]
            st.caption(f"Dims: {t_w}'W x {t_d}'D x {t_h}'H")
            
    with c2:
        plants = st.number_input("Plant Count", value=4)
        pots = st.number_input("Pot Size (Gal)", value=5.0)

    with st.expander("🧬 Advanced Modifiers", expanded=False):
        col_a, col_b = st.columns(2)
        is_hydro = col_a.checkbox("Hydro/DWC")
        is_co2 = col_b.checkbox("CO2 Injection")
        is_auto = col_a.checkbox("Autoflower", value=True)
        is_scrog = col_b.checkbox("SCROG Net")

    # --- LOGIC ENGINE ---
    area = t_w * t_d
    
    # 1. LIGHT LIMIT
    lim_light = watts * 2.2 * (1.25 if is_co2 else 1.0)
    
    # 2. SPACE LIMIT
    lim_space = area * 65.0 * (1.15 if is_scrog else 1.0)
    
    # 3. ROOT LIMIT
    root_eff = 1.5 if is_hydro else 1.0
    plant_cap = 450 if is_auto else 900
    lim_root = min(30 + (pots * 40 * root_eff), plant_cap) * plants
    
    # 4. HEIGHT LIMIT
    usable_h = t_h - 2.5
    if usable_h < 2: usable_h = 1
    lim_height = (usable_h * 112) * (area / 4)

    # Final Calculation
    final_yield = min(lim_light, lim_space, lim_root, lim_height)
    st.session_state.yield_g = final_yield 

    st.divider()
    m1, m2 = st.columns(2)
    m1.metric("Predicted Yield", f"{final_yield:.0f} g", f"{final_yield/28.35:.1f} oz")
    m2.metric("Efficiency", f"{final_yield/watts:.2f} g/w")
    
    st.bar_chart(pd.DataFrame({
        "Limit Factor": ["Light Power", "Floor Area", "Root Mass", "Vert Height"],
        "Max Grams": [lim_light, lim_space, lim_root, lim_height]
    }), x="Limit Factor", y="Max Grams", color="#00E676")
    
    if final_yield == lim_height:
        st.error("🚨 VERTICAL LIMIT REACHED: Your tent is too short.")

# ==========================================
# TAB 2: ENERGY (GRANULAR)
# ==========================================
with t_energy:
    st.caption("Granular Power Calculator")
    
    c_r, c_v, c_f = st.columns([2, 1, 1])
    rate = c_r.number_input("$/kWh Cost", value=0.14, format="%.3f")
    days_v = c_v.number_input("Veg Days", 30)
    days_f = c_f.number_input("Flo Days", 65)

    with st.expander("➕ Add Equipment", expanded=False):
        c_new, c_btn = st.columns([3, 1])
        new_item = c_new.selectbox("Device Type", list(PRESETS.keys()))
        if c_btn.button("Add"):
            is_light = "Light" in new_item
            st.session_state.devices.append({
                "name": new_item, 
                "watts": PRESETS[new_item], 
                "phase": "Both", 
                "veg_h": 18.0 if is_light else 24.0, 
                "flo_h": 12.0 if is_light else 24.0, 
                "duty": 100
            })
            st.rerun()

    total_kwh_cycle = 0
    st.write("---")
    
    for i, d in enumerate(st.session_state.devices):
        c_head, c_del = st.columns([5, 1])
        with c_head:
            with st.expander(f"**{d['name']}** ({d['watts']}W)", expanded=False):
                d['watts'] = st.number_input(f"Watts (W)", value=d['watts'], key=f"w_{i}")
                d['phase'] = st.radio("Active Phase", ["Both", "Veg Only", "Flower Only"], index=0, horizontal=True, key=f"p_{i}")
                
                c_h1, c_h2 = st.columns(2)
                if d['phase'] in ["Both", "Veg Only"]:
                    d['veg_h'] = c_h1.slider("Veg Hours/Day", 0.0, 24.0, d['veg_h'], key=f"vh_{i}")
                else: d['veg_h'] = 0
                    
                if d['phase'] in ["Both", "Flower Only"]:
                    d['flo_h'] = c_h2.slider("Flo Hours/Day", 0.0, 24.0, d['flo_h'], key=f"fh_{i}")
                else: d['flo_h'] = 0
                
                d['duty'] = st.slider("Duty/Intensity %", 1, 100, d['duty'], key=f"dt_{i}")

        if c_del.button("❌", key=f"del_{i}"): 
            st.session_state.devices.pop(i)
            st.rerun()
        
        daily_kwh_v = (d['watts'] * d['veg_h'] * (d['duty']/100)) / 1000
        daily_kwh_f = (d['watts'] * d['flo_h'] * (d['duty']/100)) / 1000
        cycle_kwh = (daily_kwh_v * days_v) + (daily_kwh_f * days_f)
        total_kwh_cycle += cycle_kwh

    cycle_cost = total_kwh_cycle * rate
    total_days = days_v + days_f
    avg_daily = cycle_cost / total_days if total_days > 0 else 0
    
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Daily Avg", f"${avg_daily:.2f}")
    c2.metric("Monthly", f"${avg_daily*30:.2f}")
    c3.metric("Full Cycle", f"${cycle_cost:.0f}")

# ==========================================
# TAB 3: ROSIN (CLEAN)
# ==========================================
with t_rosin:
    st.caption("Solventless Extraction")
    
    in_g = st.number_input("Flower Input (g)", value=float(st.session_state.get('yield_g', 100)))
    method = st.radio("Method", ["Flower Rosin (Squish)", "Hash Rosin (Wash)"])
    
    if "Squish" in method:
        ret = st.slider("Return %", 5, 35, 20)
        out = in_g * (ret/100)
        st.metric("Flower Rosin", f"{out:.1f} g")
    else:
        c_w, c_p = st.columns(2)
        wash = c_w.slider("Wash Yield %", 1.0, 30.0, 15.0)
        press = c_p.slider("Press Yield %", 40, 95, 80)
        
        hash_g = in_g * (wash/100)
        rosin_g = hash_g * (press/100)
        c_w.metric("Bubble Hash", f"{hash_g:.1f} g")
        c_p.metric("Live Rosin", f"{rosin_g:.1f} g")

# ==========================================
# TAB 4: PLAN (MAX DETAIL)
# ==========================================
with t_plan:
    st.caption("Detailed Grow Recipes")
    
    target_oz = st.number_input("Target Harvest (oz)", value=5.0)
    target_g = target_oz * 28.35
    
    # --- CALCULATIONS ---
    # Standard Requirements
    std_watts = target_g / 1.5
    std_sqft = target_g / 40.0
    
    st.divider()
    
    # --- RECIPE 1: SPEED (SOG) ---
    with st.expander("⚡ Speed Run (Sea of Green)", expanded=True):
        col1, col2 = st.columns(2)
        # SOG Logic: Small pots, many plants, fast turnover
        sog_plants = math.ceil(std_sqft * 1.5) # 1.5 plants per sqft
        sog_sqft = math.ceil(std_sqft * 0.8) # Dense packing
        sog_dim = math.ceil(math.sqrt(sog_sqft))
        
        col1.write(f"**Tent:** {sog_dim}x{sog_dim} or {sog_dim-1}x{sog_dim+1}")
        col1.write(f"**Light:** {math.ceil(std_watts/50)*50}W LED")
        col1.write(f"**Veg Time:** 2-3 Weeks")
        
        col2.write(f"**Plants:** {sog_plants}")
        col2.write(f"**Pots:** 1 - 2 Gallon")
        col2.write(f"**Tech:** Topping (Once), Heavy Defoliation")

    # --- RECIPE 2: BALANCED (Standard) ---
    with st.expander("⚖️ Balanced Hybrid (Standard)", expanded=True):
        col1, col2 = st.columns(2)
        # Standard Logic
        bal_plants = math.ceil(std_sqft / 4) # 4sqft per plant
        if bal_plants < 1: bal_plants = 1
        bal_dim = math.ceil(math.sqrt(std_sqft))
        
        col1.write(f"**Tent:** {bal_dim}x{bal_dim}")
        col1.write(f"**Light:** {math.ceil(std_watts/50)*50}W LED")
        col1.write(f"**Veg Time:** 4-5 Weeks")
        
        col2.write(f"**Plants:** {bal_plants}")
        col2.write(f"**Pots:** 5 Gallon")
        col2.write(f"**Tech:** LST (Low Stress Training)")

    # --- RECIPE 3: YIELD MASTER (SCROG) ---
    with st.expander("👑 Yield Master (SCROG)", expanded=True):
        col1, col2 = st.columns(2)
        # Scrog Logic: Few plants, huge pots, long veg
        scrog_plants = math.ceil(std_sqft / 9) # 9sqft per plant (monster)
        if scrog_plants < 1: scrog_plants = 1
        scrog_dim = math.ceil(math.sqrt(std_sqft * 1.2)) # Extra room for ease
        
        col1.write(f"**Tent:** {scrog_dim}x{scrog_dim}")
        col1.write(f"**Light:** {math.ceil((std_watts*1.2)/50)*50}W + CO2")
        col1.write(f"**Veg Time:** 8+ Weeks")
        
        col2.write(f"**Plants:** {scrog_plants}")
        col2.write(f"**Pots:** 7 - 10 Gallon")
        col2.write(f"**Tech:** Trellis Net (Screen), CO2 >1200ppm")