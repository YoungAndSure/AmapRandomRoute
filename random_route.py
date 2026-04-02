import requests
import random
import os
import time
import math
from config import API_KEY, OUTPUT_DIR, ROUTES_DIR
from gpx_export import export_to_gpx

API_RATE_LIMIT = 3
API_INTERVAL = 1.0 / API_RATE_LIMIT

AMAP_DRIVING_API = "https://restapi.amap.com/v3/direction/driving"
AMAP_PLACE_AROUND_API = "https://restapi.amap.com/v3/place/around"

ORIGIN = "116.435599,39.986130"
DESTINATION = "116.333669,40.009584"
SEARCH_RADIUS = 500
MAX_ITERATIONS = 100


def search_nearby_intersections(location, radius=500):
    time.sleep(API_INTERVAL)
    params = {
        "key": API_KEY,
        "location": location,
        "keywords": "路口",
        "types": "190302",
        "radius": radius,
        "offset": 20,
        "page": 1,
        "extensions": "all"
    }
    response = requests.get(AMAP_PLACE_AROUND_API, params=params)
    return response.json()


def get_driving_route(origin, destination):
    time.sleep(API_INTERVAL)
    params = {
        "key": API_KEY,
        "origin": origin,
        "destination": destination,
        "extensions": "base"
    }
    response = requests.get(AMAP_DRIVING_API, params=params)
    return response.json()


def parse_polyline(polyline_str):
    points = polyline_str.split(";")
    return [(float(p.split(",")[0]), float(p.split(",")[1])) for p in points]


def calculate_distance(point1, point2):
    lat1, lon1 = point1[1], point1[0]
    lat2, lon2 = point2[1], point2[0]
    return ((lat2 - lat1) ** 2 + (lon2 - lon1) ** 2) ** 0.5


def calculate_bearing(from_point, to_point):
    from_lat, from_lon = from_point[1], from_point[0]
    to_lat, to_lon = to_point[1], to_point[0]

    dlon = to_lon - from_lon
    dlat = to_lat - from_lat

    bearing = math.degrees(math.atan2(dlon, dlat))
    bearing = (bearing + 360) % 360
    return bearing


def is_in_direction(from_point, to_point, candidate_point, angle_tolerance=45):
    target_bearing = calculate_bearing(from_point, to_point)
    candidate_bearing = calculate_bearing(from_point, candidate_point)

    diff = abs(target_bearing - candidate_bearing)
    diff = min(diff, 360 - diff)

    return diff <= angle_tolerance


def random_walk():
    current_location = ORIGIN
    final_destination = DESTINATION
    destination_point = tuple(map(float, DESTINATION.split(",")))
    destination_point = (destination_point[1], destination_point[0])

    all_route_points = []
    visited_intersections = set()
    iteration = 0

    while iteration < MAX_ITERATIONS:
        iteration += 1
        current_point = (float(current_location.split(",")[0]), float(current_location.split(",")[1]))
        print(f"[迭代 {iteration}] 当前位置: {current_location}")

        dist_to_dest = calculate_distance(current_point, destination_point)
        if dist_to_dest < 0.002:
            print(f"  距离目的地不到200米，认为已到达")
            break

        nearby_data = search_nearby_intersections(current_location, SEARCH_RADIUS)
        if nearby_data.get("status") != "1":
            print(f"  周边搜索失败: {nearby_data.get('info', '未知错误')}")
            break

        pois = nearby_data.get("pois", [])
        if not pois:
            print(f"  500米内没有找到路口，尝试扩大搜索范围")
            nearby_data = search_nearby_intersections(current_location, SEARCH_RADIUS * 2)
            pois = nearby_data.get("pois", [])
            if not pois:
                print(f"  1000米内也没有路口了")
                break

        unvisited = []
        for poi in pois:
            poi_id = poi.get("id", "")
            location_str = poi.get("location", "")
            if location_str and poi_id and poi_id not in visited_intersections:
                lon, lat = location_str.split(",")
                point = (float(lon), float(lat))
                distance = int(poi.get("distance", "0"))
                unvisited.append({
                    "id": poi_id,
                    "name": poi.get("name", "未知路口"),
                    "location": location_str,
                    "point": point,
                    "distance": distance
                })

        if not unvisited:
            print(f"  周围路口都已走过，扩大搜索范围")
            nearby_data = search_nearby_intersections(current_location, SEARCH_RADIUS * 3)
            pois = nearby_data.get("pois", [])
            for poi in pois:
                poi_id = poi.get("id", "")
                location_str = poi.get("location", "")
                if location_str and poi_id and poi_id not in visited_intersections:
                    lon, lat = location_str.split(",")
                    point = (float(lon), float(lat))
                    distance = int(poi.get("distance", "0"))
                    unvisited.append({
                        "id": poi_id,
                        "name": poi.get("name", "未知路口"),
                        "location": location_str,
                        "point": point,
                        "distance": distance
                    })
            if not unvisited:
                print(f"  找不到未走过的路口了")
                break

        forward_candidates = [
            i for i in unvisited
            if is_in_direction(current_point, destination_point, i["point"], angle_tolerance=60)
        ]

        if not forward_candidates:
            print(f"  没有满足方位条件的路口，使用全部未走过的路口")
            forward_candidates = unvisited

        target_bearing = calculate_bearing(current_point, destination_point)
        selected = random.choice(forward_candidates)
        visited_intersections.add(selected["id"])

        candidate_bearing = calculate_bearing(current_point, selected["point"])
        bearing_diff = abs(target_bearing - candidate_bearing)
        bearing_diff = min(bearing_diff, 360 - bearing_diff)

        print(f"  目标方位: {target_bearing:.1f}°, 选中方位: {candidate_bearing:.1f}°, 偏差: {bearing_diff:.1f}°")
        print(f"  已走过路口数: {len(visited_intersections)}")
        print(f"  随机选择路口: {selected['name']}")
        print(f"  路口坐标: {selected['location']}, 距离: {selected['distance']}米")

        route_data = get_driving_route(current_location, selected["location"])
        if route_data.get("status") != "1":
            print(f"  导航失败: {route_data.get('info', '未知错误')}")
            continue

        paths = route_data.get("route", {}).get("paths", [])
        if not paths:
            print(f"  没有找到路线")
            continue

        steps = paths[0].get("steps", [])
        for step in steps:
            polyline = step.get("polyline", "")
            if polyline:
                points = parse_polyline(polyline)
                all_route_points.extend(points)

        last_point = all_route_points[-1]
        current_location = f"{last_point[0]},{last_point[1]}"
        print(f"  移动到: {current_location}")

    return all_route_points


def main():
    output_routes_dir = os.path.join(OUTPUT_DIR, ROUTES_DIR)
    os.makedirs(output_routes_dir, exist_ok=True)

    print("=" * 50)
    print("高德地图随机路线生成器 (周边搜索版)")
    print("=" * 50)
    print(f"起点: {ORIGIN}")
    print(f"终点: {DESTINATION}")
    print(f"搜索半径: {SEARCH_RADIUS}米")
    print("=" * 50)

    route_points = random_walk()

    if route_points:
        print(f"\n生成路线共 {len(route_points)} 个坐标点")

        filename = f"route_{len(route_points)}pts.gpx"
        output_path = os.path.join(output_routes_dir, filename)

        export_to_gpx(route_points, output_path)
        print(f"已导出GPX文件: {output_path}")
    else:
        print("未能生成路线")


if __name__ == "__main__":
    main()
