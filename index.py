import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go

# --- KAMUS BAHASA ---
LANGUAGES = {
    "English 🇬🇧": {
        "page_title": "DeFi Health Dashboard",
        "title": "📈 Real-Time DeFi Protocol Health Dashboard",
        "description": "This dashboard monitors key metrics from **Uniswap V3** and detects anomalies (unusual activity) in its Total Value Locked (TVL).",
        "header_kpi": "Key Performance Indicators (KPIs)",
        "kpi_tvl_label": "Total Value Locked (TVL)",
        "kpi_volume_label": "Volume (24h)",
        "unit": "Billion",
        "header_anomaly": "TVL Anomaly Analysis (Last 90 Days)",
        "chart_title": "Anomaly Detection in Uniswap V3 TVL",
        "chart_yaxis": "TVL (USD)",
        # --- PERUBAHAN 1: Tambahkan Teks Legenda di Sini ---
        "legend_upper": "Upper Band",
        "legend_lower": "Lower Band",
        "legend_tvl": "TVL (USD)",
        "legend_anomaly": "Anomaly",
        # ------------------------------------------------
        "error_message": "Failed to load data or create dashboard: "
    },
    "Indonesia 🇮🇩": {
        "page_title": "Dashboard Kesehatan DeFi",
        "title": "📈 Dashboard Kesehatan Protokol DeFi Real-Time",
        "description": "Dashboard ini memonitor metrik kunci dari **Uniswap V3** dan mendeteksi anomali (aktivitas tidak wajar) pada Total Value Locked (TVL).",
        "header_kpi": "Indikator Kinerja Utama (KPI)",
        "kpi_tvl_label": "Total Aset Terkunci (TVL)",
        "kpi_volume_label": "Volume (24j)",
        "unit": "Miliar",
        "header_anomaly": "Analisis Anomali TVL (90 Hari Terakhir)",
        "chart_title": "Deteksi Anomali pada TVL Uniswap V3",
        "chart_yaxis": "TVL (USD)",
        # --- PERUBAHAN 1: Tambahkan Teks Legenda di Sini ---
        "legend_upper": "Batas Atas",
        "legend_lower": "Batas Bawah",
        "legend_tvl": "TVL (USD)",
        "legend_anomaly": "Anomali",
        # ------------------------------------------------
        "error_message": "Gagal memuat data atau membuat dashboard: "
    }
}

# --- Sidebar dan Pilihan Bahasa ---
st.sidebar.header("Settings")
selected_lang_key = st.sidebar.radio(
    'Language / Bahasa',
    options=LANGUAGES.keys()
)
lang_texts = LANGUAGES[selected_lang_key]

# --- Konfigurasi Halaman ---
st.set_page_config(
    page_title=lang_texts["page_title"],
    page_icon="📈",
    layout="wide"
)

# --- Tampilan Aplikasi Utama ---
st.title(lang_texts["title"])
st.markdown(lang_texts["description"])

# --- FUNGSI UNTUK MENGAMBIL DAN MENGOLAH DATA ---
@st.cache_data(ttl=600)
def fetch_data():
    api_key = "0b97aa23bc3038d8cfe7ed0b63c145b6"
    subgraph_id = "5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV"
    api_url = f"https://gateway.thegraph.com/api/{api_key}/subgraphs/id/{subgraph_id}"
    
    graphql_query = """
    {
      uniswapDayDatas(first: 90, orderBy: date, orderDirection: desc) {
        date
        tvlUSD
        volumeUSD
      }
    }
    """
    
    response = requests.post(api_url, json={'query': graphql_query})
    data = response.json()['data']['uniswapDayDatas']
    df = pd.DataFrame(data)
    
    df['tvlUSD'] = pd.to_numeric(df['tvlUSD'])
    df['volumeUSD'] = pd.to_numeric(df['volumeUSD'])
    df['date'] = pd.to_datetime(df['date'], unit='s')
    df = df.sort_values(by='date').set_index('date')
    
    return df

# --- EKSEKUSI DAN TAMPILAN DASHBOARD ---
try:
    df = fetch_data()

    metric_to_analyze = 'tvlUSD'
    df['rolling_mean'] = df[metric_to_analyze].rolling(window=21).mean()
    df['rolling_std'] = df[metric_to_analyze].rolling(window=21).std()
    df['upper_band'] = df['rolling_mean'] + (df['rolling_std'] * 2)
    df['lower_band'] = df['rolling_mean'] - (df['rolling_std'] * 2)
    df['is_anomaly'] = (df[metric_to_analyze] > df['upper_band']) | (df[metric_to_analyze] < df['lower_band'])
    anomalies = df[df['is_anomaly']]

    st.header(lang_texts["header_kpi"])
    latest_data = df.iloc[-1]
    col1, col2 = st.columns(2)
    col1.metric(lang_texts["kpi_tvl_label"], f"${latest_data['tvlUSD']/1e9:.2f} {lang_texts['unit']}")
    col2.metric(lang_texts["kpi_volume_label"], f"${latest_data['volumeUSD']/1e9:.2f} {lang_texts['unit']}")

    st.header(lang_texts["header_anomaly"])
    fig = go.Figure()
    
    # --- PERUBAHAN 2: Gunakan Teks dari Kamus untuk Nama Legenda ---
    fig.add_trace(go.Scatter(x=df.index, y=df['upper_band'], mode='lines', line_color='rgba(211,211,211,0.5)', name=lang_texts["legend_upper"]))
    fig.add_trace(go.Scatter(x=df.index, y=df['lower_band'], mode='lines', line_color='rgba(211,211,211,0.5)', fill='tonexty', name=lang_texts["legend_lower"]))
    fig.add_trace(go.Scatter(x=df.index, y=df[metric_to_analyze], mode='lines', line_color='blue', name=lang_texts["legend_tvl"]))
    fig.add_trace(go.Scatter(x=anomalies.index, y=anomalies[metric_to_analyze], mode='markers', marker_symbol='circle', marker_color='red', marker_size=10, name=lang_texts["legend_anomaly"]))
    # -----------------------------------------------------------------
    
    fig.update_layout(title=lang_texts["chart_title"], yaxis_title=lang_texts["chart_yaxis"])
    st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error(f"{lang_texts['error_message']} {e}")
