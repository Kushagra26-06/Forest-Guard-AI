import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
from datetime import datetime, timedelta
import json

# Page configuration
st.set_page_config(
    page_title="ForestGuard AI - Environmental Intelligence Dashboard",
    page_icon="🌲",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom dark theme
st.markdown("""
<style>
    .stApp {
        background-color: #0a0e27;
    }
    .main {
        background-color: #0a0e27;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff;
        font-family: 'Segoe UI', sans-serif;
    }
    .stMetric {
        background-color: #16213e;
        border: 1px solid #1e3a5f;
        border-radius: 10px;
        padding: 15px;
        margin: 10px 0;
    }
    .stMetric label {
        color: #88ccff;
        font-size: 14px;
    }
    .stMetric [data-testid="stMetricValue"] {
        color: #ffffff;
        font-size: 28px;
        font-weight: bold;
    }
    .stDataFrame {
        background-color: #16213e;
        border: 1px solid #1e3a5f;
        border-radius: 10px;
    }
    .stDataFrame table {
        color: #ffffff;
    }
    .stDataFrame th {
        background-color: #1e3a5f;
        color: #88ccff;
    }
    .stDataFrame tr:hover {
        background-color: #233a5c;
    }
    div[data-testid="stSidebar"] {
        background-color: #0d1229;
    }
    .css-1d391kg {
        background-color: #0a0e27;
    }
    .info-box {
        background-color: #16213e;
        border-left: 4px solid #e63946;
        padding: 15px;
        border-radius: 5px;
        margin: 10px 0;
    }
    .info-box-green {
        background-color: #16213e;
        border-left: 4px solid #2ec4b6;
        padding: 15px;
        border-radius: 5px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# Mock data generation functions
def generate_temperature_data():
    dates = [datetime.now() - timedelta(days=i) for i in range(30, 0, -1)]
    temps = np.random.normal(28, 3, 30)
    return pd.DataFrame({'Date': dates, 'Temperature': temps})

def generate_fire_activity_data():
    dates = pd.date_range(start='2021-08-01', end='2021-10-19', freq='D')
    fire_counts = np.random.poisson(50, len(dates))
    return pd.DataFrame({'Date': dates, 'Fire Count': fire_counts})

def generate_forest_cover_loss():
    years = list(range(2001, 2020))
    loss = np.random.normal(1500, 300, len(years))
    return pd.DataFrame({'Year': years, 'Forest Cover Loss (ha)': loss})

def generate_confidence_data():
    return pd.DataFrame({
        'Confidence Level': ['High', 'Medium', 'Low'],
        'Count': [5200, 1800, 800]
    })

def generate_land_cover_data():
    return pd.DataFrame({
        'Land Cover': ['Trees', 'Crops', 'Scrub/shrub', 'Grass', 'Water'],
        'Area (ha)': [4500000, 2800000, 1500000, 900000, 300000]
    })

def generate_fire_data_table():
    mgrs_codes = ['22MDS', '22MDT', '22MDU', '22MDV', '22MEA', '22MEB', '22MEC', '22MED']
    data = []
    for code in mgrs_codes:
        data.append({
            'Military Grid Reference': code,
            'Fire Radiative Power (MW)': np.random.uniform(10, 100),
            'Land Cover Category': np.random.choice(['Trees', 'Crops', 'Scrub/shrub', 'Grass']),
            'Forest Carbon Flux (Mg/CO2e)': np.random.uniform(30, 80),
            'Forest Cover Loss (Year)': np.random.choice([2018, 2019, 2020, 2021]),
            'Temperature (°C)': np.random.uniform(25, 35),
            'Wind Speed (km/h)': np.random.uniform(5, 20),
            'Precipitation (mm)': np.random.uniform(0, 10)
        })
    return pd.DataFrame(data)

# Sidebar navigation
with st.sidebar:
    st.title("🌲 ForestGuard AI")
    st.markdown("---")
    
    page = st.radio(
        "Navigation",
        ["Dashboard", "Wildfire Risk Map", "Ecosystem Vulnerability", "Post-Fire Assessment", "Recovery Monitoring"],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.markdown("### Filters")
    
    region = st.selectbox(
        "Select Region",
        ["Amazon Rainforest", "Congo Basin", "Southeast Asia", "Boreal Forests"]
    )
    
    date_range = st.date_input(
        "Date Range",
        value=(datetime.now() - timedelta(days=30), datetime.now())
    )
    
    st.markdown("---")
    st.markdown("### Quick Stats")
    st.metric("Monitored Area", "5.2M ha", "+2.3%")
    st.metric("High-Risk Zones", "23", "+5")
    st.metric("Active Fires", "1,247", "+12%")
    st.metric("Recovery Rate", "68%", "+8%")

# Main Dashboard
if page == "Dashboard":
    # Header
    st.markdown("""
    <div style='background: linear-gradient(90deg, #1e3a5f 0%, #0a0e27 100%); padding: 20px; border-radius: 10px; margin-bottom: 20px;'>
        <h1 style='margin: 0; color: #ffffff;'>🌲 ForestGuard AI Dashboard</h1>
        <p style='margin: 5px 0 0 0; color: #88ccff;'>Environmental Intelligence System - Amazon Rainforest</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Top metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Fire Count", "7,800", "Last 59 days")
    with col2:
        st.metric("Fire Risk (Avg)", "67%", "High")
    with col3:
        st.metric("Temperature (Avg)", "28°C", "+2°C")
    with col4:
        st.metric("Precipitation (Avg)", "5.7mm", "-15%")
    
    st.markdown("---")
    
    # First row: Temperature and Fire Activity
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("🌡️ Temperature (Last 30 Days)")
        temp_data = generate_temperature_data()
        fig_temp = go.Figure()
        fig_temp.add_trace(go.Scatter(
            x=temp_data['Date'],
            y=temp_data['Temperature'],
            mode='lines+markers',
            line=dict(color='#e63946', width=3),
            marker=dict(size=8, color='#e63946'),
            fill='tozeroy',
            fillcolor='rgba(230, 57, 70, 0.2)'
        ))
        fig_temp.update_layout(
            paper_bgcolor='#16213e',
            plot_bgcolor='#16213e',
            font=dict(color='#ffffff'),
            xaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
            yaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
            margin=dict(l=50, r=50, t=30, b=50),
            height=300
        )
        st.plotly_chart(fig_temp, use_container_width=True)
    
    with col2:
        st.subheader("🔥 Most Active Days")
        fire_data = generate_fire_activity_data()
        top_days = fire_data.nlargest(10, 'Fire Count')
        fig_active = go.Figure()
        fig_active.add_trace(go.Bar(
            x=top_days['Date'].dt.strftime('%b %d'),
            y=top_days['Fire Count'],
            marker_color='#e63946',
            marker_line_color='#ff6b6b',
            marker_line_width=2
        ))
        fig_active.update_layout(
            paper_bgcolor='#16213e',
            plot_bgcolor='#16213e',
            font=dict(color='#ffffff'),
            xaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
            yaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
            margin=dict(l=50, r=50, t=30, b=50),
            height=300
        )
        st.plotly_chart(fig_active, use_container_width=True)
    
    # Second row: Fire Activity and Gauge Charts
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📊 Fire Activity")
        fig_activity = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Frequency (7-day avg)', 'Daily Fire Count'),
            vertical_spacing=0.15
        )
        
        # Line chart
        fig_activity.add_trace(
            go.Scatter(
                x=fire_data['Date'],
                y=fire_data['Fire Count'],
                mode='lines',
                line=dict(color='#2ec4b6', width=2),
                name='Fire Count'
            ),
            row=1, col=1
        )
        
        # Bar chart by day of week
        days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        day_counts = [np.random.poisson(50) for _ in range(7)]
        fig_activity.add_trace(
            go.Bar(
                x=days,
                y=day_counts,
                marker_color='#e63946',
                name='Daily Count'
            ),
            row=2, col=1
        )
        
        fig_activity.update_layout(
            paper_bgcolor='#16213e',
            plot_bgcolor='#16213e',
            font=dict(color='#ffffff'),
            height=400,
            showlegend=False
        )
        fig_activity.update_xaxes(gridcolor='#1e3a5f')
        fig_activity.update_yaxes(gridcolor='#1e3a5f')
        st.plotly_chart(fig_activity, use_container_width=True)
    
    with col2:
        st.subheader("📈 Key Metrics")
        metric_col1, metric_col2 = st.columns(2)
        
        with metric_col1:
            st.markdown("""
            <div style='text-align: center; padding: 20px; background-color: #16213e; border-radius: 10px; border: 2px solid #1e3a5f;'>
                <div style='font-size: 12px; color: #88ccff;'>Active Fire Count</div>
                <div style='font-size: 36px; color: #e63946; font-weight: bold;'>1.2K</div>
                <div style='font-size: 12px; color: #88ccff;'>Current Month</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div style='text-align: center; padding: 20px; background-color: #16213e; border-radius: 10px; border: 2px solid #1e3a5f; margin-top: 10px;'>
                <div style='font-size: 12px; color: #88ccff;'>Temperature</div>
                <div style='font-size: 36px; color: #ffd166; font-weight: bold;'>23°C</div>
                <div style='font-size: 12px; color: #88ccff;'>Avg / Current Month</div>
            </div>
            """, unsafe_allow_html=True)
        
        with metric_col2:
            st.markdown("""
            <div style='text-align: center; padding: 20px; background-color: #16213e; border-radius: 10px; border: 2px solid #1e3a5f;'>
                <div style='font-size: 12px; color: #88ccff;'>Active Fire Count</div>
                <div style='font-size: 36px; color: #e63946; font-weight: bold;'>7.8K</div>
                <div style='font-size: 12px; color: #88ccff;'>Year-to-Date</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div style='text-align: center; padding: 20px; background-color: #16213e; border-radius: 10px; border: 2px solid #1e3a5f; margin-top: 10px;'>
                <div style='font-size: 12px; color: #88ccff;'>Precipitation</div>
                <div style='font-size: 36px; color: #2ec4b6; font-weight: bold;'>5.7</div>
                <div style='font-size: 12px; color: #88ccff;'>Avg / Current Month</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Third row: Map and confidence
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🗺️ Fire Locations Map")
        # Create map centered on Amazon
        m = folium.Map(
            location=[-3.4653, -62.2159],
            zoom_start=5,
            tiles='CartoDB dark_matter'
        )
        
        # Add fire markers
        for i in range(50):
            lat = -3.4653 + np.random.uniform(-5, 5)
            lon = -62.2159 + np.random.uniform(-10, 10)
            intensity = np.random.uniform(10, 100)
            color = '#e63946' if intensity > 70 else '#ffd166' if intensity > 40 else '#2ec4b6'
            folium.CircleMarker(
                location=[lat, lon],
                radius=intensity/5,
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.7,
                popup=f"Fire Intensity: {intensity:.1f} MW"
            ).add_to(m)
        
        st_folium(m, width='100%', height=400)
        
        st.markdown("""
        <div style='display: flex; gap: 20px; margin-top: 10px;'>
            <div style='display: flex; align-items: center; gap: 5px;'>
                <div style='width: 15px; height: 15px; background-color: #e63946; border-radius: 50%;'></div>
                <span style='color: #ffffff; font-size: 12px;'>High Confidence</span>
            </div>
            <div style='display: flex; align-items: center; gap: 5px;'>
                <div style='width: 15px; height: 15px; background-color: #ffd166; border-radius: 50%;'></div>
                <span style='color: #ffffff; font-size: 12px;'>Medium Confidence</span>
            </div>
            <div style='display: flex; align-items: center; gap: 5px;'>
                <div style='width: 15px; height: 15px; background-color: #2ec4b6; border-radius: 50%;'></div>
                <span style='color: #ffffff; font-size: 12px;'>Low Confidence</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.subheader("🎯 Confidence")
        conf_data = generate_confidence_data()
        fig_conf = go.Figure(data=[go.Pie(
            labels=conf_data['Confidence Level'],
            values=conf_data['Count'],
            hole=0.6,
            marker=dict(colors=['#e63946', '#ffd166', '#2ec4b6']),
            textinfo='label+percent',
            textfont=dict(color='#ffffff', size=12)
        )])
        fig_conf.update_layout(
            paper_bgcolor='#16213e',
            plot_bgcolor='#16213e',
            font=dict(color='#ffffff'),
            margin=dict(l=20, r=20, t=30, b=20),
            height=250,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.1,
                xanchor="center",
                x=0.5,
                font=dict(color='#ffffff')
            )
        )
        fig_conf.add_annotation(
            text='7.8K',
            x=0.5, y=0.5,
            font=dict(size=30, color='#ffffff', family='Arial'),
            showarrow=False
        )
        st.plotly_chart(fig_conf, use_container_width=True)
        
        st.markdown("---")
        st.subheader("🌳 Land Cover")
        land_data = generate_land_cover_data()
        fig_land = go.Figure(data=[go.Pie(
            labels=land_data['Land Cover'],
            values=land_data['Area (ha)'],
            marker=dict(colors=['#2ec4b6', '#ffd166', '#e63946', '#ff6b6b', '#4cc9f0']),
            textinfo='label+percent',
            textfont=dict(color='#ffffff', size=11)
        )])
        fig_land.update_layout(
            paper_bgcolor='#16213e',
            plot_bgcolor='#16213e',
            font=dict(color='#ffffff'),
            margin=dict(l=20, r=20, t=30, b=20),
            height=250,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.1,
                xanchor="center",
                x=0.5,
                font=dict(color='#ffffff', size=10)
            )
        )
        st.plotly_chart(fig_land, use_container_width=True)
    
    st.markdown("---")
    
    # Fourth row: Forest Cover Loss and Data Table
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📉 Forest Cover Loss")
        loss_data = generate_forest_cover_loss()
        fig_loss = go.Figure()
        fig_loss.add_trace(go.Bar(
            x=loss_data['Year'],
            y=loss_data['Forest Cover Loss (ha)'],
            marker_color='#e63946',
            marker_line_color='#ff6b6b',
            marker_line_width=1
        ))
        fig_loss.update_layout(
            paper_bgcolor='#16213e',
            plot_bgcolor='#16213e',
            font=dict(color='#ffffff'),
            xaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
            yaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
            margin=dict(l=50, r=50, t=30, b=50),
            height=300
        )
        st.plotly_chart(fig_loss, use_container_width=True)
        
        st.markdown("---")
        st.subheader("📋 Highest Activity (10km MGRS)")
        mgrs_data = generate_fire_data_table().nlargest(5, 'Fire Radiative Power (MW)')
        st.dataframe(
            mgrs_data[['Military Grid Reference', 'Fire Radiative Power (MW)']],
            use_container_width=True,
            hide_index=True
        )
    
    with col2:
        st.subheader("📊 Detailed Fire Data")
        table_data = generate_fire_data_table()
        st.dataframe(
            table_data,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Fire Radiative Power (MW)": st.column_config.NumberColumn("FRP (MW)", format="%.2f"),
                "Forest Carbon Flux (Mg/CO2e)": st.column_config.NumberColumn("Carbon Flux", format="%.2f"),
                "Temperature (°C)": st.column_config.NumberColumn("Temp (°C)", format="%.1f"),
                "Wind Speed (km/h)": st.column_config.NumberColumn("Wind (km/h)", format="%.1f"),
                "Precipitation (mm)": st.column_config.NumberColumn("Precip (mm)", format="%.1f")
            }
        )
    
    st.markdown("---")
    
    # Info boxes
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("""
        <div class='info-box'>
            <h4 style='margin-top: 0; color: #e63946;'>⚠️ Critical Alert</h4>
            <p style='color: #ffffff; margin: 0;'>Fires in the Amazon are often illegal and mostly human-induced, primarily for deforestation, land clearing, and agricultural expansion. The current spike in fire activity correlates with increased deforestation rates in the region.</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class='info-box-green'>
            <h4 style='margin-top: 0; color: #2ec4b6;'>🌿 Natural Context</h4>
            <p style='color: #ffffff; margin: 0;'>There are some rare natural forest fires in the Amazon, typically occurring during extreme drought conditions. However, the majority of current fires are anthropogenic in origin and preventable with proper enforcement.</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #88ccff; font-size: 12px;'>
        © 2024 ForestGuard AI. All rights reserved. | Powered by AI & Satellite Imagery
    </div>
    """, unsafe_allow_html=True)

