import math
from dataclasses import dataclass
from datetime import datetime
from typing import List, Tuple

import numpy as np
import pandas as pd


def haversine_m(lat1, lon1, lat2, lon2):
    """Approx distance in meters between two lat/lon points."""
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(
        dlambda / 2
    ) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def build_route_meta(coords: List[Tuple[float, float]]):
    """Precompute segment lengths and cumulative distances."""
    seg_lengths = []
    for i in range(len(coords) - 1):
        lon1, lat1 = coords[i]
        lon2, lat2 = coords[i + 1]
        seg_lengths.append(haversine_m(lat1, lon1, lat2, lon2))
    seg_lengths = np.array(seg_lengths, dtype=float)
    cum = np.concatenate([[0.0], seg_lengths.cumsum()])
    total = float(cum[-1]) if len(cum) > 0 else 0.0
    return seg_lengths, cum, total


def point_at_distance(coords, cum, total_len, dist_m):
    """Get point (lat, lon) at given distance along route (wrap around)."""
    if total_len <= 0 or len(coords) < 2:
        lon, lat = coords[0]
        return lat, lon

    d = dist_m % total_len

    # tìm segment chứa d
    idx = 0
    while idx < len(cum) - 1 and cum[idx + 1] < d:
        idx += 1

    d0 = cum[idx]
    d1 = cum[idx + 1]
    t = 0.0 if d1 == d0 else (d - d0) / (d1 - d0)

    lon1, lat1 = coords[idx]
    lon2, lat2 = coords[idx + 1]
    lat = lat1 + (lat2 - lat1) * t
    lon = lon1 + (lon2 - lon1) * t
    return lat, lon


def bearing_deg(lat1, lon1, lat2, lon2):
    """Compute bearing from point1 to point2 in degrees."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dlambda = math.radians(lon2 - lon1)

    x = math.sin(dlambda) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(
        dlambda
    )
    brng = math.degrees(math.atan2(x, y))
    return (brng + 360) % 360


@dataclass
class RouteMeta:
    coords: List[Tuple[float, float]]
    seg_lengths: np.ndarray
    cum_lengths: np.ndarray
    total_len: float


def init_vehicles(route_metas, n_vehicles: int = 100):
    """Khởi tạo trạng thái ban đầu của n_vehicles."""
    rows = []
    for i in range(n_vehicles):
        route_idx = i % len(route_metas)
        meta = route_metas[route_idx]
        # random vị trí ban đầu trên tuyến
        dist_m = float(np.random.uniform(0, max(meta.total_len, 1.0)))
        speed = float(np.random.uniform(20, 60))  # km/h
        rows.append(
            {
                "vehicle_id": f"V{i+1:03d}",
                "route_idx": route_idx,
                "dist_m": dist_m,
                "speed_kmh": speed,
            }
        )
    return pd.DataFrame(rows)


def step_vehicles(vehicles_df, route_metas, dt_seconds: float = 5.0):
    """
    Tiến trình mô phỏng: cho tất cả vehicle tiến thêm dt_seconds giây.
    Trả về:
      - state_df mới (dùng lưu trong session_state)
      - positions_df (lat, lon, heading...) để vẽ map.
    """
    if vehicles_df.empty:
        return vehicles_df, pd.DataFrame()

    vehicles = vehicles_df.copy()
    new_rows = []

    for _, row in vehicles.iterrows():
        ridx = int(row["route_idx"])
        meta = route_metas[ridx]
        if meta.total_len <= 0:
            continue

        dist = float(row["dist_m"])
        speed = float(row["speed_kmh"])

        # tăng quãng đường theo dt
        dist += speed * 1000 / 3600.0 * dt_seconds  # m

        # vị trí hiện tại
        lat, lon = point_at_distance(
            meta.coords, meta.cum_lengths, meta.total_len, dist
        )

        # heading: nhìn về phía trước 50m
        lat2, lon2 = point_at_distance(
            meta.coords, meta.cum_lengths, meta.total_len, dist + 50.0
        )
        heading = bearing_deg(lat, lon, lat2, lon2)

        new_rows.append(
            {
                "vehicle_id": row["vehicle_id"],
                "route_idx": ridx,
                "dist_m": dist % max(meta.total_len, 1.0),
                "speed_kmh": speed,
                "lat": lat,
                "lon": lon,
                "heading": heading,
                "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    new_df = pd.DataFrame(new_rows)

    # state mới chỉ giữ thông tin cần thiết để lần sau step tiếp
    state_df = new_df[["vehicle_id", "route_idx", "dist_m", "speed_kmh"]].copy()
    return state_df, new_df
