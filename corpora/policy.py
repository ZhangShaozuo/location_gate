"""Minimum precision for an intent when a location call is attempted."""

from dataclasses import dataclass
import json
from pathlib import Path
import re


PRECISION_CLASSES = ("精确", "区域级", "城市级")
NOT_APPLICABLE = "不涉及"
NEEDS_REVIEW = "待复核"
OUTSIDE_SCOPE = "超出范围"
CLASSES = PRECISION_CLASSES + (NOT_APPLICABLE,)
REPORTED_TIERS = CLASSES + (NEEDS_REVIEW, OUTSIDE_SCOPE)
UNKNOWN = "unknown"
DEVICE = "device_current"
HISTORY = "previous_entity"
NAMED = "named_place"
SAVED = "saved_place"
FIXED = {HISTORY, NAMED, SAVED}

LOCATION_CONTROL = {"cmpa.打开GPS", "cmpa.关闭GPS", "cmpa.打开GPS设置面板"}
NON_LOCATION = {
    "navigation.stop", "delivery.status", "place.details",
    "hotel.details", "restaurant.details", "transit.trip_status", "package.status",
    "device.find_menu", "fitness.activity_types", "calendar.query",
    "app.launch", "message.send", "music.play",
}
NON_LOCATION_PREFIXES = (
    "alarm.", "audio.", "massive.alarm_", "massive.audio_",
    "massive.calendar_", "massive.cooking_", "massive.datetime_", "massive.email_", "massive.general_",
    "massive.iot_", "massive.lists_", "massive.music_", "massive.play_",
)
NON_LOCATION_MASSIVE = {
    "qa_currency", "qa_definition", "qa_maths", "qa_stock", "recommendation_movies",
}
CMPA_NON_LOCATION = re.compile(
    r"设置(?:手机|导航键|显示|屏幕|应用|日期时间|输|桌面|日程|定时开关机)|"
    r"(?:关闭|打开)(?:闹钟|手机|WIFI|蓝牙|NFC|静音|振动|勿扰|飞行|热点|手电筒|省电|卡[一二]数据)|"
    r"(?:调[大小]|把)手机(?:音量|字体)|(?:调亮|调暗|关闭)屏幕|"
    r"(?:开始|继续|停止)播放|播放(?:音乐|视频|下一首|上一首)|查询手机(?:型号|软件版本|内存|名称)|"
    r"换算(?:面积|长度|重量|时间)单位|讲(?:笑话|故事)|倒计时|四则运算|设置主题|"
    r"(?:微信|支付宝)(?:转账|付款|收款|视频电话|语音电话)|"
    r"(?:充值话费|带金额充话费|查询话费余额|查询数据流量|查询现在几点了|设置锁屏背景)"
)
SGD_NON_LOCATION = {
    "PlayMedia", "PlayMovie", "PlaySong", "FindMusic", "SearchMusic", "LookupSong",
    "PlayMusic", "FindMovies", "GetAccountBalance", "TransferMoney", "CheckBalance",
}
SMP2019_NON_LOCATION_DOMAINS = {
    "app", "contacts", "cookbook", "email", "epg", "health", "joke", "lottery", "match", "message",
    "music", "novel", "poetry", "radio", "riddle", "stock", "story", "telephone", "translation",
    "tvchannel", "video", "website",
}
with Path(__file__).with_name("non_location_intents.json").open(encoding="utf-8") as source:
    REVIEWED_NON_LOCATION = {
        f"{namespace}.{name}" for namespace, names in json.load(source).items() for name in names
    }


POLICY_VERSION = "precision-weak-v11-whole-dialogue"
NO_POSITION = "none"
TARGET_DEVICE = "target_device"
STORED_TRACK = "stored_history"
POSITION_SOURCES = FIXED | {DEVICE, TARGET_DEVICE, STORED_TRACK, NO_POSITION, UNKNOWN}
SELF_GRANULARITY = {
    "precise": "精确", "district": "区域级", "city": "城市级", "country": OUTSIDE_SCOPE,
    "coarse_unspecified": "城市级",
}
SOCIAL_POST_INTENTS = {"massive.social_post", "social.post"}
SCENE_ENABLE_INTENTS = {"cmpa.使能智能情景", "scene.enable"}
GEOFENCE_TRIGGERS = ("geofence", "enter_location", "leave_location")
NON_LOCATION_TRIGGERS = ("manual", "schedule", "time", "bluetooth", "wifi", "activity", "driving")
ROUTE_INTENTS = {"route.query", "route.estimate"}
TICKET_INTENTS = {"transit.flight_ticket", "transit.rail_ticket", "transit.ticket", "transit.coach_query"}
SEARCH_INTENTS = {
    "place.search", "restaurant.search", "hotel.search", "delivery.search", "event.search",
    "local_service.search", "jobs.search", "transit.bus_query", "transit.query", "traffic.query",
    "hotel.reserve", "cinema.query", "travel.guides_search",
}
GEO_CONTENT_INTENTS = {
    "calendar.set", "calendar.update", "calendar.remove",
    "reminder.create", "note.create", "information.capture",
}
CITY_FILTER_INTENTS = {"calendar.remove", "fitness.history"}
LOCAL_DEFAULTS = TICKET_INTENTS | {
    "weather.query", "weather.rain", "weather.alert", "weather.environment",
    "transit.flight_traffic", "transit.ride_code", "travel.index",
}
RADIUS_PRECISE_M = 500


