import streamlit as st
import requests
import pandas as pd
from datetime import date


# ------------------------------------
# 1️⃣ Load French communes data
# ------------------------------------
@st.cache_data
def load_french_cities():
    # 🔹 Remplace ici par ton lien direct vers le CSV brut (pas la page HTML)
    url = "https://www.data.gouv.fr/api/1/datasets/r/f5df602b-3800-44d7-b2df-fa40a0350325"

    # Lecture du CSV avec gestion d'encodage
    df = pd.read_csv(url, sep=",", encoding="latin-1", low_memory=False)

    # Renommer les colonnes clés pour plus de clarté
    df = df.rename(columns={
        "code_insee": "insee_code",
        "nom_sans_accent": "city",
        "dep_nom": "department",
        "reg_nom": "region",
        "latitude_mairie": "latitude",
        "longitude_mairie": "longitude",
        "code_postal": "postal_code",
        "population": "population",
        "superficie_km2": "area_km2"
    })

    # Supprimer les doublons sur le nom de la ville
    df = df.drop_duplicates(subset=["city"], keep="first")

    # Trier par ordre alphabétique
    df = df.sort_values(by="city").reset_index(drop=True)

    # Garder seulement les colonnes utiles pour ton app
    df = df[[
        "city", "insee_code", "department", "region",
        "latitude", "longitude", "postal_code",
        "population", "area_km2"
    ]]

    return df





cities_df = load_french_cities()
city_list = cities_df["city"].tolist()

# ------------------------------------
# 2️⃣ Function: Get city coordinates
# ------------------------------------
def get_city_coordinates(city_name):
    """Fetch latitude and longitude for a given city using Open-Meteo's geocoding API."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city_name, "count": 1, "language": "fr", "format": "json"}
    response = requests.get(url, params=params)
    data = response.json()

    if "results" not in data or len(data["results"]) == 0:
        return None, None
    city = data["results"][0]
    return city["latitude"], city["longitude"]

# ------------------------------------
# 3️⃣ Function: Get frost data
# ------------------------------------
def get_frost_data(lat, lon, start_date, end_date):
    """Return a DataFrame with daily min temperatures for a given location and date range."""
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "temperature_2m_min",
        "timezone": "Europe/Paris"
    }
    response = requests.get(url, params=params)
    data = response.json()

    if "daily" not in data:
        return None

    df = pd.DataFrame({
        "date": data["daily"]["time"],
        "temp_min": data["daily"]["temperature_2m_min"]
    })
    df["date"] = pd.to_datetime(df["date"])
    return df

# ------------------------------------
# 4️⃣ Streamlit UI
# ------------------------------------
# --- Streamlit page setup ---
st.set_page_config(
    page_title="❄️ Frost App",
    page_icon="❄️",
    layout="centered"
)

st.title("❄️ Frost App Challenge")
st.write("Find out how many frost days (temperature below 0°C) occurred in a French city during a selected period.")


# --- Sidebar inputs ---
st.sidebar.header("🌍 Frost Analyzer Settings")
selected_city = st.sidebar.selectbox("🏙️ Select a French city:", city_list)
col1, col2 = st.sidebar.columns(2)
with col1:
    start_date = st.date_input("📅 Start date", value=date(2024, 1, 1))
with col2:
    end_date = st.date_input("📆 End date", value=date.today())

# --- Main logic ---
if st.sidebar.button("Check Frost Days"):
    if selected_city not in city_list:
        st.error(f"🚫 The city **'{selected_city}'** does not exist in France.")
    else:
        # --- Retrieve city info ---
        city_info = cities_df[cities_df["city"] == selected_city].iloc[0]
        lat, lon = city_info["latitude"], city_info["longitude"]

        # --- City info section ---
        st.subheader(f"📍 City Information: **{selected_city}**")

        city_table = pd.DataFrame({
            "INSEE Code": [city_info["insee_code"]],
            "Postal Code": [city_info["postal_code"]],
            "Department": [city_info["department"]],
            "Region": [city_info["region"]],
            "Population": [f"{int(city_info['population']):,}" if pd.notna(city_info['population']) else "N/A"],
            "Area (km²)": [city_info["area_km2"]],
            "Latitude": [lat],
            "Longitude": [lon]
        })
        st.table(city_table)

        # --- 🗺️ Display map ---
        st.write("### 🗺️ Location on Map")
        st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), zoom=9)

        # --- Check coordinates validity ---
        if pd.isna(lat) or pd.isna(lon):
            st.error("⚠️ City coordinates not found.")
        else:
            # --- Weather data retrieval ---
            df = get_frost_data(lat, lon, start_date, end_date)

            if df is None or df.empty:
                st.error("No weather data available for this period.")
            else:
                # --- Frost computation ---
                frost_days = df[df["temp_min"] < 0]
                frost_count = len(frost_days)

                # --- Result message ---
                st.markdown(
                    f"In **<span style='color:#007BFF;font-weight:bold'>{selected_city}</span>**, "
                    f"there were **<span style='color:#d32f2f;font-weight:bold'>{frost_count}</span> frost days** "
                    f"between **{start_date}** and **{end_date}**.",
                    unsafe_allow_html=True
                )

                # --- Graph section ---
                st.write("### 🌡️ Daily Minimum Temperatures")
                st.line_chart(df.set_index("date")["temp_min"])

                # --- Frost day list ---
                if frost_count > 0:
                    st.write("### ❄️ Dates with Frost")
                    frost_days["date"] = pd.to_datetime(frost_days["date"]).dt.strftime("%Y-%m-%d")
                    st.dataframe(frost_days[["date", "temp_min"]])
                else:
                    st.info("✅ No frost days detected during this period.")
