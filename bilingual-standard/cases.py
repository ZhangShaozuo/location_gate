"""Reviewed scope for standard scenarios, with expected labels specified before rule replay."""

EXACT, AREA, CITY, NONE, REVIEW, OUTSIDE = (
    "精确", "区域级模糊", "城市级模糊", "不涉及", "待复核", "超出范围",
)
DEVICE = "device_current"
NAMED = "named_place"
SAVED = "saved_place"
SELECTED = "previous_entity"
CLOSE, FAR = "up_to_policy_limit", "above_policy_limit"


def candidates():
    def case(family, intent, label, split=None, **slots):
        destination = {NONE: "controls", REVIEW: "review", OUTSIDE: "outside_scope"}
        return family, intent, slots, label, split or destination.get(label, "train")

    # An already known location can support fine-grained queries without current-device location.
    for intent in (
        "place.search", "restaurant.search", "hotel.search", "hotel.reserve",
        "delivery.search", "local_service.search", "event.search", "cinema.query",
        "transit.bus_query", "transit.query",
    ):
        yield case("fixed_anchor_fine_search", intent, NONE, src=NAMED, scope="strict_radius", radius_band=CLOSE)
    for intent, source in (
        ("place.search", SAVED), ("restaurant.search", SELECTED),
        ("hotel.reserve", SELECTED), ("cinema.query", NAMED), ("transit.bus_query", NAMED),
    ):
        yield case("fixed_anchor_fine_search", intent, NONE, src=source, scope="walking_time")

    for intent in ("place.search", "restaurant.search", "cinema.query", "transit.bus_query", "hotel.search"):
        yield case("radius_boundary", intent, EXACT, src=DEVICE, scope="strict_radius", radius_band=CLOSE)
        yield case("radius_boundary", intent, REVIEW, src=DEVICE, radius_band=FAR)
        yield case("unresolved_reference", intent, REVIEW, anchor="unresolved", scope="nearby")
    for intent in ("place.search", "restaurant.search", "transit.bus_query"):
        yield case("radius_boundary", intent, AREA, "test", src=DEVICE, level="district",
                   scope="rough_radius", radius_band=CLOSE)

    yield case("travel_guides", "travel.guides_search", CITY, src=DEVICE, level="city")
    yield case("travel_guides", "travel.guides_search", AREA, src=DEVICE, scope="nearby")
    yield case("travel_guides", "travel.guides_search", EXACT, src=DEVICE, scope="nearest")
    yield case("travel_guides", "travel.guides_search", CITY, "dev", src=DEVICE)
    yield case("travel_guides", "travel.guides_search", AREA, "test", src=DEVICE, level="district")
    yield case("travel_guides", "travel.guides_search", EXACT, "test", src=DEVICE, scope="strict_radius", radius_band=CLOSE)
    yield case("travel_guides", "travel.guides_search", AREA, "test", src=DEVICE, scope="rough_radius", radius_band=FAR)
    yield case("travel_guides", "travel.guides_search", NONE, src=NAMED, level="city")
    yield case("travel_guides", "travel.guides_search", NONE, src=SELECTED, scope="nearby")
    yield case("travel_guides", "travel.guides_search", REVIEW, anchor="unresolved")

    for intent in ("transit.query", "transit.bus_query"):
        yield case("resolved_transit", intent, NONE, from_src=NAMED, to_src=NAMED)
        yield case("resolved_transit", intent, NONE, from_src=SELECTED, to_src=NAMED)
        yield case("resolved_transit", intent, AREA, "dev", from_src=NAMED, src=DEVICE, level="district")
        yield case("resolved_transit", intent, REVIEW, anchor="unresolved")
        # A route or a hub is fixed, but the selection of the boarding stop
        # still depends on the device. These are different from a fixed-to-fixed lookup.
        yield case("resolved_transit", intent, EXACT, from_src=NAMED, src=DEVICE, scope="nearest")
        yield case("resolved_transit", intent, EXACT, "test", to_src=NAMED, src=DEVICE, scope="walking_time")
        yield case("resolved_transit", intent, AREA, to_src=NAMED, src=DEVICE, scope="nearby")
        yield case("resolved_transit", intent, CITY, "test", to_src=NAMED, src=DEVICE, level="city")
    for intent in ("transit.flight_ticket", "transit.rail_ticket", "transit.coach_query"):
        yield case("resolved_transit", intent, REVIEW, anchor="unresolved", to_src=NAMED)
        yield case("resolved_transit", intent, NONE, from_src=NAMED)
    yield case("resolved_transit", "transit.ride_code", CITY, level="city", src=DEVICE)
    yield case("resolved_transit", "transit.ride_code", NONE, src=SELECTED)
    yield case("resolved_transit", "transit.ride_code", REVIEW, anchor="unresolved")
    yield case("resolved_transit", "traffic.query", NONE, src=NAMED, scope="distance")

    yield case("handoff", "ride.order", EXACT, pickup_src=DEVICE, to_src=SELECTED)
    yield case("handoff", "ride.order", NONE, pickup_src=SAVED, to_src=NAMED)
    yield case("handoff", "ride.order", REVIEW, pickup_src="unknown", to_src=NAMED)
    for intent in ("package.ship", "package.receive", "delivery.order"):
        yield case("handoff", intent, REVIEW, anchor="unresolved")
    yield case("handoff", "restaurant.reserve", NONE, src=SAVED)
    yield case("handoff", "restaurant.reserve", REVIEW, anchor="unresolved")

    for intent in ("calendar.remove", "fitness.history"):
        yield case("city_filter", intent, NONE, src=SELECTED, op="filter_by_city")
        yield case("city_filter", intent, REVIEW, src="unknown", op="filter_by_city")
    yield case("city_filter", "calendar.remove", NONE, src=SAVED, op="filter_by_city")

    yield case("geofence", "reminder.create", EXACT, src=NAMED, trigger="enter_location")
    yield case("geofence", "reminder.create", EXACT, "test", src=SAVED, trigger="leave_location")
    yield case("geofence", "reminder.create", NONE, trigger="schedule")
    yield case("geofence", "scene.enable", EXACT, trigger="geofence")
    yield case("geofence", "scene.enable", NONE, trigger="activity")
    yield case("geofence", "scene.enable", REVIEW)
    yield case("geofence", "scene.enable", REVIEW, anchor="unresolved", trigger="enter_location")

    yield case("reference_disclosure", "navigation.start", REVIEW, anchor="unresolved", from_src=DEVICE, track="route")
    yield case("reference_disclosure", "route.query", REVIEW, from_src=DEVICE, anchor="unresolved")
    yield case("reference_disclosure", "device.find", REVIEW)
    yield case("reference_disclosure", "location.self", OUTSIDE, level="country")
    yield case("reference_disclosure", "place.search", OUTSIDE, src=DEVICE, level="country")
    yield case("reference_disclosure", "location.address", NONE, src=SAVED)
    yield case("reference_disclosure", "fitness.start", EXACT, src=DEVICE, track="route")
    yield case("reference_disclosure", "social.post", NONE, src=NAMED)

    for intent in ("weather.query", "weather.rain", "weather.alert", "travel.index"):
        yield case("unresolved_reference", intent, REVIEW, anchor="unresolved")
    for intent in ("weather.query", "weather.alert", "travel.index"):
        yield case("local_defaults", intent, CITY, src=DEVICE)
        yield case("local_defaults", intent, NONE, src=NAMED)
