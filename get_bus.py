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
