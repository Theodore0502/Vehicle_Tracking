
import os
import json

import streamlit as st
from streamlit_folium import st_folium
from streamlit_autorefresh import st_autorefresh

import folium
import pandas as pd

from utils.simulate_vehicle import build_route_meta, RouteMeta, init_vehicles, step_vehicles


# ================== CONFIG ==================
st.set_page_config(
    page_title="Realtime Vehicle Tracker - Hanoi",
    layout="wide"
)

st.markdown(
    "<h2 style='margin-bottom:0;'>🚐 Realtime Vehicle Tracker - Hà Nội</h2>"
    "<span style='color:#666;'>Mô phỏng 100 phương tiện chạy ngẫu nhiên trên bản đồ, cập nhật mỗi 5 giây.</span>",
    unsafe_allow_html=True
)

REFRESH_INTERVAL_MS = 5000
st_autorefresh(interval=REFRESH_INTERVAL_MS, key="refresh")


# ================== LOAD DATA ==================
@st.cache_data
def load_boundary():
    with open('data/boundary/hanoi_boundary.geojson', 'r', encoding='utf-8') as f:
        return json.load(f)


@st.cache_data
def load_routes():
    routes = []
    for fname in sorted(os.listdir('data/routes')):
        if not fname.endswith('.geojson'):
            continue
        path = os.path.join('data/routes', fname)
        with open(path, 'r', encoding='utf-8') as f:
            gj = json.load(f)
        # assume LineString
        feature = gj["features"][0]
        coords = feature["geometry"]["coordinates"]
        routes.append(coords)
    return routes


boundary = load_boundary()
routes_coords = load_routes()


# Build route metadata (segment lengths etc.)
route_metas = []
for coords in routes_coords:
    seg_lengths, cum, total = build_route_meta(coords)
    meta = RouteMeta(coords=coords, seg_lengths=seg_lengths, cum_lengths=cum, total_len=total)
    route_metas.append(meta)


# ================== INIT / STEP SIMULATION ==================
if "vehicles_state" not in st.session_state:
    st.session_state["vehicles_state"] = init_vehicles(route_metas, n_vehicles=100)

state_df = st.session_state["vehicles_state"]
state_df, vehicles_pos = step_vehicles(state_df, route_metas, dt_seconds=REFRESH_INTERVAL_MS / 1000)
st.session_state["vehicles_state"] = state_df

# vehicles_pos: vehicle_id, route_idx, dist_m, speed_kmh, lat, lon, heading, timestamp_utc


# ================== SIDEBAR ==================
st.sidebar.header("Bộ lọc & Thống kê")

st.sidebar.metric("Số phương tiện đang mô phỏng", len(vehicles_pos))

min_speed = float(vehicles_pos["speed_kmh"].min()) if not vehicles_pos.empty else 0.0
max_speed = float(vehicles_pos["speed_kmh"].max()) if not vehicles_pos.empty else 0.0

speed_range = st.sidebar.slider(
    "Lọc theo tốc độ (km/h)",
    min_value=0.0,
    max_value=max(80.0, max_speed + 5),
    value=(0.0, max(80.0, max_speed + 5)),
    step=1.0,
)

filtered = vehicles_pos[
    (vehicles_pos["speed_kmh"] >= speed_range[0]) &
    (vehicles_pos["speed_kmh"] <= speed_range[1])
].copy()

st.sidebar.write("Số phương tiện sau lọc:", len(filtered))

# Cho phép bật/tắt vẽ tuyến đường để tránh map bị rối
show_routes = st.sidebar.checkbox(
    "Hiển thị tất cả tuyến đường (có thể hơi rối)",
    value=False
)

# ================== CAMERA STATE ==================
if "map_state" not in st.session_state:
    st.session_state["map_state"] = {
        "lat": 21.03,
        "lng": 105.82,
        "zoom": 12,
    }

view = st.session_state["map_state"]


# ================== LAYOUT ==================
map_col, table_col = st.columns([0.64, 0.36])


# ================== MAP ==================
m = folium.Map(
    location=[view["lat"], view["lng"]],
    zoom_start=view["zoom"],
    tiles="CartoDB positron"  # map sáng
)

# Boundary
folium.GeoJson(
    boundary,
    name="Hanoi boundary",
    style_function=lambda x: {
        "color": "#555",
        "weight": 2,
        "fillColor": "#e0f3ff",
        "fillOpacity": 0.3,
    }
).add_to(m)

# Routes (tuỳ chọn hiển thị)
if show_routes:
    for meta in route_metas:
        coords_latlon = [(latlon[1], latlon[0]) for latlon in meta.coords]  # (lat, lon)
        folium.PolyLine(
            locations=coords_latlon,
            color="#999",
            weight=1,
            opacity=0.25,   # làm mờ bớt
        ).add_to(m)

# Vehicles
for _, v in filtered.iterrows():
    popup_html = (
        f"<b>{v['vehicle_id']}</b><br>"
        f"Tốc độ: {v['speed_kmh']:.1f} km/h<br>"
        f"Vị trí: {v['lat']:.5f}, {v['lon']:.5f}<br>"
        f"Route #{int(v['route_idx'])+1}<br>"
        f"Thời gian (UTC): {v['timestamp_utc']}"
    )
    folium.CircleMarker(
        location=[v["lat"], v["lon"]],
        radius=5,
        color="#ff4444",
        fill=True,
        fill_opacity=0.9,
        tooltip=v["vehicle_id"],
        popup=popup_html,
    ).add_to(m)

with map_col:
    ret = st_folium(
        m,
        height=650,
        width="100%",
        key="vehicle_map",
        returned_objects=["center", "zoom"]
    )

if ret and "center" in ret and ret["center"]:
    st.session_state["map_state"] = {
        "lat": ret["center"]["lat"],
        "lng": ret["center"]["lng"],
        "zoom": ret.get("zoom", view["zoom"]),
    }


# ================== TABLE ==================
with table_col:
    st.subheader("📋 Thông tin phương tiện")

    if filtered.empty:
        st.warning("Không có phương tiện nào trong khoảng tốc độ đã chọn.")
    else:
        df_show = filtered[[
            "vehicle_id", "route_idx", "lat", "lon",
            "speed_kmh", "heading", "timestamp_utc"
        ]].copy()
        df_show["route_idx"] = df_show["route_idx"].astype(int) + 1
        df_show.rename(columns={
            "vehicle_id": "ID",
            "route_idx": "Tuyến",
            "lat": "Vĩ độ",
            "lon": "Kinh độ",
            "speed_kmh": "Tốc độ (km/h)",
            "heading": "Hướng (°)",
            "timestamp_utc": "Thời gian (UTC)",
        }, inplace=True)
        st.dataframe(df_show, hide_index=True, use_container_width=True)
