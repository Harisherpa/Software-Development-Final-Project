# weather_monitor.py - Rainfall Monitoring, Alert & Map Visualization System
# XJTU Software Engineering - Smart Water Lab Experiment 1
# Integrates: API fetch, alert logic, alert logging, Folium map, dashboard,
#             24h forecast, email notifications

import requests
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium
import plotly.express as px
from datetime import datetime, timezone, timedelta
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ============================================================
# Configuration
# ============================================================
API_KEY = os.getenv("OWM_API_KEY", "YOUR_OPENWEATHERMAP_API_KEY")
DEFAULT_CITIES = ["Beijing,CN", "London,GB", "Tokyo,JP"]
ALERT_LOG_FILE = "alert_log.txt"

THRESHOLD_MODERATE = 10  # mm/h — Yellow warning
THRESHOLD_HEAVY = 20     # mm/h — Red alert

# Email sender credentials (set once by the developer)
SENDER_EMAIL = "your_gmail@gmail.com"        # Gmail account used to send alerts
SENDER_APP_PASSWORD = "xxxx xxxx xxxx xxxx"  # Gmail App Password (not your login password)


# ============================================================
# Part 1: API Integration
# ============================================================
def fetch_weather(city, api_key):
    """
    Fetch current weather data from OpenWeatherMap API.
    Returns a dict with city, coordinates, temperature, rainfall,
    humidity, description, local time, timestamp, and error field.
    """
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric"}

    try:
        response = requests.get(url, params=params, timeout=10)

        if response.status_code == 401:
            return {"error": "Invalid API key. Please check your API_KEY."}
        elif response.status_code == 404:
            return {"error": f"City '{city}' not found."}
        elif response.status_code != 200:
            return {"error": f"API error: HTTP {response.status_code}"}

        data = response.json()

        rainfall = 0.0
        if "rain" in data:
            rainfall = data["rain"].get("1h", 0.0)

        # Calculate local time in the city using timezone offset from API
        tz_offset_seconds = data.get("timezone", 0)
        city_tz = timezone(timedelta(seconds=tz_offset_seconds))
        city_local_time = datetime.now(city_tz).strftime("%H:%M")

        return {
            "city": data.get("name", city),
            "lat": data["coord"]["lat"],
            "lon": data["coord"]["lon"],
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "rainfall": rainfall,
            "description": data["weather"][0]["description"],
            "local_time": city_local_time,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "error": None
        }

    except requests.exceptions.ConnectionError:
        return {"error": "Network error. Check your internet connection."}
    except requests.exceptions.Timeout:
        return {"error": "Request timed out. Try again."}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}


def fetch_forecast(city, api_key):
    """
    Fetch 24-hour rainfall forecast from OpenWeatherMap (8 slots × 3h = 24h).
    Returns list of dicts: [{"time": "14:00", "rainfall_mm_h": 2.3}, ...]
    or {"error": "..."} on failure.
    """
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {"q": city, "appid": api_key, "units": "metric", "cnt": 8}

    try:
        response = requests.get(url, params=params, timeout=10)

        if response.status_code == 401:
            return {"error": "Invalid API key."}
        elif response.status_code == 404:
            return {"error": f"City '{city}' not found."}
        elif response.status_code != 200:
            return {"error": f"API error: HTTP {response.status_code}"}

        data = response.json()
        slots = []
        for item in data.get("list", []):
            # rain.3h is mm in 3 hours → divide by 3 to get mm/h
            rain_3h = item.get("rain", {}).get("3h", 0.0)
            slots.append({
                "time": item["dt_txt"][11:16],  # "HH:MM"
                "rainfall_mm_h": round(rain_3h / 3, 2)
            })
        return slots

    except requests.exceptions.ConnectionError:
        return {"error": "Network error. Check your internet connection."}
    except requests.exceptions.Timeout:
        return {"error": "Request timed out. Try again."}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}


# ============================================================
# Part 2: Alert Logic
# ============================================================
def check_alert(rainfall):
    """Return (level, color_hex, message) based on rainfall intensity."""
    if rainfall >= THRESHOLD_HEAVY:
        return ("Red", "#FF0000", f"HEAVY RAIN ALERT: {rainfall:.1f} mm/h")
    elif rainfall >= THRESHOLD_MODERATE:
        return ("Yellow", "#FFA500", f"Moderate warning: {rainfall:.1f} mm/h")
    else:
        return ("Green", "#00CC00", f"Normal: {rainfall:.1f} mm/h")


