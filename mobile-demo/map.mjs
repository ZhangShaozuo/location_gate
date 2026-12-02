import { cityCenter, rawPoint } from "./demo-policy.mjs";

const inset = 16;
const colors = { city: "#81efbc", region: "#c4a2ff", exact: "#ffc188", blocked: "#ffa3b6" };

function path(ctx, points, close = false) {
  ctx.beginPath();
  points.forEach(([x, y], i) => i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
  if (close) ctx.closePath();
}

function stroke(ctx, points, color, width) {
  path(ctx, points);
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}

function basemap(ctx, w, h) {
  ctx.fillStyle = "#204746";
  ctx.fillRect(0, 0, w, h);
  const coast = [[0,0],[w,0],[w,h*.3],[w*.79,h*.58],[w*.76,h*.72],
    [w*.69,h*.82],[w*.5,h*.77],[w*.38,h*.9],[w*.22,h],[0,h]];
  path(ctx, coast, true);
  ctx.fillStyle = "#294d46";
  ctx.fill();
  ctx.save();
  ctx.clip();
  for (let j = -3; j < 14; j++) {
    const x = j * Math.max(17, w / 11);
    stroke(ctx, [[x, -10], [x + w * .11,h*.36], [x + w*.34,h+10]], "#486158", 1.1);
  }
  for (let j = -2; j < 12; j++) {
    const y = j * h / 8;
    stroke(ctx, [[-5,y], [w * .48,y-h*.19], [w+5,y-h*.26]], "#497268", 1);
  }
  stroke(ctx, [[-5,h*.55],[w*.35,h*.65],[w*.62,h*.51],[w+5,h*.21]], "#688075", 2.8);
  stroke(ctx, [[w*.18,-5],[w*.21,h*.3],[w*.53,h*.7],[w*.57,h+5]], "#628477", 2.6);
  ctx.restore();
  const water = ctx.createLinearGradient(0,h,w,h*.15);
  water.addColorStop(0,"#103b49");
  water.addColorStop(1,"#19485a");
  path(ctx, coast.slice(2).concat([[w,h]]), true);
  ctx.fillStyle = water;
  ctx.fill();
  stroke(ctx, coast.slice(2, -1), "#527d76", 1);
}

function dot(ctx, x, y, color) {
  ctx.beginPath();
  ctx.arc(x, y, 13, 0, Math.PI * 2);
  ctx.fillStyle = color + "40";
  ctx.fill();
  ctx.beginPath();
  ctx.arc(x, y, 5, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = "#fff";
  ctx.stroke();
}

export function paintMap(canvas, result) {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  const scale = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(w * scale);
  canvas.height = Math.round(h * scale);
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.setTransform(scale,0,0,scale,0,0);
  basemap(ctx,w,h);
  const marker = ([x,y]) => [Math.max(inset,Math.min(w-inset,x)), Math.max(inset,Math.min(h-inset,y))];
  const unit = Math.min(w,h) * 6.2;
  const project = p => [w*.48 + (p.longitude-rawPoint.longitude)*unit, h*.48 - (p.latitude-rawPoint.latitude)*unit];
  const color = colors[result.tier];
  if (result.tier === "city") {
    const [x,y] = project(cityCenter);
    ctx.beginPath();
    ctx.arc(x,y,Math.min(w,h)*.32,0,Math.PI*2);
    ctx.fillStyle = color+"28";
    ctx.fill();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5,4]);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#dbffed";
    ctx.font = "600 17px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("深圳市",x,y+4);
    return;
  }
  if (result.tier === "blocked") {
    ctx.fillStyle = "#142c32ab";
    ctx.fillRect(0,0,w,h);
    const x = w*.5, y = h*.46;
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(x,y,23,0,Math.PI*2);
    ctx.moveTo(x-16,y+16);
    ctx.lineTo(x+16,y-16);
    ctx.stroke();
    return;
  }
  if (result.payload.type === "grid_center") {
    path(ctx,result.geometry.corners.map(project),true);
    ctx.fillStyle = color+"44";
    ctx.fill();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.stroke();
  }
  dot(ctx,...marker(project(result.payload)),color);
}
