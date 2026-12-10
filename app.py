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
import os
from dotenv import load_dotenv
import requests
from pathlib import Path

# Load environment variables
load_dotenv()

# NASA FIRMS API Configuration
NASA_FIRMS_API_KEY = os.getenv('NASA_FIRMS_MAP_KEY')

# Data file paths
DATA_DIR = Path("data")
HISTORICAL_CSV = Path("fire_archive_J1V-C2_861643.csv")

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

# NASA FIRMS API Integration Functions
def load_historical_data(csv_path, max_rows=100000):
    """
    Load historical fire data from CSV file with chunking for large files.
    Args:
        csv_path: Path to the CSV file
        max_rows: Maximum number of rows to load (for performance)
    Returns:
        DataFrame with fire data or None if file not found
    """
    try:
        if not csv_path.exists():
            st.warning(f"Historical data file not found: {csv_path}")
            return None

        # Read CSV in chunks to handle large file efficiently
        chunks = []
        rows_read = 0

        for chunk in pd.read_csv(csv_path, chunksize=50000):
            chunks.append(chunk)
            rows_read += len(chunk)

            if rows_read >= max_rows:
                st.info(f"Loaded {max_rows:,} rows from historical data (file has more data)")
                break

        if chunks:
            df = pd.concat(chunks, ignore_index=True)

            # Convert date column to datetime
            if 'acq_date' in df.columns:
                df['acq_date'] = pd.to_datetime(df['acq_date'])

            # Filter for recent data (last 30 days) for better performance
            if 'acq_date' in df.columns:
                recent_date = datetime.now() - timedelta(days=30)
                df_recent = df[df['acq_date'] >= recent_date]

                if len(df_recent) > 0:
                    st.success(f"Loaded {len(df_recent):,} recent fire detections (last 30 days)")
                    return df_recent
                else:
                    st.info("No recent data found, using latest available data")
                    return df.tail(max_rows)

            return df

    except Exception as e:
        st.warning(f"Error loading historical data: {str(e)}")
        return None

def fetch_firms_data(days=7, region='world'):
    """
    Fetch fire data from NASA FIRMS API.
    Args:
        days: Number of days of data to fetch (default: 7)
        region: Region code or 'world' for global data
    Returns:
        DataFrame with fire detection data or None if API fails
    """
    if not NASA_FIRMS_API_KEY:
        st.warning("NASA FIRMS API key not found. Using mock data.")
        return None

    try:
        # NASA FIRMS API endpoint for VIIRS NOAA-20 (most recent data)
        # Using the CSV data download API
        base_url = "https://firms.modaps.eosdis.nasa.gov/api/country/csv"
        country_id = "all" if region == 'world' else get_country_id(region)

        url = f"{base_url}/{NASA_FIRMS_API_KEY}/{country_id}/{days}"

        response = requests.get(url, timeout=30)

        if response.status_code == 200:
            # Parse CSV response
            from io import StringIO
            df = pd.read_csv(StringIO(response.text))

            # Standardize column names
            if 'latitude' in df.columns and 'longitude' in df.columns:
                df = df.rename(columns={
                    'latitude': 'latitude',
                    'longitude': 'longitude',
                    'brightness': 'brightness',
                    'confidence': 'confidence',
                    'satellite': 'satellite',
                    'instrument': 'instrument',
                    'acq_date': 'acq_date',
                    'acq_time': 'acq_time',
                    'frp': 'frp'
                })

            return df
        else:
            st.warning(f"API request failed with status {response.status_code}. Using mock data.")
            return None

    except Exception as e:
        st.warning(f"Error fetching NASA FIRMS data: {str(e)}. Using mock data.")
        return None

def get_country_id(region_name):
    """
    Map region names to NASA FIRMS country codes.
    """
    country_map = {
        'world': 'all',
        'brazil': 'BRA',
        'indonesia': 'IDN',
        'australia': 'AUS',
        'usa': 'USA',
        'canada': 'CAN',
        'congo': 'COD',
        'peru': 'PER',
        'colombia': 'COL'
    }
    return country_map.get(region_name.lower(), 'all')