def log_alert(rainfall, level, city):
    """Append all alert levels to alert_log.txt with timestamp."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] {level.upper()} - {city}: {rainfall:.1f} mm/h\n"
    with open(ALERT_LOG_FILE, "a") as f:
        f.write(entry)
    return entry


def send_welcome_email(to_email):
    """
    Send a subscription confirmation email to the user.
    Returns (success: bool, message: str).
    """
    try:
        subject = "✅ Subscribed to Rainfall Alert System"
        body = (
            f"Thank you for subscribing to the Rainfall Alert System!\n\n"
            f"You will receive notifications whenever rainfall is detected\n"
            f"in any of the monitored cities, with the following alert levels:\n\n"
            f"  🟢 Green  (Light):    0 – {THRESHOLD_MODERATE} mm/h\n"
            f"  🟡 Yellow (Moderate): {THRESHOLD_MODERATE} – {THRESHOLD_HEAVY} mm/h\n"
            f"  🔴 Red    (Heavy):    ≥ {THRESHOLD_HEAVY} mm/h\n\n"
            f"No email will be sent when there is no rainfall (0 mm/h).\n\n"
            f"— XJTU Smart Water Lab | Experiment 1\n"
        )

        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        return True, "Welcome email sent."
    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed. Check SENDER_EMAIL and SENDER_APP_PASSWORD in the code."
    except Exception as e:
        return False, f"Email error: {str(e)}"


def send_alert_email(to_email, city, rainfall, level):
    """
    Send a Yellow or Red rainfall alert notification via Gmail SMTP SSL.
    Sender credentials are read from SENDER_EMAIL / SENDER_APP_PASSWORD constants.
    Returns (success: bool, message: str).
    """
    try:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = f"[RAINFALL ALERT] {level} - {city}"
        body = (
            f"Rainfall Alert Notification\n"
            f"{'='*40}\n"
            f"City:        {city}\n"
            f"Alert Level: {level}\n"
            f"Rainfall:    {rainfall:.1f} mm/h\n"
            f"Time:        {ts}\n"
            f"{'='*40}\n"
            f"Thresholds:\n"
            f"  Yellow (Moderate): {THRESHOLD_MODERATE}–{THRESHOLD_HEAVY} mm/h\n"
            f"  Red    (Heavy):    ≥ {THRESHOLD_HEAVY} mm/h\n"
        )

        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_email, msg.as_string())

        return True, "Email sent successfully."
    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed. Check SENDER_EMAIL and SENDER_APP_PASSWORD in the code."
    except Exception as e:
        return False, f"Email error: {str(e)}"


# ============================================================
# Part 3: Map Builder
# ============================================================
def build_rainfall_map(weather_results):
    """
    Build a Folium map with circle markers for each city.
    Marker color = alert level. Marker size scales with rainfall.
    """
    lats = [w["lat"] for w in weather_results]
    lons = [w["lon"] for w in weather_results]
    center_lat = sum(lats) / len(lats)
    center_lon = sum(lons) / len(lons)

    lat_range = max(lats) - min(lats)
    lon_range = max(lons) - min(lons)
    spread = max(lat_range, lon_range)
    if spread > 80:
        zoom = 2
    elif spread > 40:
        zoom = 3
    elif spread > 10:
        zoom = 4
    else:
        zoom = 6

    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom, tiles="OpenStreetMap")

    for w in weather_results:
        level, color, message = check_alert(w["rainfall"])
        radius = 8

        popup_html = f"""
        <div style="font-family: Arial; width: 280px; white-space: nowrap;">
            <h4 style="margin:0; color:{color};">{w['city']}</h4>
            <hr style="margin:4px 0;">
            <b>🌧️ Rainfall:</b> {w['rainfall']:.1f} mm/h<br>
            <b>🌡️ Temperature:</b> {w['temperature']:.1f} °C<br>
            <b>💧 Humidity:</b> {w['humidity']}%<br>
            <b>☁️ Weather:</b> {w['description'].capitalize()}<br>
            <hr style="margin:4px 0;">
            <b>Alert:</b> <span style="color:{color}; font-weight:bold;">{level}</span><br>
            <small>Updated: {w['timestamp']}</small>
        </div>
        """

        folium.CircleMarker(
            location=[w["lat"], w["lon"]],
            radius=radius,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.5,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{w['city']}: {w['rainfall']:.1f} mm/h ({level})"
        ).add_to(m)

        folium.Marker(
            location=[w["lat"], w["lon"]],
            icon=folium.DivIcon(
                icon_size=(120, 30),
                icon_anchor=(60, -10),
                html=f'<div style="font-size:12px; font-weight:bold; text-align:center; '
                     f'color:{color}; text-shadow: 1px 1px 2px white, -1px -1px 2px white;">'
                     f'{w["city"]}</div>'
            )
        ).add_to(m)

    legend_html = """
    <div style="position: fixed; bottom: 30px; left: 30px; z-index: 1000;
                background: white; padding: 12px 16px; border-radius: 8px;
                border: 2px solid #ccc; font-family: Arial; font-size: 13px; color: black;">
        <b>Rainfall Alert Levels</b><br>
        <span style="color: #00CC00;">&#9679;</span> Green: &lt; 10 mm/h (Normal)<br>
        <span style="color: #FFA500;">&#9679;</span> Yellow: 10–20 mm/h (Moderate)<br>
        <span style="color: #FF0000;">&#9679;</span> Red: ≥ 20 mm/h (Heavy Alert)<br>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    return m