elif page == "Wildfire Risk Map":
    st.header("🔥 Wildfire Risk Map")
    st.markdown("Interactive map showing regions with low, medium, and high wildfire susceptibility.")
    
    # Placeholder for risk map
    m = folium.Map(
        location=[-3.4653, -62.2159],
        zoom_start=4,
        tiles='CartoDB dark_matter'
    )
    
    # Add risk zones
    risk_zones = [
        {"coords": [[-5, -65], [-5, -60], [-2, -60], [-2, -65]], "risk": "High", "color": "#e63946"},
        {"coords": [[-7, -63], [-7, -58], [-4, -58], [-4, -63]], "risk": "Medium", "color": "#ffd166"},
        {"coords": [[-3, -70], [-3, -65], [0, -65], [0, -70]], "risk": "Low", "color": "#2ec4b6"}
    ]
    
    for zone in risk_zones:
        folium.Polygon(
            locations=zone["coords"],
            color=zone["color"],
            fill=True,
            fillColor=zone["color"],
            fillOpacity=0.4,
            popup=f"Risk Level: {zone['risk']}"
        ).add_to(m)
    
    st_folium(m, width='100%', height=500)

elif page == "Ecosystem Vulnerability":
    st.header("🌿 Ecosystem Vulnerability Map")
    st.markdown("Environmentally sensitive regions based on vegetation health, forest cover, moisture levels, and deforestation indicators.")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Vegetation Health", "72%", "-3%")
    with col2:
        st.metric("Forest Cover", "68%", "-5%")
    with col3:
        st.metric("Moisture Level", "45%", "-12%")
    
    st.markdown("### Vulnerability Factors")
    factors = pd.DataFrame({
        'Factor': ['Vegetation Health', 'Forest Cover', 'Moisture Levels', 'Deforestation Rate', 'Human Activity'],
        'Score': [72, 68, 45, 85, 78],
        'Trend': ['↓', '↓', '↓', '↑', '↑']
    })
    st.dataframe(factors, use_container_width=True, hide_index=True)

