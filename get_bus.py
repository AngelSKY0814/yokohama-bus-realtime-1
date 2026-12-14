import re
import json
import time
import math
import requests

# ---------------------------------------
# 設定
# ---------------------------------------

ROUTE_STOPS_FILE = "route_stops.json"

# GPSが路線の線からどれくらい離れていても同じ区間とみなすか
# 道路の反対側やGPS誤差を考慮して100mに設定
MAX_ROUTE_DISTANCE_METERS = 100

courses = [
    {
        "courseId": "0001600644",
        "route": "1系統",
        "destination": "緑車庫前行",
        "direction": "midori"
    },
    {
        "courseId": "0001600642",
        "route": "12系統",
        "destination": "白山高校前行",
        "direction": "hakusan"
    },
    {
        "courseId": "0001600633",
        "route": "12系統",
        "destination": "鴨居駅前行",
        "direction": "kamoi"
    },
    {
        "courseId": "0001601079",
        "route": "12系統",
        "destination": "西菅田団地行",
        "direction": "nisisugeta"
    },
    {
        "courseId": "0001600669",
        "route": "39系統",
        "destination": "東本郷町経由 横浜駅西口行",
        "direction": "yokohamasta.westgate"
    },
    {
        "courseId": "0001600646",
        "route": "1系統",
        "destination": "中山駅前行",
        "direction": "up"
    },
    # 西菅田団地発
    {
        "courseId": "0001601086",
        "route": "12系統",
        "destination": "中山駅前行",
        "direction": "up"
    },
    # 鴨居駅前発
    {
        "courseId": "0001600637",
        "route": "12系統",
        "destination": "中山駅前行",
        "direction": "up"
    },
    # 白山高校発
    {
        "courseId": "0001600636",
        "route": "12系統",
        "destination": "中山駅前行",
        "direction": "up"
    },
    # 横浜駅西口発
    {
        "courseId": "0001600641",
        "route": "39系統",
        "destination": "東本郷町経由 中山駅前行",
        "direction": "up"
    },
    # 東神奈川駅西口発
    {
        "courseId": "0001600635",
        "route": "39系統",
        "destination": "東本郷町経由 中山駅前行",
        "direction": "up"
    },
]

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "ja-JP,ja;q=0.9"
}


# ---------------------------------------
# route_stops.json を読み込む
# ---------------------------------------

def load_route_stops():
    try:
        with open(ROUTE_STOPS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data.get("routes"), list):
            raise ValueError("route_stops.json の routes が配列ではありません")

        routes = {}
        for route in data["routes"]:
            course_id = str(route.get("courseId", ""))
            if course_id:
                routes[course_id] = route

        print("停留所情報:", len(routes), "コース読み込み")
        return routes

    except Exception as e:
        raise RuntimeError(
            f"{ROUTE_STOPS_FILE} を読み込めません。"
            "get_bus.py と同じフォルダーに置いてください。"
            f" 詳細: {e}"
        )


# ---------------------------------------
# 緯度・経度をメートル単位の平面座標に変換
# ---------------------------------------

def to_xy(latitude, longitude, base_latitude):
    x = (
        float(longitude)
        * 111320
        * math.cos(math.radians(base_latitude))
    )
    y = float(latitude) * 111320
    return x, y


def point_to_segment_distance(
    bus_lat, bus_lon,
    start_lat, start_lon,
    end_lat, end_lon
):
    """GPS位置から停留所間の線分までの距離をメートルで返す。"""

    base_lat = (
        float(start_lat) + float(end_lat) + float(bus_lat)
    ) / 3

    px, py = to_xy(bus_lat, bus_lon, base_lat)
    ax, ay = to_xy(start_lat, start_lon, base_lat)
    bx, by = to_xy(end_lat, end_lon, base_lat)

    dx = bx - ax
    dy = by - ay
    length_squared = dx * dx + dy * dy

    if length_squared == 0:
        return math.hypot(px - ax, py - ay)

    t = (
        (px - ax) * dx + (py - ay) * dy
    ) / length_squared

    t = max(0.0, min(1.0, t))

    nearest_x = ax + t * dx
    nearest_y = ay + t * dy

    return math.hypot(
        px - nearest_x,
        py - nearest_y
    )


# ---------------------------------------
# 緑車庫前～中山駅前の区間にいるか判定
# ---------------------------------------

