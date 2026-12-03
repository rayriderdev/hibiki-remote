/**
 * Builds the Anatomy isometric hardware figure ("響 · 藍牙語音與按鍵訊號測試台")
 * using the installed Anatomy iso-kit.mjs library (zero external dependencies).
 *
 * Outputs:
 *   - Standalone dark & light SVG previews (for visual QA)
 *   - Reusable JSON payload with inline SVG markup + exact screen-space motion
 *     vectors so 響－使用說明書.html animates buttons, plunger, HID bar, and dial
 *     needle smoothly along true isometric axes.
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const KIT_PATH = "C:/Users/53592/.gemini/config/plugins/anatomy/skills/anatomy/kit/iso-kit.mjs";
const k = await import(pathToFileURL(KIT_PATH).href);

const WIDTH = 680;
const HEIGHT = 420;

// ── World Dimensions (x, y on deck, z up) ──────────────────────────────────
const PLATE = { x: -148, y: -76, w: 296, d: 152, r: 9 };
const PLATE_H = 12;
const FOOT_H = 5;

const CRADLE = { x: -130, y: -52, w: 132, d: 84, r: 7 };
const CRADLE_H = 6;

const REMOTE = { x: -121, y: -36, w: 114, d: 52, r: 24 };
const REMOTE_Z = CRADLE_H;
const REMOTE_H = 10.5;
const REMOTE_TOP = REMOTE_Z + REMOTE_H;

const TOWER = { x: 22, y: -54, w: 108, d: 98, r: 7 };
const TOWER_H = 18;
const POST = [42, -18];
const POST_TOP = 96;
const CLAMP_Z = 75;

const DIAL = [94, -18];
const DIAL_R = 22;
const DIAL_Z = 72;
const DIAL_H = 10;
const DIAL_TOP = DIAL_Z + DIAL_H;

const PLUNGER_XY = [54, 16];
const PLUNGER_BASE_Z = TOWER_H + 3;

const KNOB_XY = [-10, 48];

const P = k.fitProjection(
  [
    ...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0),
    [POST[0], POST[1], POST_TOP + 6],
    [DIAL[0] + DIAL_R + 6, DIAL[1], DIAL_TOP + 4],
    [TOWER.x + TOWER.w, TOWER.y + TOWER.d, TOWER_H + 20],
  ],
  WIDTH,
  HEIGHT,
  { pad: 24, azimuth: 42 },
);

const at = (pt) => k.iso(pt, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (pts, style) => k.dotsSvg(pts, style);
const W = (pts, style) => k.wireSvg(at(pts[0]), at(pts[pts.length - 1]), { via: pts.slice(1, -1).map(at), ...style });
const byDepth = (pts) =>
  [...pts].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));

// ── 1. Base Surface Plate on 4 Depth-Sorted Feet ───────────────────────────
function buildBasePlate() {
  const out = [];
  out.push(`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`);
  for (const [x, y] of byDepth(k.corners(PLATE, 24))) {
    out.push(S(k.cylinder(x, y, 7.5, -PLATE_H - FOOT_H, 1.8, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.6, -PLATE_H - FOOT_H + 1.8, FOOT_H - 1.8, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5.5), 0, P), { tone: "lo" }));

  // 4 corner countersunk screws
  const screws = k.corners(PLATE, 11);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.3, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));

  // Front ruler strip with calibrated ticks
  const strip = { x: -124, y: PLATE.y + PLATE.d - 14, w: 248, d: 7, r: 1.2 };
  out.push(S(k.slabOf(strip, 0, 0.7, P, 3), { tone: "lo", crease: "none" }));
  const ticks = k.topTicks(strip.x + 5, strip.x + strip.w - 5, 4, 5, strip.y + 0.8, 0.7, [2.0, 3.8], P);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  out.push(D([at([strip.x + 2.2, strip.y + 3.5, 0.7]), at([strip.x + strip.w - 2.2, strip.y + 3.5, 0.7])], { size: 0.45 }));

  // Engraved serial plate (front-left)
  const nameplate = { x: -128, y: 40, w: 54, d: 16, r: 2 };
  out.push(S(k.slabOf(nameplate, 0, 0.9, P, 4), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(nameplate, 1.6), 0.9, P), { tone: "faint" }));
  out.push(k.faceTextSvg(k.topMatrix([nameplate.x + 27, nameplate.y + 10.5], 0.9, P, "x"), "HIBIKI-01", { size: 3.1, tone: "hi", anchor: "middle" }));
  out.push(D([at([nameplate.x + 3.2, nameplate.y + 8, 0.9]), at([nameplate.x + nameplate.w - 3.2, nameplate.y + 8, 0.9])], { size: 0.42 }));

  return out.join("");
}

// ── 2. Deck Signal Conduits (BLE Voice PCM Bus + HID Button Bus) ───────────
function buildSignalBuses() {
  const out = [];
  // Voice PCM trace (rear channel: cradle -> tower voice column)
  out.push(
    `<g data-part="busVoice">` +
      W([[2, -16, 0.4], [12, -16, 0.4], [12, -26, 0.4], [22, -26, 0.4]], { tone: "mid", flow: true }) +
    `</g>`,
  );
  // HID Button trace (front channel: cradle -> tower HID block)
  out.push(
    `<g data-part="busHid">` +
      W([[2, 10, 0.4], [12, 10, 0.4], [12, 24, 0.4], [22, 24, 0.4]], { tone: "mid", flow: true }) +
    `</g>`,
  );
  // Selector knob feedback trace
  out.push(
    W([[KNOB_XY[0] + 10, KNOB_XY[1], 0.4], [16, KNOB_XY[1], 0.4], [16, 36, 0.4], [22, 36, 0.4]], { tone: "lo" }),
  );
  return out.join("");
}

// ── 3. Remote Cradle & Sculpted Google TV G9N9N Remote ─────────────────────
function buildRemoteAssembly() {
  const out = [];
  // Machined cradle bed
  out.push(`<path class="iso-halo" d="${k.haloOf(k.insetPlan(CRADLE, 2), 0.5, 2, P)}" style="filter:blur(5px)"/>`);
  out.push(S(k.slabOf(CRADLE, 0, CRADLE_H, P, 6, 0.8), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(CRADLE, 3.5), CRADLE_H, P), { tone: "faint" }));

  // 4 cradle corner retention posts
  for (const [x, y] of byDepth(k.corners(CRADLE, 8))) {
    out.push(S(k.cylinder(x, y, 2.2, CRADLE_H, 2.4, P, 18), { tone: "mid" }));
    out.push(D([at([x, y, CRADLE_H + 2.4])], { size: 0.4 }));
  }

  // Rear cradle connector block (bridges into signal traces)
  out.push(S(k.slabOf({ x: CRADLE.x + CRADLE.w - 4, y: -22, w: 7, d: 38, r: 1.5 }, 0, CRADLE_H + 2, P, 3, 0.4), { tone: "mid" }));
  out.push(D([at([CRADLE.x + CRADLE.w - 0.5, -15, CRADLE_H + 2]), at([CRADLE.x + CRADLE.w - 0.5, 9, CRADLE_H + 2])], { size: 0.45, tone: "hi" }));

  // Sculpted Google TV G9N9N Remote Body
  out.push(`<path class="iso-halo" d="${k.haloOf(k.insetPlan(REMOTE, 3), REMOTE_Z, 1, P)}" style="filter:blur(4px)"/>`);
  out.push(S(k.slabOf(REMOTE, REMOTE_Z, REMOTE_H, P, 12, 1.8), { tone: "hi", crease: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(REMOTE, 3.2), REMOTE_TOP, P, 12), { tone: "faint" }));

  // Side volume rocker (near front edge of G9N9N)
  const rocker = { x: -72, y: REMOTE.y + REMOTE.d - 1.2, w: 22, d: 3.4, r: 1.2 };
  out.push(S(k.slabOf(rocker, REMOTE_Z + 3, 4.2, P, 3, 0.4), { tone: "mid" }));
  out.push(L(k.lineOnTop([rocker.x + 11, rocker.y], [rocker.x + 11, rocker.y + rocker.d], REMOTE_Z + 7.2, P), { tone: "lo" }));

  // Circular D-Pad ring + Raised OK Dome (left head of remote)
  const DPAD = [-94, -10];
  out.push(S(k.cylinder(DPAD[0], DPAD[1], 16.5, REMOTE_TOP, 2.2, P, 48, 0.5), { tone: "mid" }));
  out.push(L(k.ring(DPAD[0], DPAD[1], 14.5, REMOTE_TOP + 2.2, P, 40), { tone: "faint" }));
  // D-pad directional tactile pips
  out.push(
    D(
      [
        at([DPAD[0], DPAD[1] - 12.2, REMOTE_TOP + 2.2]),
        at([DPAD[0], DPAD[1] + 12.2, REMOTE_TOP + 2.2]),
        at([DPAD[0] - 12.2, DPAD[1], REMOTE_TOP + 2.2]),
        at([DPAD[0] + 12.2, DPAD[1], REMOTE_TOP + 2.2]),
      ],
      { size: 0.65, tone: "hi" },
    ),
  );
  // Center OK button (lit accent when Shift-lock / D-pad active)
  out.push(
    `<g data-part="btnDpad">` +
      S(k.cylinder(DPAD[0], DPAD[1], 7.4, REMOTE_TOP + 2.2, 2.0, P, 32, 0.4), { tone: "hi" }) +
    `</g>`,
  );

  // 2x4 Physical G9N9N Tactile Button Grid (sorted back-to-front by depth!)
  const buttons = [
    // Col 1: Back (rear) & Voice/Mic (front)
    { id: "btnBack", x: -64, y: -20, r: 5.2, h: 2.8, lit: false },
    { id: "btnVoice", x: -64, y: 0, r: 5.8, h: 3.6, lit: true },
    // Col 2: Home (rear) & Mute/Edit (front)
    { id: "btnHome", x: -49, y: -20, r: 5.2, h: 2.8, lit: false },
    { id: "btnMute", x: -49, y: 0, r: 5.4, h: 3.2, lit: false },
    // Col 3: YT/Select (rear) & NF/Macro (front)
    { id: "btnYt", x: -34, y: -20, r: 5.4, h: 3.2, lit: false },
    { id: "btnNf", x: -34, y: 0, r: 5.2, h: 2.8, lit: false },
    // Col 4: Power/Esc (rear) & Input (front)
    { id: "btnPower", x: -20, y: -20, r: 4.5, h: 2.5, lit: false },
    { id: "btnInput", x: -20, y: 0, r: 4.5, h: 2.5, lit: false },
  ].sort((a, b) => k.depthOf([a.x, a.y, REMOTE_TOP], P) - k.depthOf([b.x, b.y, REMOTE_TOP], P));

  for (const b of buttons) {
    // Bezel seat ring on remote top
    out.push(L(k.ring(b.x, b.y, b.r + 0.9, REMOTE_TOP, P, 24), { tone: "lo" }));
    // Moving button plunger wrapped in <g data-part="...">
    out.push(
      `<g data-part="${b.id}" data-interactive="true">` +
        S(k.cylinder(b.x, b.y, b.r, REMOTE_TOP, b.h, P, 28, 0.45), { tone: b.lit ? "hi" : "mid", lit: b.lit }) +
        (b.id === "btnVoice"
          ? D([at([b.x, b.y, REMOTE_TOP + b.h])], { size: 0.75, tone: "hi" })
          : "") +
      `</g>`,
    );
  }

  // Mic pinhole + BLE LED dot near top of remote
  out.push(D([at([-112, -10, REMOTE_TOP]), at([-11, -10, REMOTE_TOP])], { size: 0.55, tone: "hi" }));

  return out.join("");
}

// ── 4. Front Knurled Rotary Mode Selector Knob ─────────────────────────────
function buildModeKnob() {
  const out = [];
  const sub = { x: KNOB_XY[0] - 14, y: KNOB_XY[1] - 11, w: 28, d: 22, r: 4 };
  out.push(S(k.slabOf(sub, 0, 2.4, P, 4, 0.4), { tone: "mid" }));
  out.push(D(k.corners(sub, 3).map(([x, y]) => at([x, y, 2.4])), { size: 0.38 }));
  out.push(S(k.cylinder(KNOB_XY[0], KNOB_XY[1], 7.6, 2.4, 5.2, P, 36, 0.4), { tone: "hi" }));
  out.push(L(k.knurl(KNOB_XY[0], KNOB_XY[1], 7.6, 2.4, 7.6, 40, P), { tone: "lo" }));
  out.push(L(k.lineOnTop([KNOB_XY[0], KNOB_XY[1]], [KNOB_XY[0] + 6.4, KNOB_XY[1]], 7.6, P), { tone: "lit" }));
  out.push(D([at([KNOB_XY[0], KNOB_XY[1], 7.6])], { size: 0.5, tone: "hi" }));
  return out.join("");
}

// ── 5. Right Receiver Tower, HID Carriage, Voice Plunger & Dial Gauge ──────
function buildReceiverTower() {
  const out = [];
  // Main receiver chassis (2-tier beveled housing)
  out.push(`<path class="iso-halo" d="${k.haloOf(k.insetPlan(TOWER, 2), 0.5, 4, P)}" style="filter:blur(6px)"/>`);
  out.push(S(k.slabOf(TOWER, 0, 10, P, 6, 0.9), { tone: "mid" }));
  out.push(S(k.slabOf(k.insetPlan(TOWER, 1.4), 10, TOWER_H - 10, P, 6, 0.9), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(TOWER, 4.5), TOWER_H, P), { tone: "faint" }));
  out.push(D(k.corners(k.insetPlan(TOWER, 1.4), 6).map(([x, y]) => at([x, y, TOWER_H])), { size: 0.45 }));

  // Front HID Channel Rail & 3 Output Blocks (SendInput / WinUHid / DPAPI)
  const hidRail = { x: 74, y: 8, w: 46, d: 31, r: 2.5 };
  out.push(S(k.slabOf(hidRail, TOWER_H, 2.2, P, 3, 0.3), { tone: "lo" }));
  // 3 stepped static status blocks
  [0, 1, 2].forEach((i) => {
    const blk = { x: 78 + i * 13.5, y: 11, w: 10.5, d: 15, r: 1.5 };
    out.push(S(k.slabOf(blk, TOWER_H + 2.2, 4 + i * 2.5, P, 3, 0.35), { tone: i === 1 ? "hi" : "mid" }));
  });
  // Dedicated front guide groove + animated HID slide carriage
  out.push(L(k.lineOnTop([77, 32.5], [117, 32.5], TOWER_H + 2.2, P), { tone: "faint" }));
  const hidSlider = { x: 78, y: 30, w: 10.5, d: 5.5, r: 1.2 };
  out.push(
    `<g data-part="hidBar">` +
      S(k.slabOf(hidSlider, TOWER_H + 2.2, 4.4, P, 3, 0.35), { tone: "hi", lit: true }) +
    `</g>`,
  );

  // Rear Stanchion Post + Collar + Clamp + Knurled Thumbscrew
  out.push(S(k.cylinder(POST[0], POST[1], 5.6, TOWER_H, 4.2, P, 28), { tone: "mid" }));
  out.push(S(k.cylinder(POST[0], POST[1], 3.4, TOWER_H + 4.2, CLAMP_Z - 4 - TOWER_H - 4.2, P, 28), { tone: "mid", crease: "none" }));
  out.push(L([44, 62].map((z) => k.sideArc(POST[0], POST[1], 3.4, z, P, 16)).join(""), { tone: "faint" }));

  const clamp = { x: POST[0] - 7.5, y: POST[1] - 7.5, w: 15, d: 15, r: 2.6 };
  out.push(S(k.slabOf(clamp, CLAMP_Z - 4, 12, P, 4, 0.6), { tone: "mid" }));
  out.push(S(k.cylinder(POST[0], POST[1], 3.4, CLAMP_Z + 8, POST_TOP - CLAMP_Z - 8, P, 28), { tone: "mid", crease: "none" }));
  out.push(S(k.cylinder(POST[0], POST[1], 4.2, POST_TOP, 2.2, P, 28), { tone: "mid" }));

  // Horizontal arm from clamp to dial gauge
  const arm = { x: POST[0] + 7.5, y: POST[1] - 3.2, w: DIAL[0] - DIAL_R - POST[0] - 5, d: 6.4, r: 2 };
  out.push(S(k.slabOf(arm, CLAMP_Z, 4.2, P, 4, 0.5), { tone: "mid" }));
  out.push(D([at([arm.x + 4, POST[1], CLAMP_Z + 4.2]), at([arm.x + arm.w - 4, POST[1], CLAMP_Z + 4.2])], { size: 0.45 }));

  // Knurled thumbscrew on clamp
  const thumb = [clamp.x + 7.5, clamp.y + clamp.d + 3.2];
  out.push(S(k.slabOf({ x: thumb[0] - 1.5, y: clamp.y + clamp.d, w: 3, d: 3.2, r: 0.8 }, CLAMP_Z + 1, 4, P, 2), { tone: "mid", crease: "none" }));
  out.push(S(k.cylinder(thumb[0], thumb[1] + 1.4, 2.8, CLAMP_Z, 6, P, 20), { tone: "mid" }));
  out.push(L(k.knurl(thumb[0], thumb[1] + 1.4, 2.8, CLAMP_Z, CLAMP_Z + 6, 18, P), { tone: "lo" }));

  // Voice PCM Buffer Column: guide seat + grounded plunger shaft + coil + lit cap
  const [px, py] = PLUNGER_XY;
  out.push(S(k.cylinder(px, py, 10.5, TOWER_H, 3.2, P, 32, 0.4), { tone: "mid" }));
  out.push(S(k.cylinder(px, py, 6.4, TOWER_H + 3.2, 2.4, P, 28, 0.3), { tone: "mid" }));
  out.push(L(k.ring(px, py, 8.6, TOWER_H + 3.2, P, 28), { tone: "lo" }));
  // Grounded Audio Buffer Plunger (shaft seats cleanly inside collar at rest and rises smoothly)
  out.push(
    `<g data-part="plunger">` +
      S(k.cylinder(px, py, 3.2, PLUNGER_BASE_Z + 1.5, 19, P, 24, 0.3), { tone: "hi", lit: true }) +
      L([PLUNGER_BASE_Z + 6, PLUNGER_BASE_Z + 10, PLUNGER_BASE_Z + 14].map((z) => k.sideArc(px, py, 3.2, z, P, 16)).join(""), { tone: "lo" }) +
      S(k.cylinder(px, py, 8.2, PLUNGER_BASE_Z + 20.5, 5.2, P, 32, 0.5), { tone: "hi", lit: true }) +
      L(k.ring(px, py, 5.8, PLUNGER_BASE_Z + 25.7, P, 24), { tone: "lo" }) +
    `</g>`,
  );

  // Precision Circular Voice Telemetry Dial Gauge
  const [dx, dy] = DIAL;
  out.push(S(k.cylinder(dx, dy, 3.2, TOWER_H, DIAL_Z - TOWER_H, P, 24), { tone: "mid", crease: "none" }));
  out.push(L([36, 54].map((z) => k.sideArc(dx, dy, 3.2, z, P, 14)).join(""), { tone: "faint" }));
  out.push(S(k.cylinder(dx, dy, DIAL_R, DIAL_Z, DIAL_H, P, 64, 0.9), { tone: "hi", crease: "lo" }));
  out.push(L(k.knurl(dx, dy, DIAL_R, DIAL_TOP - 3.6, DIAL_TOP, 88, P, 0.3), { tone: "lo" }));
  out.push(L(k.sideArc(dx, dy, DIAL_R, DIAL_TOP - 3.6, P, 40), { tone: "faint" }));
  out.push(L(k.ring(dx, dy, DIAL_R - 2.4, DIAL_TOP, P, 64), { tone: "lo" }));
  const dTicks = k.radialTicks(dx, dy, DIAL_R - 3.2, 48, 6, DIAL_TOP, [1.4, 3.0], P);
  out.push(L(dTicks.minor, { tone: "lo" }), L(dTicks.major, { tone: "mid" }));
  // Side crown knob on dial
  out.push(S(k.slabOf({ x: dx + DIAL_R - 1, y: dy - 2.4, w: 5.2, d: 4.8, r: 1.2 }, DIAL_Z + 2, 5, P, 3), { tone: "mid" }));
  out.push(S(k.slabOf({ x: dx + DIAL_R + 3.8, y: dy - 3.2, w: 2.6, d: 6.4, r: 1.2 }, DIAL_Z + 1.2, 6.6, P, 3), { tone: "mid" }));
  out.push(L(k.ring(dx, dy, 1.8, DIAL_TOP, P, 18), { tone: "mid" }));
  out.push(k.faceTextSvg(k.topMatrix([dx, dy + 9.5], DIAL_TOP, P, "x"), "16kHz", { size: 2.5, tone: "lo", anchor: "middle" }));

  return out.join("");
}

function needlePath(turn) {
  const angle = -Math.PI * 0.65 + turn * Math.PI * 1.3;
  const [x, y] = DIAL;
  return k.lineOnTop(
    [x - Math.sin(angle) * 3.8, y + Math.cos(angle) * 3.8],
    [x + Math.sin(angle) * (DIAL_R - 4.4), y - Math.cos(angle) * (DIAL_R - 4.4)],
    DIAL_TOP + 0.25,
    P,
  );
}

// Precompute needle keyframes (0..1 in 40 smooth steps) and axis vectors for zero-dependency JS playback
const NEEDLE_STEPS = Array.from({ length: 41 }, (_, i) => needlePath(i / 40));
const ORIGIN = at([0, 0, 0]);
const Z_UNIT = [at([0, 0, 1])[0] - ORIGIN[0], at([0, 0, 1])[1] - ORIGIN[1]];
const X_UNIT = [at([1, 0, 0])[0] - ORIGIN[0], at([1, 0, 0])[1] - ORIGIN[1]];

const figureBody = [
  buildBasePlate(),
  buildSignalBuses(),
  buildRemoteAssembly(),
  buildModeKnob(),
  buildReceiverTower(),
  `<path data-part="needle" class="iso-line" data-tone="lit" data-free="start" d="${NEEDLE_STEPS[4]}" style="stroke-width:1.25"/>`,
];

const inlineSvg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label: "響（Hibiki-Remote）等角實體訊號測試台：左側為 Google TV G9N9N 藍牙遙控器與精密底座，中央為 BLE 語音與 HID 按鍵雙訊號通道與滾花旋鈕，右側為 16kHz 語音緩衝柱塞與指針訊號錶。",
  body: figureBody,
});

// Output to scratch for inspection and manual embedding
const OUT_DIR = "C:/Users/53592/.gemini/antigravity/brain/c99cd7a9-4b63-4076-8061-cd5135027506/scratch";
mkdirSync(OUT_DIR, { recursive: true });

// Standalone dark & light SVG for QtSvg visual QA
const CUSTOM_DARK_CSS = `
.iso{--anatomy-card:#120B26;--anatomy-paper:#120B26;--anatomy-face:#231548;--anatomy-top:#221545;--anatomy-shade-0:#0E081F;--anatomy-shade-1:#140C2A;--anatomy-shade-2:#1A1136;--anatomy-shade-3:#1F1540;--anatomy-lit-top:#361E70;--anatomy-lit-shade:#261652;--anatomy-hi:#EFE6FF;--anatomy-mid:#8E78BE;--anatomy-lo:#4C397C;--anatomy-faint:#2E1F54;--anatomy-lit:#22D3EE;--anatomy-halo:#05020F;--anatomy-halo-opacity:.85;--anatomy-dot:#D8B4FE;--anatomy-weight:.65px;}
`;
const CUSTOM_LIGHT_CSS = `
.iso{--anatomy-card:#F7F5FC;--anatomy-paper:#F7F5FC;--anatomy-face:#FFFFFF;--anatomy-top:#FFFFFF;--anatomy-shade-0:#DDD5EE;--anatomy-shade-1:#E6E0F4;--anatomy-shade-2:#EFEBF9;--anatomy-shade-3:#F6F4FC;--anatomy-lit-top:#FFFFFF;--anatomy-lit-shade:#EAE0FF;--anatomy-hi:#1E1B2E;--anatomy-mid:#7A6D9F;--anatomy-lo:#BCB2D6;--anatomy-faint:#DFD9EE;--anatomy-lit:#6D28D9;--anatomy-halo:#8A7BB0;--anatomy-halo-opacity:.28;--anatomy-dot:#4C1D95;--anatomy-weight:.65px;}
`;

const wrapStandalone = (css, bg) =>
  inlineSvg
    .replace('class="iso-svg"', 'class="iso-svg iso"')
    .replace(">", `><style>${k.ISO_CSS}${css}</style><rect width="${WIDTH}" height="${HEIGHT}" fill="${bg}"/>`);

const darkStandalone = wrapStandalone(CUSTOM_DARK_CSS, "#120B26");
const lightStandalone = wrapStandalone(CUSTOM_LIGHT_CSS, "#F7F5FC");

writeFileSync(join(OUT_DIR, "anatomy_rig_dark.svg"), darkStandalone, "utf8");
writeFileSync(join(OUT_DIR, "anatomy_rig_light.svg"), lightStandalone, "utf8");
writeFileSync(
  join(OUT_DIR, "anatomy_rig_payload.json"),
  JSON.stringify({
    width: WIDTH,
    height: HEIGHT,
    svg: inlineSvg,
    zUnit: Z_UNIT,
    xUnit: X_UNIT,
    needleSteps: NEEDLE_STEPS,
  }),
  "utf8",
);

console.log(
  `ANATOMY_RIG_BUILT_OK svg_bytes=${inlineSvg.length} paths=${(inlineSvg.match(/<path /g) || []).length} zUnit=[${Z_UNIT.map((n) => n.toFixed(3)).join(",")}] xUnit=[${X_UNIT.map((n) => n.toFixed(3)).join(",")}]`,
);
