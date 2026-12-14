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