def process_historical_data_to_dashboard_format(df):
    """
    Process historical CSV data into dashboard format.
    """
    if df is None or df.empty:
        return None

    try:
        # Process fire activity data (group by date)
        if 'acq_date' in df.columns:
            fire_activity = df.groupby(df['acq_date'].dt.date).size().reset_index(name='Fire Count')
            fire_activity.columns = ['Date', 'Fire Count']
            fire_activity['Date'] = pd.to_datetime(fire_activity['Date'])
        else:
            fire_activity = None

        # Process confidence data
        if 'confidence' in df.columns:
            confidence_map = {'l': 'Low', 'n': 'Medium', 'h': 'High'}
            df['confidence_level'] = df['confidence'].map(confidence_map).fillna('Medium')
            confidence_data = df['confidence_level'].value_counts().reset_index()
            confidence_data.columns = ['Confidence Level', 'Count']
        else:
            confidence_data = None

        # Prepare fire locations for map
        fire_locations = df[['latitude', 'longitude', 'frp', 'confidence']].copy() if all(col in df.columns for col in ['latitude', 'longitude', 'frp', 'confidence']) else None

        return {
            'fire_activity': fire_activity,
            'confidence': confidence_data,
            'fire_locations': fire_locations,
            'total_fires': len(df),
            'avg_frp': df['frp'].mean() if 'frp' in df.columns else 0,
            'data_source': 'Historical CSV'
        }

    except Exception as e:
        st.warning(f"Error processing historical data: {str(e)}")
        return None

def process_api_data_to_dashboard_format(df):
    """
    Process NASA FIRMS API data into the format expected by the dashboard.
    """
    if df is None or df.empty:
        return None

    try:
        # Convert date column to datetime
        if 'acq_date' in df.columns:
            df['acq_date'] = pd.to_datetime(df['acq_date'])

        # Process fire activity data (group by date)
        if 'acq_date' in df.columns:
            fire_activity = df.groupby(df['acq_date'].dt.date).size().reset_index(name='Fire Count')
            fire_activity.columns = ['Date', 'Fire Count']
            fire_activity['Date'] = pd.to_datetime(fire_activity['Date'])
        else:
            fire_activity = None

        # Process confidence data
        if 'confidence' in df.columns:
            confidence_map = {'l': 'Low', 'n': 'Medium', 'h': 'High'}
            df['confidence_level'] = df['confidence'].map(confidence_map).fillna('Medium')
            confidence_data = df['confidence_level'].value_counts().reset_index()
            confidence_data.columns = ['Confidence Level', 'Count']
        else:
            confidence_data = None

        # Prepare fire locations for map
        fire_locations = df[['latitude', 'longitude', 'frp', 'confidence']].copy() if all(col in df.columns for col in ['latitude', 'longitude', 'frp', 'confidence']) else None

        return {
            'fire_activity': fire_activity,
            'confidence': confidence_data,
            'fire_locations': fire_locations,
            'total_fires': len(df),
            'avg_frp': df['frp'].mean() if 'frp' in df.columns else 0,
            'data_source': 'Real-time API'
        }

    except Exception as e:
        st.warning(f"Error processing API data: {str(e)}")
        return None