# ============================================================
# Part 4: Streamlit Dashboard
# ============================================================
def main():
    st.set_page_config(
        page_title="Rainfall Monitor & Alert",
        page_icon="🌧️",
        layout="wide"
    )

    # Hide the default Streamlit running-man indicator and replace with rain theme
    st.markdown("""
    <style>
    [data-testid="stStatusWidget"] { visibility: hidden !important; }
    [data-testid="stToolbarActions"] svg { display: none !important; }
    div[class*="StatusWidget"] { visibility: hidden !important; }
    </style>
    """, unsafe_allow_html=True)

    # ---- Sidebar ----
    st.sidebar.subheader("Select Cities")
    st.sidebar.caption("Add country code for accuracy (e.g. Rome,IT | Paris,FR | Xi'an,CN)")
    city1 = st.sidebar.text_input("City 1", value=DEFAULT_CITIES[0])
    city2 = st.sidebar.text_input("City 2", value=DEFAULT_CITIES[1])
    city3 = st.sidebar.text_input("City 3", value=DEFAULT_CITIES[2])
    cities = [c.strip() for c in [city1, city2, city3] if c.strip()]

    st.sidebar.markdown("---")
    st.sidebar.subheader("📧 Email Address")
    recipient_email = st.sidebar.text_input(
        "Your email",
        placeholder="name@example.com",
        key="email_input"
    )
    if st.sidebar.button("Subscribe"):
        if recipient_email and "@" in recipient_email:
            with st.spinner("📧 Sending confirmation..."):
                ok, msg = send_welcome_email(recipient_email)
            if ok:
                st.session_state["subscribed_email"] = recipient_email
                st.sidebar.success("✅ Subscribed! Check your inbox for confirmation.")
            else:
                st.sidebar.error(f"Could not send confirmation: {msg}")
        else:
            st.sidebar.warning("Please enter a valid email address.")

    # ---- Main area ----
    st.title("🌧️ Rainfall Monitoring & Alert System")
    st.markdown("Live rainfall data with alert logic and interactive map — OpenWeatherMap API")
    st.markdown("---")

    if st.sidebar.button("🔄 Refresh All Cities"):
        with st.spinner("🌧️ Fetching rainfall data..."):
            results = []
            forecast_data = {}

            for city in cities:
                # Current weather
                weather = fetch_weather(city, API_KEY)
                if weather.get("error"):
                    st.sidebar.error(f"{city}: {weather['error']}")
                else:
                    results.append(weather)
                    level, _, _ = check_alert(weather["rainfall"])
                    log_alert(weather["rainfall"], level, weather["city"])

                    # Send alert email for any rainfall > 0 if user is subscribed
                    subscribed_email = st.session_state.get("subscribed_email", "")
                    if weather["rainfall"] > 0 and subscribed_email:
                        ok, msg = send_alert_email(
                            subscribed_email, weather["city"], weather["rainfall"], level
                        )
                        if ok:
                            st.sidebar.success(f"📧 Alert email sent for {weather['city']}")
                        else:
                            st.sidebar.error(f"📧 Email failed: {msg}")

                # 24h forecast
                forecast = fetch_forecast(city, API_KEY)
                city_label = city.split(",")[0]
                if isinstance(forecast, list):
                    forecast_data[city_label] = forecast

            if results:
                st.session_state["weather_data"] = results
            if forecast_data:
                st.session_state["forecast_data"] = forecast_data

    # ---- Render content ----
    if "weather_data" in st.session_state and st.session_state["weather_data"]:
        results = st.session_state["weather_data"]

        # Map
        st.subheader("🗺️ Rainfall Map")
        rainfall_map = build_rainfall_map(results)
        st_folium(rainfall_map, use_container_width=True, height=500)

        st.markdown("---")

        # City cards
        st.subheader("📊 City Details")
        cols = st.columns(len(results))
        for col, w in zip(cols, results):
            level, color, message = check_alert(w["rainfall"])
            with col:
                st.markdown(
                    f"""
                    <div style="
                        border: 3px solid {color};
                        border-radius: 10px;
                        padding: 15px;
                    ">
                        <h3 style="margin:0; text-align:center;">📍 {w['city']} &nbsp;|&nbsp; 🕐 {w['local_time']}</h3>
                        <div style="background-color:{color}; color:white; padding:6px;
                                    border-radius:5px; margin:8px 0; font-weight:bold; text-align:center;">
                            Alert: {level}
                        </div>
                        <p style="margin:6px 0;">🌧️ <b>Rainfall:</b> {w['rainfall']:.1f} mm/h</p>
                        <p style="margin:6px 0;">🌡️ <b>Temperature:</b> {w['temperature']:.1f} °C</p>
                        <p style="margin:6px 0;">💧 <b>Humidity:</b> {w['humidity']}%</p>
                        <p style="margin:6px 0;">☁️ <b>Weather:</b> {w['description'].capitalize()}</p>
                        <small style="color:gray;">Updated: {w['timestamp']}</small>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        # Comparison table (no Lat/Lon, added Local Time)
        st.markdown("---")
        st.subheader("📋 Data Comparison Table")
        table_data = []
        for w in results:
            level, _, _ = check_alert(w["rainfall"])
            table_data.append({
                "City": w["city"],
                "Local Time": w["local_time"],
                "Rainfall (mm/h)": w["rainfall"],
                "Temperature (°C)": w["temperature"],
                "Humidity (%)": w["humidity"],
                "Alert Level": level,
                "Weather": w["description"].capitalize()
            })
        st.dataframe(pd.DataFrame(table_data), use_container_width=True, hide_index=True)

        # 24h Forecast section
        if "forecast_data" in st.session_state and st.session_state["forecast_data"]:
            st.markdown("---")
            st.subheader("📈 Rainfall Prediction Plot")

            forecast_data = st.session_state["forecast_data"]

            # Build DataFrame with positional index to avoid NaN gaps,
            # keep time_labels from first city for axis display
            df_forecast = pd.DataFrame()
            time_labels = None
            for city_name, slots in forecast_data.items():
                if time_labels is None:
                    time_labels = [s["time"] for s in slots]
                df_forecast[city_name] = [s["rainfall_mm_h"] for s in slots]

            # Plotly line chart with labelled axes and time on X
            df_plot = df_forecast.copy()
            df_plot.insert(0, "Time (UTC)", time_labels if time_labels else list(range(len(df_forecast))))
            df_melted = df_plot.melt(id_vars="Time (UTC)", var_name="City", value_name="Rainfall (mm/h)")
            fig = px.line(
                df_melted,
                x="Time (UTC)",
                y="Rainfall (mm/h)",
                color="City",
                markers=True,
                labels={"Time (UTC)": "Time (UTC)", "Rainfall (mm/h)": "Rainfall (mm/h)"},
            )
            fig.update_layout(
                xaxis_title="Time (UTC)",
                yaxis_title="Rainfall (mm/h)",
                legend_title="City",
                hovermode="x unified",
            )
            st.plotly_chart(fig, use_container_width=True)

            # Forecast table with explicit units and time column
            st.subheader("📊 Rainfall Prediction Table")
            display_df = df_forecast.copy()
            display_df.insert(0, "Time (UTC)", time_labels if time_labels else [])
            display_df.columns = ["Time (UTC)"] + [f"{c} (mm/h)" for c in df_forecast.columns]
            st.dataframe(display_df, use_container_width=True, hide_index=True)

    else:
        st.info("👈 Enter your cities in the sidebar and click **Refresh All Cities** to start.")


if __name__ == "__main__":
    main()