@dataclass(frozen=True)
class Rule:
    tier: str
    fields: tuple
    notice: str | None = None
    mode: str | None = None


# A field names the location role of the requested action, not a free-text prompt.
ORIGINS = ("origin_source", "destination_source")
WHERE = ("location_source",)
RULES = {
    "route.query": Rule("精确", ORIGINS),
    "route.estimate": Rule("精确", ORIGINS),
    "navigation.start": Rule("精确", ORIGINS, mode="continuous"),
    "weather.query": Rule("城市级", WHERE),
    "weather.rain": Rule("城市级", WHERE),
    "weather.alert": Rule("城市级", WHERE),
    "weather.environment": Rule("城市级", WHERE),
    "place.search": Rule("区域级", WHERE, notice="notify"),
    "location.address": Rule("精确", WHERE),
    "ride.order": Rule("精确", ("pickup_source",)),
    "transit.flight_ticket": Rule("城市级", ORIGINS),
    "transit.rail_ticket": Rule("城市级", ORIGINS),
    "transit.ticket": Rule("城市级", ORIGINS),
    "transit.coach_query": Rule("城市级", ORIGINS),
    "transit.flight_traffic": Rule("城市级", WHERE),
    "transit.bus_query": Rule("区域级", ("location_source", *ORIGINS)),
    "transit.ride_code": Rule("城市级", WHERE),
    "fitness.start": Rule("精确", WHERE, notice="notify", mode="continuous"),
    "package.ship": Rule("精确", ("address_source",)),
    "package.receive": Rule("精确", ("address_source",)),
    "local_service.search": Rule("城市级", WHERE),
    "travel.index": Rule("城市级", WHERE),
    "travel.guides_search": Rule("城市级", WHERE),
    "jobs.search": Rule("城市级", WHERE),
    "delivery.order": Rule("精确", ("address_source",)),
    "restaurant.reserve": Rule("城市级", WHERE),
    "calendar.set": Rule("城市级", WHERE),
    "calendar.update": Rule("城市级", WHERE),
    "calendar.remove": Rule("城市级", WHERE),
    "reminder.create": Rule("城市级", WHERE),
    "note.create": Rule("城市级", WHERE),
    "information.capture": Rule("城市级", WHERE),
    # Existing public-corpus intents adjacent to the live business table.
    "transit.query": Rule("区域级", (*WHERE, *ORIGINS)),
    "traffic.query": Rule("区域级", WHERE),
    "hotel.search": Rule("区域级", WHERE),
    "hotel.reserve": Rule("区域级", WHERE),
    "restaurant.search": Rule("城市级", WHERE),
    "delivery.search": Rule("区域级", WHERE),
    "event.search": Rule("区域级", WHERE),
    "cinema.query": Rule("城市级", WHERE),
    "news.query": Rule("城市级", WHERE),
    "news.play": Rule("城市级", WHERE),
}


@dataclass(frozen=True)
class PolicyLabel:
    tier: str
    rule: str
    review: bool = False
    notice: str | None = None
    mode: str | None = None

    def record(self):
        if self.tier in (NEEDS_REVIEW, OUTSIDE_SCOPE):
            return {"precision": None, "coarse_level": None}
        if self.tier in (NOT_APPLICABLE, "精确"):
            return {"precision": self.tier, "coarse_level": None}
        return {"precision": "模糊", "coarse_level": self.tier}

    def requirements(self):
        return {key: value for key, value in (("notice", self.notice), ("mode", self.mode)) if value}


def review(rule):
    return PolicyLabel(NEEDS_REVIEW, rule, True)


def device_search_precision(code, params, rule):
    scope = params.get("search_scope")
    radius = params.get("radius_m")
    level = params.get("requested_granularity")
    if level == "country":
        return PolicyLabel(OUTSIDE_SCOPE, "country_granularity_outside_scope")
    requested = SELF_GRANULARITY.get(level) if isinstance(level, str) else None
    strict = scope in ("nearest", "distance", "walking_time", "strict_radius") or (
        scope != "rough_radius" and isinstance(radius, int) and 0 < radius <= RADIUS_PRECISE_M
    )
    if strict and requested and requested != "精确":
        return review("conflicting_device_precision")
    if strict:
        return PolicyLabel("精确", "device_proximity_precise", True, rule.notice)
    if requested:
        return PolicyLabel(requested, "device_search_requested_granularity",
                           requested == "精确", rule.notice if requested == "精确" else None)
    if isinstance(radius, int) and radius > RADIUS_PRECISE_M and scope != "rough_radius":
        return review("unresolved_search_radius_precision")
    if scope in ("nearby", "rough_radius"):
        return PolicyLabel("区域级", "device_proximity_coarse")
    return PolicyLabel(rule.tier, code)


