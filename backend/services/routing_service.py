import math
from pathlib import Path
from functools import lru_cache
from datetime import datetime

import networkx as nx

from pyproj import Transformer
from shapely import wkt
from shapely.geometry import LineString
from fastapi import HTTPException

from schemas.routing import (
    Location,
    RouteRequest,
    RouteResponse,
    RouteOption
)

from services.risk_service import get_cell_risk


PROJECT_ROOT = Path(__file__).resolve().parents[2]

GRAPH_FILE = PROJECT_ROOT / "bengaluru_road_graph.graphml"

CENTER_LAT = 12.9716
CENTER_LON = 77.5946
STUDY_RADIUS = 3000
MAX_SNAP_DISTANCE = 300

TO_METRIC = Transformer.from_crs(
    "EPSG:4326", "EPSG:32643", always_xy=True
)

TO_GEO = Transformer.from_crs(
    "EPSG:32643", "EPSG:4326", always_xy=True
)

CENTER_X, CENTER_Y = TO_METRIC.transform(
    CENTER_LON, CENTER_LAT
)


def get_edge_line(graph, u, v, data):

    start = (
        float(graph.nodes[u]["x"]),
        float(graph.nodes[u]["y"])
    )

    end = (
        float(graph.nodes[v]["x"]),
        float(graph.nodes[v]["y"])
    )

    if data.get("geometry"):
        line = wkt.loads(data["geometry"])
    else:
        line = LineString([start, end])

    coords = list(line.coords)

    if math.dist(coords[-1], start) < math.dist(
        coords[0], start
    ):
        line = LineString(coords[::-1])

    return line


@lru_cache(maxsize=1)
def load_road_graph():

    raw_graph = nx.read_graphml(
        GRAPH_FILE, force_multigraph=True
    )

    if not raw_graph.is_directed():
        raise RuntimeError("Expected a directed road graph")

    graph = nx.MultiDiGraph()

    for node, data in raw_graph.nodes(data=True):

        x = float(data["x"])
        y = float(data["y"])

        if math.hypot(
            x - CENTER_X, y - CENTER_Y
        ) <= STUDY_RADIUS:

            graph.add_node(node, x=x, y=y)

    for u, v, key, data in raw_graph.edges(
        keys=True, data=True
    ):

        if u not in graph or v not in graph:
            continue

        length = float(data["length"])

        if not math.isfinite(length) or length <= 0:
            continue

        line = get_edge_line(raw_graph, u, v, data)

        if any(
            math.hypot(x - CENTER_X, y - CENTER_Y)
            > STUDY_RADIUS
            for x, y in line.coords
        ):
            continue

        sample_count = max(
            1, math.ceil(line.length / 50)
        )

        scores = []
        unknown = False

        for i in range(sample_count + 1):

            point = line.interpolate(
                i / sample_count,
                normalized=True
            )

            lon, lat = TO_GEO.transform(
                point.x, point.y
            )

            row = get_cell_risk(lat, lon)

            if row is None or not row["risk_score"]:
                unknown = True
            else:
                scores.append(float(row["risk_score"]))

        risk = (
            None if unknown or not scores
            else sum(scores) / len(scores)
        )

        graph.add_edge(
            u,
            v,
            key=key,
            length=length,
            geometry=line,
            risk=risk,
            shortest=length,
            lower_risk=(
                length * (0.1 + risk)
                if risk is not None else None
            ),
            balanced=(
                length * (1 + 2 * risk)
                if risk is not None else None
            )
        )

    graph.remove_nodes_from(
        list(nx.isolates(graph))
    )

    return graph


def nearest_node(graph, location):

    x, y = TO_METRIC.transform(
        location.lon, location.lat
    )

    if math.hypot(
        x - CENTER_X, y - CENTER_Y
    ) > STUDY_RADIUS:

        raise HTTPException(
            status_code=400,
            detail="Location is outside the study area"
        )

    node = min(
        graph.nodes,
        key=lambda n: math.hypot(
            graph.nodes[n]["x"] - x,
            graph.nodes[n]["y"] - y
        )
    )

    distance = math.hypot(
        graph.nodes[node]["x"] - x,
        graph.nodes[node]["y"] - y
    )

    if distance > MAX_SNAP_DISTANCE:

        raise HTTPException(
            status_code=400,
            detail="No nearby road network node found"
        )

    return node


def create_route(graph, source, target, route_type):

    def weight(u, v, edges):

        values = [
            edge[route_type]
            for edge in edges.values()
            if edge[route_type] is not None
        ]

        return min(values) if values else None

    try:

        path = nx.dijkstra_path(
            graph,
            source,
            target,
            weight=weight
        )

    except nx.NetworkXNoPath:
        return None

    total_distance = 0
    total_risk = 0
    unknown_risk = False
    geometry = []

    for u, v in zip(path[:-1], path[1:]):

        candidates = [
            edge
            for edge in graph[u][v].values()
            if edge[route_type] is not None
        ]

        edge = min(
            candidates,
            key=lambda e: e[route_type]
        )

        length = edge["length"]

        total_distance += length

        if edge["risk"] is None:
            unknown_risk = True
        else:
            total_risk += length * edge["risk"]

        for x, y in edge["geometry"].coords:

            lon, lat = TO_GEO.transform(x, y)

            point = Location(lat=lat, lon=lon)

            if not geometry or geometry[-1] != point:
                geometry.append(point)

    risk_score = (
        None
        if unknown_risk or total_distance == 0
        else round(total_risk / total_distance, 4)
    )

    return RouteOption(
        route_type=route_type,
        distance_km=round(total_distance / 1000, 3),
        estimated_duration_min=None,
        risk_score=risk_score,
        geometry=geometry
    )


def calculate_routes(request: RouteRequest) -> RouteResponse:

    graph = load_road_graph()

    source = nearest_node(graph, request.origin)
    target = nearest_node(graph, request.destination)

    if source == target:

        raise HTTPException(
            status_code=400,
            detail="Origin and destination are too close"
        )

    routes = []

    preferences = [
        "shortest",
        "lower_risk",
        "balanced"
    ]

    preferences.remove(request.preference)
    preferences.insert(0, request.preference)

    for route_type in preferences:

        route = create_route(
            graph, source, target, route_type
        )

        if route is not None:
            routes.append(route)

    if not routes:

        raise HTTPException(
            status_code=404,
            detail="No connected route found"
        )

    return RouteResponse(
        origin=request.origin,
        destination=request.destination,
        routes=routes,
        model_version="logreg-v1.0",
        data_timestamp=datetime.fromisoformat(
            "2023-12-31T23:59:59"
        ),
        limitations=(
            "Historical relative risk estimates only. "
            "Not a real-time prediction or safety guarantee. "
            "Restricted to central Bengaluru. "
            "Risk-based routes exclude edges with unknown "
            "risk estimates. Some route options may be "
            "unavailable or identical. Routes are snapped "
            "to nearby road nodes. "
            "Road data: OpenStreetMap contributors."
        ),
        is_mock=False
    )