elif page == "Post-Fire Assessment":
    st.header("🔥 Post-Fire Damage Assessment")
    st.markdown("Fire-affected areas, estimated vegetation loss, and burn severity using satellite imagery.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Affected Area", "1.2M ha", "+15%")
        st.metric("Vegetation Loss", "340K ha", "+8%")
    with col2:
        st.metric("Burn Severity", "High", "Critical")
        st.metric("Carbon Emissions", "45.2 Mt CO2e", "+22%")
    
    st.markdown("### Burn Severity Distribution")
    severity_data = pd.DataFrame({
        'Severity': ['Low', 'Moderate', 'High', 'Critical'],
        'Area (ha)': [450000, 520000, 180000, 50000]
    })
    fig_severity = go.Figure(data=[go.Bar(
        x=severity_data['Severity'],
        y=severity_data['Area (ha)'],
        marker_color=['#2ec4b6', '#ffd166', '#e63946', '#ff0000']
    )])
    fig_severity.update_layout(
        paper_bgcolor='#16213e',
        plot_bgcolor='#16213e',
        font=dict(color='#ffffff'),
        xaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
        yaxis=dict(showgrid=True, gridcolor='#1e3a5f')
    )
    st.plotly_chart(fig_severity, use_container_width=True)

elif page == "Recovery Monitoring":
    st.header("🌱 Forest Recovery Monitoring")
    st.markdown("Historical and predicted vegetation trends showing how vegetation changes over time after a wildfire.")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Recovery Rate", "68%", "+8%")
    with col2:
        st.metric("Estimated Recovery Time", "18 months", "-2 months")
    with col3:
        st.metric("Resilience Score", "7.2/10", "+0.3")
    
    st.markdown("### Vegetation Recovery Trend")
    dates = pd.date_range(start='2021-01-01', end='2024-12-31', freq='M')
    ndvi = 0.3 + 0.4 * (1 - np.exp(-np.arange(len(dates))/24)) + np.random.normal(0, 0.05, len(dates))
    ndvi = np.clip(ndvi, 0, 1)
    
    recovery_data = pd.DataFrame({'Date': dates, 'NDVI': ndvi})
    fig_recovery = go.Figure()
    fig_recovery.add_trace(go.Scatter(
        x=recovery_data['Date'],
        y=recovery_data['NDVI'],
        mode='lines+markers',
        line=dict(color='#2ec4b6', width=3),
        fill='tozeroy',
        fillcolor='rgba(46, 196, 182, 0.2)'
    ))
    fig_recovery.update_layout(
        paper_bgcolor='#16213e',
        plot_bgcolor='#16213e',
        font=dict(color='#ffffff'),
        xaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
        yaxis=dict(showgrid=True, gridcolor='#1e3a5f', title='NDVI Index'),
        title='Vegetation Health Index Over Time'
    )
    st.plotly_chart(fig_recovery, use_container_width=True)
    
    st.markdown("### Forest Resilience Assessment")
    st.markdown("""
    <div class='info-box-green'>
        <h4 style='margin-top: 0; color: #2ec4b6;'>📊 Resilience Analysis</h4>
        <p style='color: #ffffff; margin: 0;'>Based on current recovery patterns, the forest shows moderate resilience. Expected full recovery within 18-24 months assuming no additional disturbances. Continuous monitoring recommended.</p>
    </div>
    """, unsafe_allow_html=True)
