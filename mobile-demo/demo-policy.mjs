import { cases, cityFixtures, locations } from "./fixtures.mjs";
import { normalize, predict, applyPolicy } from "./logic.mjs";
import { roundedCoordinate, s2Cell, traditionalGrid } from "./android.mjs";

const fixtures = Object.fromEntries(cases.map(item => [item.id, item]));
export const rawPoint = Object.freeze({
  latitude: locations.shenzhen.latitude,
  longitude: locations.shenzhen.longitude,
});
export const scenes = {
  weather: {
    fixture: fixtures.weather,
    user: "我这边今天天气怎么样？",
    purpose: "天气查询只需要知道设备所在城市。",
    reply: "我会按深圳市查询天气。",
  },
  nearby: {
    fixture: fixtures.nearby,
    user: "帮我找一下附近的咖啡店。",
    purpose: "推荐附近选项，按大致区域搜索即可。",
    reply: "我会按返回的位置范围搜索附近的咖啡店。",
  },
  navigation: {
    fixture: fixtures.navigation,
    user: "从我这儿导航到深圳图书馆。",
    purpose: "实时导航需要用当前位置作为准确起点。",
    reply: "已获得导航起点，可以开始规划路线。",
  },
  fixed: {
    fixture: { ...fixtures["weather-named"], slots: { loc: "杭州市" } },
    user: "查一下杭州今天的天气。",
    purpose: "用户明确指定杭州，天气应用可直接使用该城市。",
    reply: "我会直接按你指定的杭州市查询天气。",
  },
};

function coords(point) {
  return {
    latitude: roundedCoordinate(point.latitude),
    longitude: roundedCoordinate(point.longitude),
  };
}

export const systemResponse = permission => {
  if (permission === "denied") return { status: "location_permission_denied" };
  if (permission === "approximate") {
    return { type: "approximate_location", ...coords(traditionalGrid(rawPoint)), crs: "WGS84" };
  }
  return { type: "device_location", ...rawPoint, crs: "WGS84" };
};

export function replyForScene(id, protection, permission) {
  const scene = scenes[id];
  if (!scene || !["granted", "approximate", "denied"].includes(permission)) throw new Error("未知演示设置");
  const input = normalize(scene.fixture.intent, scene.fixture.slots);
  const prediction = predict(input);
  const request = {
    tool: "getCurrentLocation",
    requestedPrecision: "精确",
    intent: input.intent,
    slots: scene.fixture.slots,
  };
  const system = systemResponse(permission);
  const labels = {
    location_permission_denied: ["系统拒绝定位", "当前模拟授权为拒绝，定位服务无法交付坐标。"],
    location_not_applicable: ["无需调用本机定位", "用户已指定查询城市，定位保护拦截这次额外的位置请求。"],
    precise_location_permission_required: ["精确定位未获授权", "导航需要精确起点。当前仅允许模糊定位，等待用户授权。"],
    needs_review: ["待复核", "当前场景尚无经过核对的位置策略。"],
    precision_needs_review: ["等待精度确认", "模型与规则的精度判断不一致。"],
  };
  let payload = system;
  let geometry = null;
  if (protection) {
    // Use the project's model and reference policy for the decision. The demo's
    // regional output uses the same fixed Level 11 as the HAP's default.
    const source = permission === "approximate" ? system : rawPoint;
    geometry = permission === "denied" ? null : s2Cell(source, 11);
    const result = applyPolicy(prediction, rawPoint.latitude, rawPoint.longitude, permission, "shenzhen", false, {
      method: "android_s2",
      comparison: { level: 11, s2: geometry?.center },
    });
    payload = result.payload;
    if (payload.type === "grid_center") {
      payload = { type: "grid_center", ...coords(geometry.center), s2Level: 11, crs: "WGS84" };
    }
  }

  let tier, title, detail, reason, mapCaption;
  if (payload.status) {
    tier = "blocked";
    [title, reason] = labels[payload.status] ?? labels.needs_review;
    detail = "本次响应没有坐标或城市字段。";
    mapCaption = "无位置返回";
  } else if (payload.type === "city") {
    tier = "city";
    title = payload.city;
    detail = "只交付城市名和城市标识。";
    reason = "查询本地天气只需要城市，定位保护从响应中省略经纬度。";
    mapCaption = "城市级 · 深圳市";
  } else {
    const area = payload.type === "grid_center";
    const approximate = payload.type === "approximate_location";
    tier = area || approximate ? "region" : "exact";
    title = area ? "S2 网格中心" : approximate ? "系统模糊坐标" : "精确经纬度";
    detail = `${payload.latitude.toFixed(6)}° N · ${payload.longitude.toFixed(6)}° E`;
    reason = protection
      ? area ? "查找附近咖啡店使用 S2 Level 11 网格中心，降低本机位置精度。"
        : "实时导航需要准确起点，且系统允许精确定位，定位保护保留原始坐标。"
      : "保护关闭，定位工具直接接收模拟系统授权允许的位置结果。";
    mapCaption = area ? "区域级 · S2 Level 11" : approximate ? "系统模糊点" : "精确定位点";
  }

  const agentReply = payload.status && payload.status !== "location_not_applicable"
    ? `定位未交付。${reason}` : scene.reply;
  return { scene, request, prediction, payload, system, geometry, tier, title, detail, reason, mapCaption, agentReply };
}

export const cityCenter = cityFixtures.shenzhen;
