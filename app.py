import streamlit as st
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
import plotly.express as px
from threat_engine import fetch_live_threats
from alert_dispatcher import send_telegram_alert, format_sms_payload

st.set_page_config(
    page_title="GeoShield | Travel Threat Intelligence",
    page_icon="🛡️",
    layout="wide"
)

# Dark Military Theme Styling
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #1a1c24; padding: 12px; border-radius: 8px; border: 1px solid #2d3139; }
    .sos-panel {
        background-color: #2b0b0e;
        padding: 20px;
        border-radius: 8px;
        border: 2px solid #e63946;
        margin-top: 20px;
    }
    .sms-console {
        background-color: #0b0f19;
        font-family: monospace;
        padding: 15px;
        border-radius: 6px;
        border: 1px dashed #00d4ff;
        color: #00d4ff;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🛡️ GeoShield — Travel Threat & Risk Intelligence")
st.caption("Real-Time Geopolitical Risk, Terror Early Warning & Incident Broadcast System")

# ==========================================
# SIDEBAR: SEARCH & BROADCAST CHANNELS
# ==========================================
st.sidebar.header("📍 Surveillance Radar")

with st.sidebar.form("search_form"):
    city_input = st.text_input("Enter Destination City:", value="Chandrapur")
    scan_radius_km = st.slider("Surveillance Radius (km):", 10, 100, 35)
    submitted = st.form_submit_button("Run Threat Analysis 🛰️")

st.sidebar.markdown("---")
st.sidebar.header("📡 Incident Broadcast Hub")
st.sidebar.caption("Auto-dispatches warnings when Threat Index > 65")
user_phone = st.sidebar.text_input("Traveller Emergency Phone:", value="+91-9876543210")
tg_token = st.sidebar.text_input("Telegram Bot Token (Optional):", type="password")
tg_chat_id = st.sidebar.text_input("Telegram Chat ID (Optional):")

# State Management
if "active_city" not in st.session_state:
    st.session_state.active_city = "Chandrapur"
    st.session_state.active_radius = 35

if submitted and city_input.strip():
    st.session_state.active_city = city_input.strip()
    st.session_state.active_radius = scan_radius_km

target_city = st.session_state.active_city
target_radius = st.session_state.active_radius

# Geocoder Resolver
geolocator = Nominatim(user_agent=f"geoshield_locator_{target_city.lower().replace(' ', '_')}")

@st.cache_data(show_spinner=False)
def resolve_city_coords(name):
    try:
        loc = geolocator.geocode(name, timeout=10)
        return (loc.latitude, loc.longitude, loc.address) if loc else (None, None, None)
    except Exception:
        return (None, None, None)

lat, lon, address = resolve_city_coords(target_city)

if lat is None:
    st.error(f"Could not locate '{target_city}'. Please check the spelling.")
    st.stop()

# Data Harvest
query_key = f"{target_city.lower()}_{target_radius}"
if "last_executed_key" not in st.session_state or st.session_state.last_executed_key != query_key:
    with st.spinner(f"Harvesting intelligence for {target_city.title()}..."):
        threats, risk_score = fetch_live_threats(target_city, lat, lon, target_radius)
        st.session_state.current_threats = threats
        st.session_state.current_score = risk_score
        st.session_state.last_executed_key = query_key

threats = st.session_state.current_threats
risk_score = st.session_state.current_score

# ==========================================
# METRICS ROW
# ==========================================
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Monitored City", target_city.title())
with col2:
    if risk_score >= 65:
        badge = "CRITICAL THREAT"
    elif risk_score >= 35:
        badge = "ELEVATED RISK"
    else:
        badge = "SECURE / LOW RISK"
    st.metric("Threat Index", f"{risk_score} / 100", delta=badge, delta_color="inverse")
with col3:
    st.metric("Active Threat Zones", len(threats))
with col4:
    st.metric("Radar Perimeter", f"{target_radius} km")

st.markdown("---")

# ==========================================
# INTERACTIVE MAP & FEED
# ==========================================
col_map, col_info = st.columns([2.1, 1.2])

with col_map:
    st.subheader(f"🗺️ Real-Time Intelligence Grid: {target_city.title()}")
    threat_map = folium.Map(location=[lat, lon], zoom_start=11, tiles="OpenStreetMap")
    
    folium.Circle(
        location=[lat, lon],
        radius=target_radius * 1000,
        color="#0077b6",
        weight=2,
        fill=True,
        fill_opacity=0.06,
        popup=f"Perimeter: {target_radius} km"
    ).add_to(threat_map)
    
    folium.Marker(
        [lat, lon],
        popup=f"<b>Epicenter:</b> {target_city}",
        icon=folium.Icon(color="blue", icon="shield")
    ).add_to(threat_map)
    
    for item in threats:
        folium.Circle(
            location=[item["lat"], item["lon"]],
            radius=1000,
            color=item["color"],
            fill=True,
            fill_color=item["color"],
            fill_opacity=0.45,
            weight=2,
            popup=f"<b>{item['severity']}</b><br>{item['title']}"
        ).add_to(threat_map)
        
    st_folium(threat_map, width=750, height=480, returned_objects=[])

with col_info:
    st.subheader("📰 Live Incident Feed")
    for idx, item in enumerate(threats, 1):
        with st.expander(f"{item['severity']} #{idx}"):
            st.write(f"**Headline:** {item['title']}")
            st.caption(f"Category: `{item['keyword']}` | Wire: {item['source']}")
            if item.get("url") and item["url"] != "#":
                st.markdown(f"[Read Full Intelligence]({item['url']})")

st.markdown("---")

# ==========================================
# THREAT DISTRIBUTION & AI ADVISORY
# ==========================================
col_chart, col_advisory = st.columns([1.3, 1.7])

with col_chart:
    st.subheader("📊 Threat Distribution")
    severities = [t["severity"].split(" ")[-1] for t in threats]
    fig = px.histogram(
        x=severities,
        color=severities,
        labels={"x": "Severity Category", "y": "Count"},
        color_discrete_map={
            "Threat": "#e63946",
            "Warning": "#f4a261",
            "Caution": "#e9c46a",
            "Safe": "#2a9d8f",
            "Informational": "#2a9d8f"
        }
    )
    fig.update_layout(template="plotly_dark", height=260, showlegend=False, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

with col_advisory:
    st.subheader("🛡️ AI Travel Safety Advisory")
    if risk_score >= 65:
        st.error("⚠️ CRITICAL ADVISORY: Active conflict zone identified. High probability of armed confrontation or civil disorder.")
    elif risk_score >= 35:
        st.warning("⚠️ ELEVATED CAUTION: Civil unrest, strikes, or checkpoints active within the perimeter.")
    else:
        st.success("✅ NORMAL TRANSIT: Destination perimeter rated secure.")

    top_issue = threats[0]["title"] if threats else "No specific incidents"
    st.write(f"**Primary Field Alert:** {top_issue}")
    st.markdown("• **Emergency Response:** Dial 112 for Police & Quick Response Teams.")

# ==========================================
# CRITICAL INCIDENT BROADCAST SYSTEM (>65 Score)
# ==========================================
if risk_score >= 65:
    st.markdown("---")
    st.markdown("""
        <div class="sos-panel">
            <h3 style="color: #ff3344; margin:0;">🚨 AUTOMATIC SOS INCIDENT BROADCAST TRIGGERED</h3>
            <p style="color: #f1faee; margin-top:5px;">
                Threat Index exceeded critical threshold (>65). Field operators and registered travellers require immediate advisory transmission.
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    col_sos_action, col_sos_log = st.columns([1.2, 1.8])
    
    with col_sos_action:
        st.subheader("📡 Dispatch Emergency Alert")
        st.write(f"Target Recipient: `{user_phone}`")
        
        if st.button("Transmit Instant SOS Broadcast 🚀", type="primary"):
            # Telegram Dispatch Check
            if tg_token and tg_chat_id:
                success, msg = send_telegram_alert(tg_token, tg_chat_id, target_city, risk_score, top_issue)
                if success:
                    st.success("✅ Live Telegram Push Alert Transmitted!")
                else:
                    st.warning(f"Telegram Delivery Note: {msg}")
            
            # SMS Payload Generation
            sms_payload = format_sms_payload(target_city, risk_score, top_issue, user_phone)
            st.session_state.last_broadcast = sms_payload
            st.toast("Emergency broadcast packet pushed through gateway!")
            
    with col_sos_log:
        st.subheader("📟 Incident Dispatch Packet")
        if "last_broadcast" in st.session_state:
            payload = st.session_state.last_broadcast
            st.markdown(f"""
                <div class="sms-console">
                [TRANSMISSION LOG]<br>
                STATUS: {payload['status']}<br>
                GATEWAY: {payload['gateway']}<br>
                RECIPIENT: {payload['recipient']}<br>
                TIMESTAMP: {payload['timestamp']}<br>
                BODY: "{payload['text']}"
                </div>
            """, unsafe_allow_html=True)
        else:
            st.info("Click 'Transmit Instant SOS Broadcast' to generate and dispatch the emergency packet.")