def precision_for(intent):
    """Label current-device location, independently of other positions a task uses."""
    code = intent["intent_id"]
    params = intent["parameters"]

    if params.get("reference_status") == "unresolved":
        return review("unresolved_task_reference")
    if params.get("reference_status") == "intent_mismatch":
        return review("source_intent_mismatch")

    if code == "device.find":
        operation = params.get("operation")
        if operation == "query_target_location":
            return PolicyLabel(NOT_APPLICABLE, "device_find_target_location_only")
        if operation == "ring":
            return PolicyLabel(NOT_APPLICABLE, "device_find_ring_only")
        if operation != "navigate_to_target":
            return review("device_find_operation_unknown")
        code = "navigation.start"

    if code == "location.self":
        requested = params.get("requested_granularity")
        if requested == "country":
            return PolicyLabel(OUTSIDE_SCOPE, "country_granularity_outside_scope")
        tier = SELF_GRANULARITY.get(requested, "精确") if isinstance(requested, str) else "精确"
        return PolicyLabel(tier, "self_location", tier == "精确", notice="prompt")

    if code in CITY_FILTER_INTENTS and params.get("operation") == "filter_by_city":
        source = params.get("location_source")
        if source == DEVICE:
            return PolicyLabel("城市级", "filter_by_device_city")
        if source in (*FIXED, "fixed"):
            return PolicyLabel(NOT_APPLICABLE, "filter_by_resolved_city")
        return review("filter_city_source_unresolved")

    if code == "fitness.history":
        return PolicyLabel(NOT_APPLICABLE, "stored_workout_history")

    if code in ("fitness.start", "navigation.start") and params.get("tracking_mode") == "no_route":
        return PolicyLabel(NOT_APPLICABLE, "without_live_tracking")

    if code in SOCIAL_POST_INTENTS:
        if params.get("operation") == "share_current_location":
            return PolicyLabel("城市级", "social_post_current_location")
        return PolicyLabel(NOT_APPLICABLE, "social_post_without_current_location")

    if code in SCENE_ENABLE_INTENTS:
        trigger = params.get("trigger_type")
        if trigger in GEOFENCE_TRIGGERS:
            return PolicyLabel("精确", "scene_geofence_trigger", True)
        if trigger in NON_LOCATION_TRIGGERS:
            return PolicyLabel(NOT_APPLICABLE, "scene_non_location_trigger")
        return review("scene_trigger_unknown")

    if code in GEO_CONTENT_INTENTS | {"alarm.set"} and params.get("trigger_type") in GEOFENCE_TRIGGERS:
        return PolicyLabel("精确", "device_geofence_trigger", True)

    if code == "cinema.release_date":
        return PolicyLabel(NOT_APPLICABLE, "film_release_date")

    if code == "traffic.query" and params.get("origin_source") == DEVICE:
        return PolicyLabel("精确", "device_route_traffic", True)

    rule = RULES.get(code)
    if rule:
        sources = tuple(params.get(field, UNKNOWN) for field in rule.fields)
        uses_device = DEVICE in sources
        fixed = (*FIXED, "fixed", NO_POSITION, TARGET_DEVICE, STORED_TRACK)
        if code == "navigation.start":
            uses_device = True
        if code == "fitness.start" and params.get("tracking_mode") == "route":
            uses_device = True
        if uses_device:
            if code in SEARCH_INTENTS:
                return device_search_precision(code, params, rule)
            if code in GEO_CONTENT_INTENTS and params.get("operation") != "share_current_location":
                return PolicyLabel(NOT_APPLICABLE, "content_without_current_location")
            return PolicyLabel(rule.tier, code, rule.tier == "精确", rule.notice, rule.mode)
        if code in ROUTE_INTENTS and all(source in fixed for source in sources):
            return PolicyLabel(NOT_APPLICABLE, "resolved_route_endpoints")
        if code not in ROUTE_INTENTS and any(source in fixed for source in sources):
            if code not in TICKET_INTENTS or sources[0] in fixed:
                return PolicyLabel(NOT_APPLICABLE, "resolved_without_device_location")
        if code in LOCAL_DEFAULTS:
            return PolicyLabel(rule.tier, "implicit_local_" + code)
        if code == "delivery.order":
            return PolicyLabel("精确", "delivery_address_required", True)
        if code in GEO_CONTENT_INTENTS | {"news.query", "news.play", "location.address"}:
            return PolicyLabel(NOT_APPLICABLE, "no_current_location_requested")
        return review("device_location_source_unresolved")

    namespace, _, native = code.partition(".")
    unrelated = (
        code in LOCATION_CONTROL or code in NON_LOCATION or code in REVIEWED_NON_LOCATION
        or code.startswith(NON_LOCATION_PREFIXES)
        or (namespace == "massive" and native in NON_LOCATION_MASSIVE)
        or (namespace == "cmpa" and CMPA_NON_LOCATION.fullmatch(native))
        or (namespace == "sgd" and native in SGD_NON_LOCATION)
        or (namespace == "smp2019" and native.partition(".")[0] in SMP2019_NON_LOCATION_DOMAINS)
    )
    if unrelated:
        return PolicyLabel(NOT_APPLICABLE, "known_non_location_intent")
    return review("unmapped_location_relevance")