# Mock data generation functions (fallback when API fails)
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
        ["Dashboard", "Wildfire Risk Map", "Ecosystem Vulnerability", "Post-Fire Assessment", "Recovery Monitoring", "AI Fire Risk Predictor"],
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
    <div style='background: linear-gradient(rgba(0,0,0,0.7), rgba(0,0,0,0.7)), url("https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=1200"); background-size: cover; background-position: center; padding: 25px; border-radius: 10px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.4);'>
        <h1 style='margin: 0; color: #ffffff; text-shadow: 3px 3px 6px rgba(0,0,0,0.8), 0 0 20px rgba(0,0,0,0.6); font-weight: bold; font-size: 36px;'>🌲 ForestGuard AI Dashboard</h1>
        <p style='margin: 8px 0 0 0; color: #ffffff; text-shadow: 2px 2px 4px rgba(0,0,0,0.8); font-weight: 600; font-size: 16px;'>Environmental Intelligence System</p>
    </div>
    """, unsafe_allow_html=True)

    # Data source selection
    data_source = st.selectbox(
        "Data Source",
        ["Real-time API", "Historical CSV", "Mock Data"],
        index=0,
        help="Choose data source: Real-time API for latest fires, Historical CSV for past data, Mock Data for demo"
    )

    if data_source == "Real-time API":
        with st.spinner("Fetching real-time fire data from NASA satellites..."):
            firms_data = fetch_firms_data(days=7, region='world')
            processed_data = process_api_data_to_dashboard_format(firms_data)

            if processed_data:
                st.success(f"✅ Connected to NASA FIRMS - {processed_data.get('data_source', 'Real-time')} data loaded!")
                fire_data_real = processed_data.get('fire_activity')
                conf_data_real = processed_data.get('confidence')
                fire_locations_real = processed_data.get('fire_locations')
                total_fires_real = processed_data.get('total_fires', 0)
                avg_frp_real = processed_data.get('avg_frp', 0)
            else:
                st.warning("⚠️ API unavailable - falling back to historical data")
                # Try historical data as fallback
                historical_df = load_historical_data(HISTORICAL_CSV)
                processed_data = process_historical_data_to_dashboard_format(historical_df)

                if processed_data:
                    st.success(f"✅ Loaded {processed_data.get('data_source', 'Historical')} data!")
                    fire_data_real = processed_data.get('fire_activity')
                    conf_data_real = processed_data.get('confidence')
                    fire_locations_real = processed_data.get('fire_locations')
                    total_fires_real = processed_data.get('total_fires', 0)
                    avg_frp_real = processed_data.get('avg_frp', 0)
                else:
                    st.warning("⚠️ Using mock data - no real data available")
                    fire_data_real = None
                    conf_data_real = None
                    fire_locations_real = None
                    total_fires_real = 0
                    avg_frp_real = 0
    elif data_source == "Historical CSV":
        with st.spinner("Loading historical fire data from CSV..."):
            historical_df = load_historical_data(HISTORICAL_CSV)
            processed_data = process_historical_data_to_dashboard_format(historical_df)

            if processed_data:
                st.success(f"✅ Loaded {processed_data.get('data_source', 'Historical')} data!")
                fire_data_real = processed_data.get('fire_activity')
                conf_data_real = processed_data.get('confidence')
                fire_locations_real = processed_data.get('fire_locations')
                total_fires_real = processed_data.get('total_fires', 0)
                avg_frp_real = processed_data.get('avg_frp', 0)
            else:
                st.warning("⚠️ Historical data unavailable - using mock data")
                fire_data_real = None
                conf_data_real = None
                fire_locations_real = None
                total_fires_real = 0
                avg_frp_real = 0
    else:  # Mock Data
        fire_data_real = None
        conf_data_real = None
        fire_locations_real = None
        total_fires_real = 0
        avg_frp_real = 0
    
    # Top metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if total_fires_real > 0:
            data_label = "Real-time" if data_source == "Real-time API" else "Historical" if data_source == "Historical CSV" else "Mock"
            st.metric("Total Fire Count", f"{total_fires_real:,}", f"{data_label} data")
        else:
            st.metric("Total Fire Count", "7,800", "Last 59 days (Mock)")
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
        # Use real data if available, otherwise mock data
        if fire_data_real is not None and not fire_data_real.empty:
            fire_data = fire_data_real
        else:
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

        # Add fire markers - use real data if available
        if fire_locations_real is not None and not fire_locations_real.empty:
            # Use real fire locations from NASA FIRMS
            for idx, row in fire_locations_real.iterrows():
                lat = row['latitude']
                lon = row['longitude']
                frp = row['frp'] if 'frp' in row else 50
                confidence = row['confidence'] if 'confidence' in row else 'n'

                # Color based on confidence
                if confidence == 'h':
                    color = '#e63946'  # High confidence - red
                elif confidence == 'n':
                    color = '#ffd166'  # Medium confidence - yellow
                else:
                    color = '#2ec4b6'  # Low confidence - cyan

                folium.CircleMarker(
                    location=[lat, lon],
                    radius=max(5, min(20, frp/5)),  # Scale radius by FRP
                    color=color,
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.7,
                    popup=f"Fire Intensity: {frp:.1f} MW<br>Confidence: {confidence}"
                ).add_to(m)
        else:
            # Fallback to mock data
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
        # Use real confidence data if available
        if conf_data_real is not None and not conf_data_real.empty:
            conf_data = conf_data_real
            total_count = conf_data['Count'].sum()
            center_text = f"{total_count:,}"
        else:
            conf_data = generate_confidence_data()
            center_text = '7.8K'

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
            text=center_text,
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

elif page == "AI Fire Risk Predictor":
    st.markdown("""
    <div style='background: linear-gradient(90deg, #b71c1c 0%, #8d2a2a 50%, #6d1a1a 100%); padding: 15px; border-radius: 10px; margin-bottom: 20px;'>
        <p style='color: #ffffff; margin: 0; font-size: 14px;'>Enter current environmental conditions to predict fire risk for your region.</p>
    </div>
    """, unsafe_allow_html=True)

    # Input form
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("🌡️ Weather Conditions")
        temperature = st.number_input("Temperature (°C)", min_value=0, max_value=50, value=28, step=1, help="Current temperature")
        humidity = st.number_input("Humidity (%)", min_value=0, max_value=100, value=45, step=1, help="Relative humidity")
        wind_speed = st.number_input("Wind Speed (km/h)", min_value=0, max_value=100, value=15, step=1, help="Current wind speed")
        precipitation = st.number_input("Precipitation (mm)", min_value=0, max_value=100, value=5, step=1, help="Recent rainfall in mm")

    with col2:
        st.subheader("🌿 Environmental Factors")
        vegetation_index = st.number_input("Vegetation Index (NDVI)", min_value=0.0, max_value=1.0, value=0.65, step=0.01, help="Vegetation health (0=dry, 1=healthy)")
        forest_cover = st.number_input("Forest Cover (%)", min_value=0, max_value=100, value=70, step=1, help="Percentage of forest cover")
        days_since_rain = st.number_input("Days Since Last Rain", min_value=0, max_value=60, value=10, step=1, help="Drought indicator")
        season = st.selectbox("Season", ["Dry", "Wet", "Transition"], help="Current season")

    st.markdown("---")

    # Centered buttons
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        col_btn1, col_btn2 = st.columns([1, 1])

        with col_btn1:
            if st.button("📥 Load Sample Data", use_container_width=True):
                # Generate random sample data with wider ranges for better variety
                # This will produce all risk levels: LOW, MEDIUM, HIGH, CRITICAL
                st.session_state.temperature = np.random.randint(10, 45)
                st.session_state.humidity = np.random.randint(10, 95)
                st.session_state.wind_speed = np.random.randint(0, 80)
                st.session_state.precipitation = np.random.randint(0, 50)
                st.session_state.vegetation_index = round(np.random.uniform(0.1, 0.9), 2)
                st.session_state.forest_cover = np.random.randint(20, 95)
                st.session_state.days_since_rain = np.random.randint(0, 60)
                st.session_state.season = np.random.choice(["Dry", "Wet", "Transition"])

        with col_btn2:
            predict_button = st.button("🔥 Predict Fire Risk", type="primary", use_container_width=True)

    # Update values from session state if loaded
    if 'temperature' in st.session_state:
        temperature = st.session_state.temperature
        humidity = st.session_state.humidity
        wind_speed = st.session_state.wind_speed
        precipitation = st.session_state.precipitation
        vegetation_index = st.session_state.vegetation_index
        forest_cover = st.session_state.forest_cover
        days_since_rain = st.session_state.days_since_rain
        season = st.session_state.season

    # Only show prediction when button is clicked
    if predict_button:
        with st.spinner("Analyzing environmental conditions..."):
            # Rule-based prediction algorithm - rebalanced for better distribution
            risk_score = 0

            # Temperature factor (higher temp = higher risk) - max 15 points
            if temperature > 40:
                risk_score += 15
            elif temperature > 35:
                risk_score += 12
            elif temperature > 30:
                risk_score += 9
            elif temperature > 25:
                risk_score += 6
            elif temperature > 20:
                risk_score += 3
            else:
                risk_score += 0

            # Humidity factor (lower humidity = higher risk) - max 15 points
            if humidity < 20:
                risk_score += 15
            elif humidity < 30:
                risk_score += 12
            elif humidity < 40:
                risk_score += 9
            elif humidity < 50:
                risk_score += 6
            elif humidity < 60:
                risk_score += 3
            else:
                risk_score += 0

            # Wind speed factor (higher wind = higher risk) - max 12 points
            if wind_speed > 60:
                risk_score += 12
            elif wind_speed > 45:
                risk_score += 9
            elif wind_speed > 30:
                risk_score += 6
            elif wind_speed > 15:
                risk_score += 3
            else:
                risk_score += 0

            # Precipitation factor (less rain = higher risk) - max 12 points
            if precipitation == 0:
                risk_score += 12
            elif precipitation < 5:
                risk_score += 9
            elif precipitation < 10:
                risk_score += 6
            elif precipitation < 20:
                risk_score += 3
            else:
                risk_score += 0

            # Vegetation index factor (dry vegetation = higher risk) - max 12 points
            if vegetation_index < 0.2:
                risk_score += 12
            elif vegetation_index < 0.3:
                risk_score += 9
            elif vegetation_index < 0.4:
                risk_score += 6
            elif vegetation_index < 0.5:
                risk_score += 3
            else:
                risk_score += 0

            # Days since rain factor (longer drought = higher risk) - max 12 points
            if days_since_rain > 45:
                risk_score += 12
            elif days_since_rain > 30:
                risk_score += 9
            elif days_since_rain > 15:
                risk_score += 6
            elif days_since_rain > 7:
                risk_score += 3
            else:
                risk_score += 0

            # Season factor - max 10 points
            if season == "Dry":
                risk_score += 10
            elif season == "Transition":
                risk_score += 5
            else:
                risk_score += 0

            # Forest cover factor (less cover = higher risk) - max 12 points
            if forest_cover < 30:
                risk_score += 12
            elif forest_cover < 50:
                risk_score += 9
            elif forest_cover < 70:
                risk_score += 6
            elif forest_cover < 85:
                risk_score += 3
            else:
                risk_score += 0

            # Normalize score to 0-100 (max possible is 100 points)
            risk_score = min(100, risk_score)

            # Determine risk level
            if risk_score >= 75:
                risk_level = "CRITICAL"
                risk_color = "#c1121f"
                recommendation = "⚠️ IMMEDIATE ACTION REQUIRED: Implement fire prevention measures, deploy monitoring teams, prepare emergency response."
            elif risk_score >= 50:
                risk_level = "HIGH"
                risk_color = "#e63946"
                recommendation = "🔴 HIGH ALERT: Increase monitoring frequency, clear vegetation around critical areas, prepare fire suppression equipment."
            elif risk_score >= 25:
                risk_level = "MEDIUM"
                risk_color = "#ffd166"
                recommendation = "🟡 MODERATE RISK: Regular monitoring recommended, maintain fire breaks, ensure emergency equipment is ready."
            else:
                risk_level = "LOW"
                risk_color = "#2ec4b6"
                recommendation = "🟢 LOW RISK: Continue normal monitoring, maintain preventive measures, stay updated on weather changes."

            # Display results
            st.markdown("### 🔥 Fire Risk Prediction Results")

            # Risk gauge
            col1, col2, col3 = st.columns([1, 2, 1])

            with col2:
                st.markdown(f"""
                <div style='text-align: center; padding: 30px; background-color: #16213e; border-radius: 15px; border: 3px solid {risk_color}; box-shadow: 0 4px 15px rgba(0,0,0,0.3);'>
                    <div style='font-size: 16px; color: #88ccff; margin-bottom: 10px;'>Fire Risk Level</div>
                    <div style='font-size: 48px; color: {risk_color}; font-weight: bold; margin-bottom: 10px;'>{risk_level}</div>
                    <div style='font-size: 36px; color: #ffffff; font-weight: bold;'>{risk_score}%</div>
                    <div style='font-size: 14px; color: #88ccff; margin-top: 10px;'>Risk Score</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # Recommendation box
            st.markdown(f"""
            <div style='background-color: #16213e; border-left: 5px solid {risk_color}; padding: 20px; border-radius: 10px; margin: 20px 0;'>
                <h4 style='margin-top: 0; color: {risk_color};'>💡 Recommendation</h4>
                <p style='color: #ffffff; margin: 0; font-size: 16px;'>{recommendation}</p>
            </div>
            """, unsafe_allow_html=True)

            # Factor breakdown
            st.markdown("### 📊 Risk Factor Breakdown")

            factors = [
                ("Temperature", temperature, "°C", temperature/50*100),
                ("Humidity", humidity, "%", (100-humidity)/100*100),
                ("Wind Speed", wind_speed, "km/h", wind_speed/100*100),
                ("Vegetation Index", vegetation_index, "", (1-vegetation_index)*100),
                ("Days Since Rain", days_since_rain, "days", days_since_rain/60*100)
            ]

            factor_df = pd.DataFrame(factors, columns=["Factor", "Value", "Unit", "Contribution"])

            # Themed color palette for each factor
            factor_colors = {
                "Temperature": "#e63946",      # Red - high heat danger
                "Humidity": "#457b9d",         # Blue - moisture related
                "Wind Speed": "#f4a261",       # Orange - wind danger
                "Vegetation Index": "#2a9d8f", # Teal - vegetation health
                "Days Since Rain": "#9b5de5"   # Purple - drought indicator
            }

            colors = [factor_colors[factor] for factor in factor_df['Factor']]

            # Create two columns for bar chart and pie chart
            col1, col2 = st.columns([1, 1])

            with col1:
                # Bar chart
                fig_factors = go.Figure(data=[go.Bar(
                    x=factor_df['Factor'],
                    y=factor_df['Contribution'],
                    marker_color=colors,
                    text=[f"{v:.1f}{u}" for v, u in zip(factor_df['Value'], factor_df['Unit'])],
                    textposition='outside'
                )])

                fig_factors.update_layout(
                    paper_bgcolor='#16213e',
                    plot_bgcolor='#16213e',
                    font=dict(color='#ffffff'),
                    xaxis=dict(showgrid=True, gridcolor='#1e3a5f'),
                    yaxis=dict(showgrid=True, gridcolor='#1e3a5f', title='Risk Contribution (%)'),
                    height=400,
                    title='Individual Factor Contributions to Fire Risk'
                )

                st.plotly_chart(fig_factors, use_container_width=True)

            with col2:
                # Pie chart
                fig_pie = go.Figure(data=[go.Pie(
                    labels=factor_df['Factor'],
                    values=factor_df['Contribution'],
                    marker=dict(colors=colors),
                    textinfo='label+percent',
                    textposition='inside',
                    hole=0.3
                )])

                fig_pie.update_layout(
                    paper_bgcolor='#16213e',
                    font=dict(color='#ffffff'),
                    height=400,
                    title='Risk Distribution',
                    showlegend=True
                )

                st.plotly_chart(fig_pie, use_container_width=True)

            st.info("ℹ️ This prediction is based on a rule-based algorithm using environmental factors. For more accurate predictions, machine learning models can be trained with historical fire data.")