def is_inside_target_section(bus, route_data):
    stops = route_data.get("stops", [])

    if not isinstance(stops, list) or len(stops) < 2:
        print("  判定不可: 停留所データがありません")
        return False

    green_index = None
    nakayama_index = None

    for index, stop in enumerate(stops):
        name = str(stop.get("name", "")).strip()

        if name == "緑車庫前" and green_index is None:
            green_index = index

        if name in ("中山駅前", "中山駅") and nakayama_index is None:
            nakayama_index = index

    if green_index is None or nakayama_index is None:
        print("  判定不可: 緑車庫前または中山駅前が見つかりません")
        return False

    # 停留所データ上で2停留所に挟まれた区間だけを対象にする。
    first_index = min(green_index, nakayama_index)
    last_index = max(green_index, nakayama_index)

    bus_lat = bus.get("latitude")
    bus_lon = bus.get("longitude")

    try:
        bus_lat = float(bus_lat)
        bus_lon = float(bus_lon)
    except (TypeError, ValueError):
        return False

    nearest_distance = float("inf")

    # 緑車庫前～中山駅前の各停留所間の線分だけを調べる
    for index in range(first_index, last_index):
        start = stops[index]
        end = stops[index + 1]

        try:
            distance = point_to_segment_distance(
                bus_lat,
                bus_lon,
                start["latitude"],
                start["longitude"],
                end["latitude"],
                end["longitude"]
            )
        except (KeyError, TypeError, ValueError):
            continue

        nearest_distance = min(nearest_distance, distance)

    inside = nearest_distance <= MAX_ROUTE_DISTANCE_METERS

    print(
        "  区間判定:",
        "対象内" if inside else "対象外",
        f"(路線から約{nearest_distance:.1f}m)"
    )

    return inside


# ---------------------------------------
# バス位置を取得
# ---------------------------------------

def get_buses(course, route_stops):
    course_id = str(course["courseId"])
    route_data = route_stops.get(course_id)

    print()
    print("================================")
    print(course["route"])
    print(course["destination"])
    print("courseId:", course_id)
    print("取得中...")
    print("================================")

    if route_data is None:
        print("停留所情報がないため、このコースはスキップします")
        return []

    url = (
        "https://navi.hamabus.city.yokohama.lg.jp/"
        "koutuu/pc/location/BusOperationResult"
        f"?courseId={course_id}"
    )

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=15
        )
        response.raise_for_status()

        html = response.text

        print("HTML取得成功")
        print("文字数:", len(html))

    except Exception as e:
        print("取得エラー:", e)
        return []

    pattern = re.compile(
        r'latlng\s*=\s*new\s+navitime\.geo\.LatLng'
        r'\("([^"]+)",\s*"([^"]+)"\)'
        r'.{0,3000}?'
        r'title:\s*"([^"]+)"',
        re.DOTALL
    )

    matches = pattern.findall(html)
    buses = []

    for latitude, longitude, vehicle_id in matches:
        if not vehicle_id.isdigit():
            continue

        bus = {
            "id": vehicle_id,
            "latitude": float(latitude),
            "longitude": float(longitude),
            "route": course["route"],
            "destination": course["destination"],
            "courseId": course_id,
            "direction": course["direction"]
        }

        # 緑車庫前～中山駅前の範囲内にいるバスだけ残す
        if not is_inside_target_section(bus, route_data):
            continue

        buses.append(bus)

        print(
            "対象区間内のバス:",
            vehicle_id,
            latitude,
            longitude
        )

    print("取得したバス:", len(matches), "台")
    print("対象区間内:", len(buses), "台")

    return buses


# ---------------------------------------
# 全コースを更新してJSONに保存
# ---------------------------------------

def update_all_buses():
    all_buses = []

    print()
    print("################################")
    print("横浜市営バス情報を更新します")
    print("対象区間: 緑車庫前～中山駅前")
    print("################################")

    # 停留所データを先に読み込む
    route_stops = load_route_stops()

    for course in courses:
        buses = get_buses(course, route_stops)
        all_buses.extend(buses)
        time.sleep(1)

    data = {
        "updated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "count": len(all_buses),
        "buses": all_buses
    }

    with open(
        "bus_position.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2
        )

    print()
    print("################################")
    print("JSON保存完了")
    print("対象区間内のバス合計:", len(all_buses), "台")
    print("################################")


if __name__ == "__main__":
    print("横浜市営バス 自動更新システム")
    print("対象区間: 緑車庫前～中山駅前")
    print("停止する場合は Ctrl + C")
    print()

    update_all_buses()
