/**
 * Integrates:
 *   1. Anatomy Interactive Isometric Signal Bench (Fig 01, from anatomy_rig_payload.json)
 *   2. Visual Pairing Key-Combo Diagrams (G9N9N + Xiaomi RC003)
 *   3. Interactive Physical Remote Button Callout Board (G9N9N 15-key + RC003 13-key)
 *   4. Gesture Timing Diagram (Single / Double / Long press)
 *   5. Illustrated Keystroke Storyboards (Text Selection Mode & Voice Edit Last Sentence)
 *
 * Updates 響－使用說明書.html and syncs to docs/index.html & docs/響－使用說明書.html.
 */
import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const REPO = "C:/Users/53592/.gemini/antigravity/scratch/MoteDeck";
const SCRATCH = "C:/Users/53592/.gemini/antigravity/brain/c99cd7a9-4b63-4076-8061-cd5135027506/scratch";
const KIT_PATH = "C:/Users/53592/.gemini/config/plugins/anatomy/skills/anatomy/kit/iso-kit.mjs";
const k = await import(pathToFileURL(KIT_PATH).href);

const rig = JSON.parse(readFileSync(join(SCRATCH, "anatomy_rig_payload.json"), "utf8"));
const MANUAL_PATH = join(REPO, "響－使用說明書.html");
let html = readFileSync(MANUAL_PATH, "utf8");

// ── 1. CSS Block for Anatomy Plate, Remote Callout Board & Visual Step Cards ─
const VISUAL_CSS = `
    /* =====================================================================
       Anatomy Isometric Plate + Interactive Remote Callout + Step Diagrams
       ===================================================================== */
    ${k.ISO_CSS}
    .iso-shell.iso {
      --anatomy-page: transparent;
      --anatomy-card: #120B26;
      --anatomy-paper: #120B26;
      --anatomy-face: #231548;
      --anatomy-top: #221545;
      --anatomy-shade-0: #0E081F;
      --anatomy-shade-1: #140C2A;
      --anatomy-shade-2: #1A1136;
      --anatomy-shade-3: #1F1540;
      --anatomy-lit-top: #361E70;
      --anatomy-lit-shade: #261652;
      --anatomy-hi: #EFE6FF;
      --anatomy-mid: #8E78BE;
      --anatomy-lo: #4C397C;
      --anatomy-faint: #2E1F54;
      --anatomy-lit: #22D3EE;
      --anatomy-halo: #05020F;
      --anatomy-halo-opacity: .85;
      --anatomy-dot: #D8B4FE;
      --anatomy-text: #D8CCF2;
      --anatomy-strong: #F8F4FF;
      --anatomy-muted: #9A87C4;
      --anatomy-weight: .68px;
      margin: 16px 0 22px;
    }
    html[data-theme="light"] .iso-shell.iso {
      --anatomy-card: #F8F6FC;
      --anatomy-paper: #F8F6FC;
      --anatomy-face: #FFFFFF;
      --anatomy-top: #FFFFFF;
      --anatomy-shade-0: #DDD5EE;
      --anatomy-shade-1: #E6E0F4;
      --anatomy-shade-2: #EFEBF9;
      --anatomy-shade-3: #F6F4FC;
      --anatomy-lit-top: #FFFFFF;
      --anatomy-lit-shade: #EAE0FF;
      --anatomy-hi: #1E1B2E;
      --anatomy-mid: #7A6D9F;
      --anatomy-lo: #BCB2D6;
      --anatomy-faint: #DFD9EE;
      --anatomy-lit: #6D28D9;
      --anatomy-halo: #8A7BB0;
      --anatomy-halo-opacity: .26;
      --anatomy-dot: #4C1D95;
      --anatomy-text: #4B4266;
      --anatomy-strong: #1E1B2E;
      --anatomy-muted: #766B94;
    }
    .iso-shell .iso-plate {
      border-radius: 16px;
      padding: 46px 22px 44px;
      border: 1px solid var(--border-strong);
      box-shadow: var(--shadow-sm);
      overflow: hidden;
    }
    .iso-shell .iso-svg [data-interactive="true"] { cursor: pointer; }
    .iso-controls {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }
    .iso-mode-btn {
      appearance: none;
      border: 1px solid var(--border-strong);
      background: var(--surface-muted);
      color: var(--text-secondary);
      font-family: inherit;
      font-size: 12.8px;
      font-weight: 700;
      padding: 7px 14px;
      border-radius: 999px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      transition: background 0.16s, color 0.16s, border-color 0.16s, box-shadow 0.16s;
    }
    .iso-mode-btn:hover { color: var(--text); border-color: var(--accent-border); }
    .iso-mode-btn[aria-pressed="true"] {
      background: var(--aurora-btn-grad);
      color: #FFFFFF;
      border-color: transparent;
      box-shadow: var(--glow-accent);
    }
    .iso-mode-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: currentColor;
      opacity: 0.85;
    }

    /* Pairing Visual Key-Combo Cards */
    .pair-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      margin: 14px 0 20px;
    }
    .pair-card {
      background: var(--surface-muted);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px 18px;
      display: flex;
      align-items: center;
      gap: 16px;
    }
    .pair-diagram {
      flex-shrink: 0;
      width: 112px;
      height: 112px;
    }
    .pair-info-title {
      font-weight: 800;
      font-size: 14.5px;
      color: var(--text);
      margin-bottom: 5px;
    }
    .pair-info-desc {
      font-size: 13.2px;
      color: var(--text-secondary);
      line-height: 1.62;
    }
    .combo-keys {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      margin: 6px 0;
      flex-wrap: wrap;
    }
    .combo-pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 800;
      background: var(--accent-soft);
      color: var(--accent-bright);
      border: 1px solid var(--accent-border);
    }

    /* Interactive Remote Button Callout Board */
    .remote-board {
      margin: 16px 0 22px;
      background: var(--surface-muted);
      border: 1px solid var(--border-strong);
      border-radius: 18px;
      padding: 20px 22px;
    }
    .remote-board-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 16px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }
    .remote-tabs {
      display: inline-flex;
      padding: 3px;
      border-radius: 999px;
      background: var(--surface-solid);
      border: 1px solid var(--border-strong);
      gap: 3px;
    }
    .remote-tab {
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--text-secondary);
      font-family: inherit;
      font-size: 12.8px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 999px;
      cursor: pointer;
      transition: background 0.16s, color 0.16s;
    }
    .remote-tab[aria-selected="true"] {
      background: var(--aurora-btn-grad);
      color: #FFFFFF;
    }
    .remote-hint {
      font-size: 12.5px;
      color: var(--text-muted);
    }
    .remote-stage {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 230px minmax(0, 1fr);
      gap: 16px;
      align-items: center;
    }
    .remote-col {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .rc-item {
      appearance: none;
      width: 100%;
      text-align: left;
      background: var(--surface-solid);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 9px 12px;
      cursor: pointer;
      font-family: inherit;
      display: flex;
      align-items: center;
      gap: 10px;
      transition: border-color 0.15s, background 0.15s, transform 0.12s, box-shadow 0.15s;
    }
    .rc-item:hover,
    .rc-item.active {
      border-color: var(--accent);
      background: var(--accent-soft);
      transform: translateY(-1px);
      box-shadow: var(--glow-accent);
    }
    .rc-num {
      width: 22px;
      height: 22px;
      border-radius: 7px;
      background: var(--surface-muted);
      border: 1px solid var(--border-strong);
      color: var(--accent-bright);
      font-size: 11px;
      font-weight: 800;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }
    .rc-item.active .rc-num {
      background: var(--aurora-btn-grad);
      color: #FFFFFF;
      border-color: transparent;
    }
    .rc-name {
      font-size: 13px;
      font-weight: 800;
      color: var(--text);
      line-height: 1.25;
    }
    .rc-act {
      font-size: 11.8px;
      color: var(--text-secondary);
      margin-top: 2px;
    }
    .remote-svg-wrap {
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .remote-svg {
      width: 210px;
      height: auto;
      display: block;
      filter: drop-shadow(0 14px 26px rgba(10, 4, 28, 0.28));
    }
    .rm-body { fill: #201540; stroke: #634B9E; stroke-width: 2; }
    .rm-dpad { fill: #291B52; stroke: #7C63BA; stroke-width: 1.4; }
    .rm-btn { fill: #2E1F59; stroke: #7B63B8; stroke-width: 1.3; cursor: pointer; transition: fill 0.15s, stroke 0.15s; }
    .rm-btn:hover, .rm-btn.active { fill: #7C3AED; stroke: #22D3EE; stroke-width: 2.2; }
    .rm-btn-voice { fill: #4C1D95; stroke: #E879F9; stroke-width: 1.7; }
    .rm-label { fill: #EFE6FF; font-size: 9.5px; font-weight: 700; pointer-events: none; font-family: var(--font-sans); }
    .rm-pin-bg { fill: #0E0820; stroke: #22D3EE; stroke-width: 1.2; pointer-events: none; }
    .rm-pin-txt { fill: #ECFEFF; font-size: 8.5px; font-weight: 800; pointer-events: none; font-family: var(--font-mono); }

    html[data-theme="light"] .rm-body { fill: #FFFFFF; stroke: #CFC5E6; }
    html[data-theme="light"] .rm-dpad { fill: #F3EFFB; stroke: #C6BAE2; }
    html[data-theme="light"] .rm-btn { fill: #F6F3FC; stroke: #C8BDE3; }
    html[data-theme="light"] .rm-btn:hover,
    html[data-theme="light"] .rm-btn.active { fill: #6D28D9; stroke: #4C1D95; }
    html[data-theme="light"] .rm-btn-voice { fill: #EDE4FF; stroke: #6D28D9; }
    html[data-theme="light"] .rm-label { fill: #2E1A5E; }
    html[data-theme="light"] .rm-btn.active + .rm-label { fill: #FFFFFF; }
    html[data-theme="light"] .rm-pin-bg { fill: #6D28D9; stroke: #FFFFFF; }
    html[data-theme="light"] .rm-pin-txt { fill: #FFFFFF; }

    .remote-inspector {
      margin-top: 16px;
      padding: 13px 16px;
      border-radius: 12px;
      background: var(--surface-solid);
      border: 1px solid var(--accent-border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      flex-wrap: wrap;
    }
    .ri-left {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .ri-key {
      font-weight: 800;
      font-size: 14.5px;
      color: var(--text);
    }
    .ri-desc {
      font-size: 13.5px;
      color: var(--text-secondary);
    }

    /* Gesture Timeline Strip */
    .gesture-strip {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
      margin: 14px 0 20px;
    }
    .gesture-card {
      background: var(--surface-muted);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }
    .gesture-title {
      font-weight: 800;
      font-size: 14px;
      margin-bottom: 8px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .gesture-bar-track {
      height: 10px;
      border-radius: 999px;
      background: var(--surface-solid);
      border: 1px solid var(--border);
      position: relative;
      overflow: hidden;
      margin: 8px 0 10px;
    }
    .gesture-pulse {
      position: absolute;
      top: 1px;
      bottom: 1px;
      border-radius: 999px;
      background: var(--aurora-grad);
    }

    /* Illustrated Keystroke Storyboard Strip (4-Step Visual Guides) */
    .storyboard {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin: 16px 0 20px;
    }
    .sb-card {
      position: relative;
      background: var(--surface-muted);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 14px 15px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .sb-step {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 11.5px;
      font-weight: 800;
      color: var(--accent-bright);
      letter-spacing: 0.04em;
    }
    .sb-visual {
      height: 68px;
      border-radius: 10px;
      background: var(--surface-solid);
      border: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 8px;
      text-align: center;
    }
    .sb-keycap {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 800;
      background: var(--aurora-btn-grad);
      color: #FFFFFF;
      box-shadow: var(--glow-accent);
    }
    .sb-keycap.hold {
      border: 2px dashed rgba(255, 255, 255, 0.72);
    }
    .sb-bubble {
      padding: 6px 11px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 800;
      background: rgba(15, 9, 32, 0.94);
      border: 1.4px solid;
      line-height: 1.3;
    }
    .sb-bubble.violet { color: #E879F9; border-color: rgba(232, 121, 249, 0.65); }
    .sb-bubble.amber { color: #FBBF24; border-color: rgba(251, 191, 36, 0.65); }
    .sb-bubble.green { color: #34D399; border-color: rgba(52, 211, 153, 0.65); }
    .sb-diff {
      font-family: var(--font-mono);
      font-size: 12.5px;
      line-height: 1.5;
      color: var(--text);
    }
    .sb-del { text-decoration: line-through; color: var(--danger); font-weight: 800; }
    .sb-ins { color: var(--success-text); font-weight: 800; background: var(--success-soft); padding: 1px 4px; border-radius: 4px; }
    .sb-title {
      font-size: 13.5px;
      font-weight: 800;
      color: var(--text);
    }
    .sb-text {
      font-size: 12.6px;
      color: var(--text-secondary);
      line-height: 1.55;
      margin: 0;
    }

    @media (max-width: 960px) {
      .pair-grid, .gesture-strip { grid-template-columns: 1fr; }
      .remote-stage { grid-template-columns: 1fr; }
      .storyboard { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 560px) {
      .storyboard { grid-template-columns: 1fr; }
    }
`;

// ── 2. Anatomy Interactive Hardware Rig HTML Block (Section 0 top) ─────────
const ANATOMY_BLOCK = `
      <h3>實體訊號機構互動模型（Anatomy 等角測試台）</h3>
      <p>點選下方四種操作狀態（或直接點擊模型上的遙控器按鍵），觀察實體按鍵下壓、16 kHz 語音緩衝柱塞升起、指針訊號錶偏轉與 HID 輸出滑塊的真實聯動：</p>
      <div class="iso-shell iso" id="hibikiAnatomy">
        <div class="iso-plate">
          <div class="iso-plate-corners" aria-hidden="true">
            <span class="iso-plate-corner" data-corner="fig">FIG 01 · ANATOMY</span>
            <span class="iso-plate-corner" data-corner="title">HIBIKI SIGNAL BENCH</span>
            <span class="iso-plate-corner" data-corner="hint">CLICK MODE OR REMOTE KEY</span>
            <span class="iso-plate-corner" data-corner="readout" id="isoReadout">IDLE · BLE READY · 0% GPU</span>
          </div>
          ${rig.svg}
        </div>
        <div class="iso-controls" role="group" aria-label="切換硬體互動演示狀態">
          <button type="button" class="iso-mode-btn" data-iso-mode="idle" aria-pressed="true"><span class="iso-mode-dot"></span>待機就緒（0% GPU）</button>
          <button type="button" class="iso-mode-btn" data-iso-mode="voice" aria-pressed="false"><span class="iso-mode-dot"></span>按住語音鍵（16 kHz 收音緩衝）</button>
          <button type="button" class="iso-mode-btn" data-iso-mode="edit" aria-pressed="false"><span class="iso-mode-dot"></span>靜音鍵（30 秒修正待命）</button>
          <button type="button" class="iso-mode-btn" data-iso-mode="select" aria-pressed="false"><span class="iso-mode-dot"></span>YT 鍵（Shift 選字鎖定）</button>
        </div>
        <div class="iso-legend">
          <div class="iso-keys">
            <span class="iso-key"><svg class="iso-swatch" data-mark="lit" viewBox="0 0 16 10"><path d="M1 5H15"/></svg>亮色作用零件（語音鍵／緩衝柱塞／HID 滑塊／指針）</span>
            <span class="iso-key"><svg class="iso-swatch" data-mark="dashed" viewBox="0 0 16 10"><path d="M1 5H15"/></svg>雙通道訊號匯流排（BLE GATT 音訊 ／ HID 按鍵）</span>
            <span class="iso-key"><svg class="iso-swatch" data-mark="raised" viewBox="0 0 16 10"><path d="M1 8L5 2H15"/></svg>精密加工機身與四階等角著色</span>
          </div>
        </div>
      </div>

      <h3>系統運作與資料流向架構圖</h3>
`;

// ── 3. Visual Pairing Key-Combo Cards (Section 1) ──────────────────────────
const PAIRING_VISUAL_BLOCK = `
      <h3>實體遙控器「藍牙配對組合鍵」圖解</h3>
      <div class="pair-grid">
        <div class="pair-card">
          <svg class="pair-diagram" viewBox="0 0 120 120" aria-label="Google TV G9N9N 藍牙配對按鍵位置：返回加首頁">
            <rect x="26" y="6" width="68" height="108" rx="30" class="rm-body"/>
            <circle cx="60" cy="36" r="18" class="rm-dpad"/>
            <circle cx="60" cy="36" r="8" class="rm-btn"/>
            <circle cx="44" cy="68" r="10" class="rm-btn active"/>
            <text x="44" y="71" text-anchor="middle" fill="#FFFFFF" font-size="8.5" font-weight="800">返回</text>
            <circle cx="76" cy="68" r="10" class="rm-btn"/>
            <text x="76" y="71" text-anchor="middle" class="rm-label">語音</text>
            <circle cx="44" cy="92" r="10" class="rm-btn active"/>
            <text x="44" y="95" text-anchor="middle" fill="#FFFFFF" font-size="8.5" font-weight="800">首頁</text>
            <circle cx="76" cy="92" r="10" class="rm-btn"/>
            <text x="76" y="95" text-anchor="middle" class="rm-label">靜音</text>
          </svg>
          <div>
            <div class="pair-info-title">Google TV 遙控器（G9N9N）</div>
            <div class="combo-keys">
              <span class="combo-pill">返回鍵</span><span>＋</span><span class="combo-pill">首頁鍵</span>
              <span style="font-size:12px;color:var(--text-muted);font-weight:700;">同時長按 3 秒</span>
            </div>
            <div class="pair-info-desc">底部白燈快速閃爍後放開，在 Windows 藍牙新增裝置點選 <code>Chromecast Remote</code>。</div>
          </div>
        </div>
        <div class="pair-card">
          <svg class="pair-diagram" viewBox="0 0 120 120" aria-label="小米遙控器 2 Pro 藍牙配對按鍵位置：首頁加選單">
            <rect x="28" y="6" width="64" height="108" rx="18" class="rm-body"/>
            <circle cx="46" cy="22" r="7" class="rm-btn"/>
            <circle cx="74" cy="22" r="7" class="rm-btn rm-btn-voice"/>
            <circle cx="60" cy="48" r="16" class="rm-dpad"/>
            <circle cx="60" cy="48" r="7" class="rm-btn"/>
            <circle cx="45" cy="76" r="8.5" class="rm-btn"/>
            <text x="45" y="79" text-anchor="middle" class="rm-label">返回</text>
            <circle cx="75" cy="76" r="8.5" class="rm-btn"/>
            <text x="75" y="79" text-anchor="middle" class="rm-label">音+</text>
            <circle cx="45" cy="98" r="9" class="rm-btn active"/>
            <text x="45" y="101" text-anchor="middle" fill="#FFFFFF" font-size="8" font-weight="800">首頁</text>
            <circle cx="75" cy="98" r="9" class="rm-btn active"/>
            <text x="75" y="101" text-anchor="middle" fill="#FFFFFF" font-size="8" font-weight="800">選單</text>
          </svg>
          <div>
            <div class="pair-info-title">小米藍牙遙控器 2 ／ 2 Pro</div>
            <div class="combo-keys">
              <span class="combo-pill">首頁鍵</span><span>＋</span><span class="combo-pill">選單鍵</span>
              <span style="font-size:12px;color:var(--text-muted);font-weight:700;">同時長按 3 秒</span>
            </div>
            <div class="pair-info-desc">聽到「嗶」提示音（或紅燈閃爍）後放開，在 Windows 藍牙新增裝置點選小米藍牙遙控器。</div>
          </div>
        </div>
      </div>
`;

// ── 4. Interactive Physical Remote Button Callout Board + Gesture Strip (Section 2) ──
const REMOTE_BOARD_BLOCK = `
      <h3>實體遙控器按鍵對照圖（點選或滑過任一鍵即時查看用途）</h3>
      <div class="remote-board" id="remoteBoard">
        <div class="remote-board-head">
          <div class="remote-tabs" role="tablist" aria-label="切換遙控器型號">
            <button type="button" class="remote-tab" id="tabG9" role="tab" aria-selected="true">Google TV G9N9N（15 鍵 · 預設）</button>
            <button type="button" class="remote-tab" id="tabRc" role="tab" aria-selected="false">小米遙控器 2 Pro（13 鍵）</button>
          </div>
          <span class="remote-hint">點擊左側／右側卡片或中央遙控器按鈕皆可連動高亮</span>
        </div>

        <!-- G9N9N View -->
        <div class="remote-stage" id="stageG9">
          <div class="remote-col">
            <button type="button" class="rc-item" data-remote="g9" data-key="dpad"><span class="rc-num">1</span><div><div class="rc-name">方向環（上／下／左／右）</div><div class="rc-act">↑ ↓ ← → 游標 · 選字模式變 Shift+方向鍵</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="ok"><span class="rc-num">2</span><div><div class="rc-name">確定鍵（中央圓鍵）</div><div class="rc-act">Enter 確認 ／ 換行 ／ 送出訊息</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="back"><span class="rc-num">3</span><div><div class="rc-name">返回鍵（左上）</div><div class="rc-act">Backspace 退格刪字 ／ 刪除已選文字</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="home"><span class="rc-num">5</span><div><div class="rc-name">首頁鍵（左二）</div><div class="rc-act">顯示桌面（與返回合按 3 秒＝藍牙配對）</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="yt"><span class="rc-num">7</span><div><div class="rc-name">YT 鍵（左三）</div><div class="rc-act">文字選取模式（Shift 鎖定開關）</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="power"><span class="rc-num">9</span><div><div class="rc-name">電源鍵（左下）</div><div class="rc-act">Escape（取消選單、選字或關閉彈窗）</div></div></button>
          </div>

          <div class="remote-svg-wrap">
            <svg class="remote-svg" viewBox="0 0 210 490" role="img" aria-label="Google TV G9N9N 實體遙控器按鍵配置圖">
              <rect x="34" y="14" width="136" height="462" rx="64" class="rm-body"/>
              <!-- Side Volume Rocker -->
              <rect x="170" y="128" width="14" height="82" rx="6" class="rm-btn" data-remote="g9" data-key="vol"/>
              <text x="177" y="155" text-anchor="middle" class="rm-label">+</text>
              <text x="177" y="195" text-anchor="middle" class="rm-label">−</text>
              <!-- D-Pad Ring -->
              <circle cx="102" cy="96" r="46" class="rm-dpad rm-btn" data-remote="g9" data-key="dpad"/>
              <text x="102" y="65" text-anchor="middle" class="rm-label">▲</text>
              <text x="102" y="133" text-anchor="middle" class="rm-label">▼</text>
              <text x="68" y="100" text-anchor="middle" class="rm-label">◀</text>
              <text x="136" y="100" text-anchor="middle" class="rm-label">▶</text>
              <!-- OK Center -->
              <circle cx="102" cy="96" r="20" class="rm-btn" data-remote="g9" data-key="ok"/>
              <text x="102" y="100" text-anchor="middle" class="rm-label">OK</text>
              <!-- Row 1: Back & Voice -->
              <circle cx="72" cy="182" r="20" class="rm-btn" data-remote="g9" data-key="back"/>
              <text x="72" y="185" text-anchor="middle" class="rm-label">返回</text>
              <circle cx="132" cy="182" r="20" class="rm-btn rm-btn-voice active" data-remote="g9" data-key="voice"/>
              <text x="132" y="185" text-anchor="middle" class="rm-label">語音</text>
              <!-- Row 2: Home & Mute -->
              <circle cx="72" cy="242" r="20" class="rm-btn" data-remote="g9" data-key="home"/>
              <text x="72" y="245" text-anchor="middle" class="rm-label">首頁</text>
              <circle cx="132" cy="242" r="20" class="rm-btn" data-remote="g9" data-key="mute"/>
              <text x="132" y="245" text-anchor="middle" class="rm-label">靜音</text>
              <!-- Row 3: YT & NF -->
              <circle cx="72" cy="302" r="20" class="rm-btn" data-remote="g9" data-key="yt"/>
              <text x="72" y="305" text-anchor="middle" class="rm-label">YT</text>
              <circle cx="132" cy="302" r="20" class="rm-btn" data-remote="g9" data-key="nf"/>
              <text x="132" y="305" text-anchor="middle" class="rm-label">NF</text>
              <!-- Row 4: Power & Input -->
              <circle cx="72" cy="360" r="16" class="rm-btn" data-remote="g9" data-key="power"/>
              <text x="72" y="363" text-anchor="middle" class="rm-label">電源</text>
              <circle cx="132" cy="360" r="16" class="rm-btn" data-remote="g9" data-key="input"/>
              <text x="132" y="363" text-anchor="middle" class="rm-label">訊源</text>
              <!-- Numbered callout pins -->
              <circle cx="62" cy="56" r="9" class="rm-pin-bg"/><text x="62" y="59" text-anchor="middle" class="rm-pin-txt">1</text>
              <circle cx="102" cy="116" r="9" class="rm-pin-bg"/><text x="102" y="119" text-anchor="middle" class="rm-pin-txt">2</text>
              <circle cx="48" cy="166" r="9" class="rm-pin-bg"/><text x="48" y="169" text-anchor="middle" class="rm-pin-txt">3</text>
              <circle cx="156" cy="166" r="9" class="rm-pin-bg"/><text x="156" y="169" text-anchor="middle" class="rm-pin-txt">4</text>
              <circle cx="48" cy="226" r="9" class="rm-pin-bg"/><text x="48" y="229" text-anchor="middle" class="rm-pin-txt">5</text>
              <circle cx="156" cy="226" r="9" class="rm-pin-bg"/><text x="156" y="229" text-anchor="middle" class="rm-pin-txt">6</text>
              <circle cx="48" cy="286" r="9" class="rm-pin-bg"/><text x="48" y="289" text-anchor="middle" class="rm-pin-txt">7</text>
              <circle cx="156" cy="286" r="9" class="rm-pin-bg"/><text x="156" y="289" text-anchor="middle" class="rm-pin-txt">8</text>
              <circle cx="48" cy="346" r="9" class="rm-pin-bg"/><text x="48" y="349" text-anchor="middle" class="rm-pin-txt">9</text>
              <circle cx="156" cy="346" r="9" class="rm-pin-bg"/><text x="156" y="349" text-anchor="middle" class="rm-pin-txt">10</text>
              <circle cx="192" cy="169" r="10" class="rm-pin-bg"/><text x="192" y="172" text-anchor="middle" class="rm-pin-txt">11</text>
              <!-- Mic LED -->
              <circle cx="102" cy="430" r="3" fill="#22D3EE" opacity="0.8"/>
            </svg>
          </div>

          <div class="remote-col">
            <button type="button" class="rc-item active" data-remote="g9" data-key="voice"><span class="rc-num">4</span><div><div class="rc-name">語音鍵（右上 · 主力鍵）</div><div class="rc-act">按住說話 → 雲端 AI ／ 離線直出繁中</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="mute"><span class="rc-num">6</span><div><div class="rc-name">靜音鍵（右二）</div><div class="rc-act">語音修改上一句（30 秒待命開關）</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="nf"><span class="rc-num">8</span><div><div class="rc-name">NF 鍵（右三）</div><div class="rc-act">自訂鍵盤巨集 #1（例：複製／貼上）</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="input"><span class="rc-num">10</span><div><div class="rc-name">訊號源鍵（右下）</div><div class="rc-act">自訂鍵盤巨集 #2 ／ 常用簽名或切換視窗</div></div></button>
            <button type="button" class="rc-item" data-remote="g9" data-key="vol"><span class="rc-num">11</span><div><div class="rc-name">右側音量鍵（＋ ／ −）</div><div class="rc-act">調整系統音量（支援按住連續微調）</div></div></button>
          </div>
        </div>

        <!-- Xiaomi RC003 View (hidden by default) -->
        <div class="remote-stage" id="stageRc" style="display:none">
          <div class="remote-col">
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_power"><span class="rc-num">1</span><div><div class="rc-name">電源鍵（頂部左）</div><div class="rc-act">Escape（取消選單或關閉視窗）</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_dpad"><span class="rc-num">3</span><div><div class="rc-name">方向環 ＋ 確定鍵</div><div class="rc-act">↑ ↓ ← → 與 Enter · 選字模式自動變 Shift</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_back"><span class="rc-num">4</span><div><div class="rc-name">返回鍵（左一）</div><div class="rc-act">Backspace 退格刪字</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_home"><span class="rc-num">6</span><div><div class="rc-name">首頁鍵（左二）</div><div class="rc-act">顯示桌面（與選單合按 3 秒＝藍牙配對）</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_menu"><span class="rc-num">8</span><div><div class="rc-name">選單鍵（左下）</div><div class="rc-act">文字選取模式（Shift 鎖定）</div></div></button>
          </div>

          <div class="remote-svg-wrap">
            <svg class="remote-svg" viewBox="0 0 210 490" role="img" aria-label="小米藍牙遙控器 2 Pro 實體按鍵配置圖">
              <rect x="38" y="14" width="134" height="462" rx="34" class="rm-body"/>
              <!-- Top Row: Power & Mic -->
              <circle cx="76" cy="60" r="16" class="rm-btn" data-remote="rc" data-key="rc_power"/>
              <text x="76" y="63" text-anchor="middle" class="rm-label">電源</text>
              <circle cx="134" cy="60" r="18" class="rm-btn rm-btn-voice active" data-remote="rc" data-key="rc_mic"/>
              <text x="134" y="63" text-anchor="middle" class="rm-label">語音</text>
              <!-- D-Pad Ring -->
              <circle cx="105" cy="144" r="44" class="rm-dpad rm-btn" data-remote="rc" data-key="rc_dpad"/>
              <circle cx="105" cy="144" r="19" class="rm-btn" data-remote="rc" data-key="rc_dpad"/>
              <text x="105" y="148" text-anchor="middle" class="rm-label">OK</text>
              <!-- Row 1: Back & Vol+ -->
              <circle cx="76" cy="232" r="19" class="rm-btn" data-remote="rc" data-key="rc_back"/>
              <text x="76" y="235" text-anchor="middle" class="rm-label">返回</text>
              <circle cx="134" cy="232" r="19" class="rm-btn" data-remote="rc" data-key="rc_volp"/>
              <text x="134" y="235" text-anchor="middle" class="rm-label">音＋</text>
              <!-- Row 2: Home & Vol- -->
              <circle cx="76" cy="292" r="19" class="rm-btn" data-remote="rc" data-key="rc_home"/>
              <text x="76" y="295" text-anchor="middle" class="rm-label">首頁</text>
              <circle cx="134" cy="292" r="19" class="rm-btn" data-remote="rc" data-key="rc_volm"/>
              <text x="134" y="295" text-anchor="middle" class="rm-label">音−</text>
              <!-- Row 3: Menu & TV -->
              <circle cx="76" cy="352" r="19" class="rm-btn" data-remote="rc" data-key="rc_menu"/>
              <text x="76" y="355" text-anchor="middle" class="rm-label">選單</text>
              <circle cx="134" cy="352" r="19" class="rm-btn" data-remote="rc" data-key="rc_tv"/>
              <text x="134" y="355" text-anchor="middle" class="rm-label">TV</text>
              <!-- Pins -->
              <circle cx="52" cy="46" r="9" class="rm-pin-bg"/><text x="52" y="49" text-anchor="middle" class="rm-pin-txt">1</text>
              <circle cx="158" cy="46" r="9" class="rm-pin-bg"/><text x="158" y="49" text-anchor="middle" class="rm-pin-txt">2</text>
              <circle cx="62" cy="108" r="9" class="rm-pin-bg"/><text x="62" y="111" text-anchor="middle" class="rm-pin-txt">3</text>
              <circle cx="52" cy="218" r="9" class="rm-pin-bg"/><text x="52" y="221" text-anchor="middle" class="rm-pin-txt">4</text>
              <circle cx="158" cy="218" r="9" class="rm-pin-bg"/><text x="158" y="221" text-anchor="middle" class="rm-pin-txt">5</text>
              <circle cx="52" cy="278" r="9" class="rm-pin-bg"/><text x="52" y="281" text-anchor="middle" class="rm-pin-txt">6</text>
              <circle cx="158" cy="278" r="9" class="rm-pin-bg"/><text x="158" y="281" text-anchor="middle" class="rm-pin-txt">7</text>
              <circle cx="52" cy="338" r="9" class="rm-pin-bg"/><text x="52" y="341" text-anchor="middle" class="rm-pin-txt">8</text>
              <circle cx="158" cy="338" r="9" class="rm-pin-bg"/><text x="158" y="341" text-anchor="middle" class="rm-pin-txt">9</text>
            </svg>
          </div>

          <div class="remote-col">
            <button type="button" class="rc-item active" data-remote="rc" data-key="rc_mic"><span class="rc-num">2</span><div><div class="rc-name">麥克風鍵（頂部右 · ATVV）</div><div class="rc-act">按住說話 → 雲端 AI ／ 離線直出繁中</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_volp"><span class="rc-num">5</span><div><div class="rc-name">音量 ＋ 鍵（右一）</div><div class="rc-act">系統音量增加（可按住連續微調）</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_volm"><span class="rc-num">7</span><div><div class="rc-name">音量 − 鍵（右二）</div><div class="rc-act">系統音量降低（可按住連續微調）</div></div></button>
            <button type="button" class="rc-item" data-remote="rc" data-key="rc_tv"><span class="rc-num">9</span><div><div class="rc-name">TV 鍵（右下）</div><div class="rc-act">語音修改上一句 ／ 組合修飾鍵</div></div></button>
          </div>
        </div>

        <div class="remote-inspector" id="remoteInspector">
          <div class="ri-left">
            <span class="pill-tag cyan" id="riBadge">BLE GATT 語音通道</span>
            <span class="ri-key" id="riKey">語音鍵（右上）</span>
          </div>
          <div class="ri-desc" id="riDesc">按住說話、放開即自動辨識為台灣繁體中文直出至游標；若先短按靜音鍵進入修正待命，再按住此鍵即可口說修改上一句。</div>
        </div>
      </div>

      <h3>一鍵三用：單擊 ／ 雙擊 ／ 長按手勢時間軸圖解</h3>
      <div class="gesture-strip">
        <div class="gesture-card">
          <div class="gesture-title"><span>單擊（短按）</span><span class="pill-tag">＜ 0.25 秒</span></div>
          <div class="gesture-bar-track"><span class="gesture-pulse" style="left:8%;width:18%"></span></div>
          <p style="margin:0;font-size:13px;color:var(--text-secondary);">最常用主動作（例：方向鍵、退格、開啟選字模式、觸發語音修正待命）。</p>
        </div>
        <div class="gesture-card">
          <div class="gesture-title"><span>雙擊（連按兩下）</span><span class="pill-tag cyan">連點 × 2</span></div>
          <div class="gesture-bar-track"><span class="gesture-pulse" style="left:8%;width:16%"></span><span class="gesture-pulse" style="left:32%;width:16%"></span></div>
          <p style="margin:0;font-size:13px;color:var(--text-secondary);">高頻輔助動作（例：雙擊返回＝復原 <code>Ctrl+Z</code>，雙擊 YT＝全選 <code>Ctrl+A</code>）。</p>
        </div>
        <div class="gesture-card">
          <div class="gesture-title"><span>長按（按住不放）</span><span class="pill-tag green">≥ 0.4 秒</span></div>
          <div class="gesture-bar-track"><span class="gesture-pulse" style="left:8%;width:68%"></span></div>
          <p style="margin:0;font-size:13px;color:var(--text-secondary);">進階動作或連續操作（例：按住語音鍵錄音、按住方向鍵連續選字、長按電源鎖定電腦）。</p>
        </div>
      </div>
`;

// ── 5. Section 3 Visual Storyboard (Text Selection Mode) ───────────────────
const SELECTION_STORYBOARD = `
      <div class="storyboard" aria-label="單手文字選取模式四步驟圖解">
        <div class="sb-card">
          <span class="sb-step">STEP 1 · 開啟鎖定</span>
          <div class="sb-visual"><span class="sb-keycap">短按 YT 鍵</span></div>
          <div class="sb-title">單手一按進入模式</div>
          <p class="sb-text">不須長按 Shift，大拇指輕點一下即可鎖定。</p>
        </div>
        <div class="sb-card">
          <span class="sb-step">STEP 2 · 氣泡確認</span>
          <div class="sb-visual"><span class="sb-bubble violet">選字模式中｜方向鍵選字</span></div>
          <div class="sb-title">螢幕底部亮紫常駐</div>
          <p class="sb-text">清楚提示目前處於 Shift 鎖定狀態，不怕忘記關。</p>
        </div>
        <div class="sb-card">
          <span class="sb-step">STEP 3 · 滑動圈選</span>
          <div class="sb-visual"><span class="sb-keycap hold">按住 ← → ↑ ↓</span></div>
          <div class="sb-title">自動附加 Shift 連選</div>
          <p class="sb-text">點按逐字、按住連續快選，左右跨字與上下跨行皆可。</p>
        </div>
        <div class="sb-card">
          <span class="sb-step">STEP 4 · 處理並退出</span>
          <div class="sb-visual"><span class="sb-bubble green">刪字 / 語音覆蓋 / 巨集</span></div>
          <div class="sb-title">執行完自動解除鎖定</div>
          <p class="sb-text">按返回刪字、按住語音重說或按巨集後自動安全退出。</p>
        </div>
      </div>
`;

// ── 6. Section 6 Visual Storyboard (Voice Edit Last Sentence) ──────────────
const VOICE_EDIT_STORYBOARD = `
      <div class="storyboard" aria-label="語音修改上一句四步驟圖解">
        <div class="sb-card">
          <span class="sb-step">STEP 1 · 發現錯字</span>
          <div class="sb-visual"><div class="sb-diff">今天天<span class="sb-del">奇</span>很好</div></div>
          <div class="sb-title">剛說完發現同音誤字</div>
          <p class="sb-text">5 分鐘內且游標留在句尾，即可隨時原地修改。</p>
        </div>
        <div class="sb-card">
          <span class="sb-step">STEP 2 · 進入待命</span>
          <div class="sb-visual"><span class="sb-bubble amber">短按 靜音鍵 → 30 秒待命</span></div>
          <div class="sb-title">螢幕彈出亮黃預覽氣泡</div>
          <p class="sb-text">直接預覽要改的原句；再按一次可立即取消。</p>
        </div>
        <div class="sb-card">
          <span class="sb-step">STEP 3 · 口說指令</span>
          <div class="sb-visual"><span class="sb-keycap hold">按住 語音鍵「把奇改成氣」</span></div>
          <div class="sb-title">放開立即送出修正</div>
          <p class="sb-text">支援替換、刪除、補標點、清空或整句改寫。</p>
        </div>
        <div class="sb-card">
          <span class="sb-step">STEP 4 · 原地替換</span>
          <div class="sb-visual"><div class="sb-diff">今天天<span class="sb-ins">氣</span>很好</div></div>
          <div class="sb-title">最小退格差異精準補字</div>
          <p class="sb-text">僅退格必要字數並補打新字，支援連續修改多次。</p>
        </div>
      </div>
`;

// ── 7. Interactive JS for Anatomy Rig + Remote Callout Board ───────────────
const VISUAL_JS = `
    // ── Anatomy Isometric Signal Bench Live Controller ──
    (function initAnatomyBench() {
      const root = document.getElementById("hibikiAnatomy");
      if (!root) return;
      const readout = document.getElementById("isoReadout");
      const needle = root.querySelector('[data-part="needle"]');
      const plunger = root.querySelector('[data-part="plunger"]');
      const hidBar = root.querySelector('[data-part="hidBar"]');
      const btnVoice = root.querySelector('[data-part="btnVoice"]');
      const btnMute = root.querySelector('[data-part="btnMute"]');
      const btnYt = root.querySelector('[data-part="btnYt"]');
      const btnDpad = root.querySelector('[data-part="btnDpad"]');
      const modeBtns = Array.from(root.querySelectorAll("[data-iso-mode]"));

      const Z = ${JSON.stringify(rig.zUnit)};
      const X = ${JSON.stringify(rig.xUnit)};
      const NEEDLE = ${JSON.stringify(rig.needleSteps)};

      const MODES = {
        idle:   { n: 0.10, p: 0,    h: 0,  bv: 0,    bm: 0,    by: 0,    bd: 0,   text: "IDLE · BLE READY · 0% GPU" },
        voice:  { n: 0.86, p: 9.5,  h: 4,  bv: -2.6, bm: 0,    by: 0,    bd: 0,   text: "VOICE · 16 kHz PCM · 86% BUF" },
        edit:   { n: 0.60, p: 5.5,  h: 13, bv: -1.2, bm: -2.6, by: 0,    bd: 0,   text: "EDIT · 30s STANDBY · MIN DIFF" },
        select: { n: 0.34, p: 1.5,  h: 27, bv: 0,    bm: 0,    by: -2.4, bd: -1.4, text: "SELECT · SHIFT LOCK · HID ACTIVE" },
      };

      let cur = { ...MODES.idle };
      let target = MODES.idle;
      let raf = 0;
      const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

      function tr(el, dx, dy) {
        if (el) el.setAttribute("transform", "translate(" + dx.toFixed(2) + " " + dy.toFixed(2) + ")");
      }

      function renderState(s) {
        const idx = Math.max(0, Math.min(NEEDLE.length - 1, Math.round(s.n * (NEEDLE.length - 1))));
        if (needle) needle.setAttribute("d", NEEDLE[idx]);
        tr(plunger, Z[0] * s.p, Z[1] * s.p);
        tr(hidBar, X[0] * s.h, X[1] * s.h);
        tr(btnVoice, Z[0] * s.bv, Z[1] * s.bv);
        tr(btnMute, Z[0] * s.bm, Z[1] * s.bm);
        tr(btnYt, Z[0] * s.by, Z[1] * s.by);
        tr(btnDpad, Z[0] * s.bd, Z[1] * s.bd);
      }

      function tick() {
        let moving = false;
        for (const key of ["n", "p", "h", "bv", "bm", "by", "bd"]) {
          const diff = target[key] - cur[key];
          if (Math.abs(diff) > 0.004) {
            cur[key] += diff * 0.16;
            moving = true;
          } else {
            cur[key] = target[key];
          }
        }
        renderState(cur);
        raf = moving ? requestAnimationFrame(tick) : 0;
      }

      function setMode(mode) {
        const next = MODES[mode] || MODES.idle;
        target = next;
        modeBtns.forEach(function (b) {
          b.setAttribute("aria-pressed", String(b.getAttribute("data-iso-mode") === mode));
        });
        if (readout) readout.textContent = next.text;
        if (reduced) {
          cur = { ...next };
          renderState(cur);
        } else if (!raf) {
          raf = requestAnimationFrame(tick);
        }
      }

      modeBtns.forEach(function (b) {
        b.addEventListener("click", function () { setMode(b.getAttribute("data-iso-mode")); });
      });
      if (btnVoice) btnVoice.addEventListener("click", function () { setMode("voice"); });
      if (btnMute) btnMute.addEventListener("click", function () { setMode("edit"); });
      if (btnYt) btnYt.addEventListener("click", function () { setMode("select"); });
      renderState(cur);
    })();

    // ── Interactive Remote Button Callout Board ──
    (function initRemoteBoard() {
      const board = document.getElementById("remoteBoard");
      if (!board) return;
      const tabG9 = document.getElementById("tabG9");
      const tabRc = document.getElementById("tabRc");
      const stageG9 = document.getElementById("stageG9");
      const stageRc = document.getElementById("stageRc");
      const riBadge = document.getElementById("riBadge");
      const riKey = document.getElementById("riKey");
      const riDesc = document.getElementById("riDesc");

      const DETAILS = {
        dpad:    ["HID 方向控制", "方向環（上／下／左／右）", "平時移動文字游標或捲動頁面；開啟「文字選取模式」後自動附加 Shift，按住即可單手連續反白圈選。"],
        ok:      ["HID 主動作", "確定鍵（中央圓鍵）", "對應 Enter 鍵：確認選單、換行或送出聊天訊息；在選字模式按下會自動解除 Shift 鎖定。"],
        back:    ["HID 編輯鍵", "返回鍵（左上）", "對應 Backspace（Del）：刪除游標前一個字，或一口氣刪除已反白選取的整段文字（可設雙擊＝Ctrl+Z 復原）。"],
        voice:   ["BLE GATT 語音通道", "語音鍵（右上 · 主力鍵）", "按住說話、放開即自動辨識為台灣繁體中文直出至游標；若先短按靜音鍵進入修正待命，再按住此鍵即可口說修改上一句。"],
        home:    ["系統快捷鍵", "首頁鍵（左二）", "預設為顯示桌面（Win+D）；與返回鍵同時長按 3 秒可讓 G9N9N 進入藍牙配對模式。"],
        mute:    ["語音修句觸發", "靜音鍵（右二）", "短按一下進入 30 秒「語音修正待命」（螢幕底部彈出亮黃預覽氣泡），接著按住語音鍵說「把A改成B」原地改字。"],
        yt:      ["單手選字鎖定", "YT 鍵（左三）", "按一下開啟／關閉「文字選取模式（Shift 鎖定）」，螢幕亮紫氣泡提示，大拇指滑方向鍵即可精準選字。"],
        nf:      ["可編輯巨集槽 #1", "NF 鍵（右三）", "可指派任意多步驟鍵盤巨集（例如：一鍵複製並貼上、插入常用回覆範本、切換分頁並重新整理）。"],
        power:   ["取消 / 退出鍵", "電源鍵（左下）", "對應 Escape（Esc）：快速取消彈出選單、取消文字選取或關閉對話框；亦可設長按為鎖定電腦。"],
        input:   ["可編輯巨集槽 #2", "訊號源鍵（右下）", "第二組自訂鍵盤巨集或常用應用程式啟動鍵（例如一鍵開啟瀏覽器、記事本或剪貼簿歷程）。"],
        vol:     ["側邊連續微調", "右側音量鍵（＋ ／ −）", "調整 Windows 系統主音量，支援按住連續平滑增減，也可於「按鍵」頁自訂改為頁面捲動。"],
        rc_power:["HID 系統鍵", "電源鍵（頂部左）", "對應 Escape（Esc）取消選單或關閉視窗，亦可設長按為鎖定畫面。"],
        rc_mic:  ["ATVV 語音通道", "麥克風鍵（頂部右）", "透過小米 ATVV 專屬語音通道收音，按住說話、放開即自動轉成繁體中文直出至目前輸入框。"],
        rc_dpad: ["HID 方向與確認", "方向環 ＋ 確定鍵", "平時移動游標與按 Enter；進入選字模式時方向鍵自動切換為 Shift + 方向鍵連續圈選。"],
        rc_back: ["HID 編輯鍵", "返回鍵（左一）", "對應 Backspace 退格刪除；可額外設定雙擊為 Ctrl+Z 復原。"],
        rc_volp: ["系統音量", "音量 ＋ 鍵（右一）", "調高系統音量，支援按住連續調整。"],
        rc_home: ["系統快捷鍵", "首頁鍵（左二）", "預設顯示桌面；與選單鍵同時長按 3 秒可讓小米遙控器進入藍牙配對模式。"],
        rc_volm: ["系統音量", "音量 − 鍵（右二）", "調低系統音量，支援按住連續調整。"],
        rc_menu: ["單手選字鎖定", "選單鍵（左下）", "推薦指派為「文字選取模式（Shift 鎖定）」開關，單手大拇指即可圈選任意字數。"],
        rc_tv:   ["語音修句 ／ 組合修飾", "TV 鍵（右下）", "可設為「語音修改上一句」專用觸發鍵，或在「按鍵」頁開啟作為組合鍵修飾鍵使用。"],
      };

      function selectKey(remote, key) {
        board.querySelectorAll('[data-remote="' + remote + '"]').forEach(function (el) {
          el.classList.toggle("active", el.getAttribute("data-key") === key);
        });
        const info = DETAILS[key];
        if (info && riBadge && riKey && riDesc) {
          riBadge.textContent = info[0];
          riKey.textContent = info[1];
          riDesc.textContent = info[2];
        }
      }

      board.querySelectorAll("[data-remote][data-key]").forEach(function (el) {
        const r = el.getAttribute("data-remote");
        const k = el.getAttribute("data-key");
        el.addEventListener("click", function () { selectKey(r, k); });
        el.addEventListener("mouseenter", function () { selectKey(r, k); });
      });

      function switchModel(which) {
        const isG9 = which === "g9";
        tabG9.setAttribute("aria-selected", String(isG9));
        tabRc.setAttribute("aria-selected", String(!isG9));
        stageG9.style.display = isG9 ? "" : "none";
        stageRc.style.display = isG9 ? "none" : "";
        selectKey(isG9 ? "g9" : "rc", isG9 ? "voice" : "rc_mic");
      }

      tabG9.addEventListener("click", function () { switchModel("g9"); });
      tabRc.addEventListener("click", function () { switchModel("rc"); });
    })();
`;

// ── Apply idempotent insertions (remove previous markers if re-run) ────────
function replaceOrInsert(src, startMarker, endMarker, anchor, replacement, mode = "before") {
  const re = new RegExp(`<!-- ${startMarker} -->[\\s\\S]*?<!-- ${endMarker} -->\\n?`, "g");
  let cleaned = src.replace(re, "");
  const wrapped = `<!-- ${startMarker} -->\n${replacement}\n<!-- ${endMarker} -->\n`;
  if (!cleaned.includes(anchor)) {
    throw new Error(`Anchor not found for ${startMarker}: ${anchor.slice(0, 60)}`);
  }
  if (mode === "before") return cleaned.replace(anchor, wrapped + anchor);
  return cleaned.replace(anchor, anchor + "\n" + wrapped);
}

// Inject CSS before </style>
const cssRe = /\/\* VISUAL_UPGRADES_START \*\/[\s\S]*?\/\* VISUAL_UPGRADES_END \*\/\n?/g;
html = html.replace(cssRe, "");
html = html.replace(
  "</style>",
  `/* VISUAL_UPGRADES_START */\n${VISUAL_CSS}\n/* VISUAL_UPGRADES_END */\n  </style>`,
);

// Inject Anatomy Rig at top of Section 0 (right before <div class="arch-wrap">)
html = replaceOrInsert(
  html,
  "ANATOMY_RIG_START",
  "ANATOMY_RIG_END",
  '<div class="arch-wrap">',
  ANATOMY_BLOCK,
  "before",
);

// Inject Pairing Visual Key-Combo before <h3>三步驟首次啟用</h3>
html = replaceOrInsert(
  html,
  "PAIRING_VISUAL_START",
  "PAIRING_VISUAL_END",
  "<h3>三步驟首次啟用</h3>",
  PAIRING_VISUAL_BLOCK,
  "before",
);

// Inject Interactive Remote Callout Board + Gesture Strip before <h3>Google TV G9N9N 單手高效率推薦配置</h3>
html = replaceOrInsert(
  html,
  "REMOTE_BOARD_START",
  "REMOTE_BOARD_END",
  "<h3>Google TV G9N9N 單手高效率推薦配置</h3>",
  REMOTE_BOARD_BLOCK,
  "before",
);

// Inject Section 3 Storyboard right before Section 3 <ol class="steps">
html = replaceOrInsert(
  html,
  "SELECTION_SB_START",
  "SELECTION_SB_END",
  '<p>電腦鍵盤上需要雙手按住 <kbd>Shift</kbd>＋<kbd>←</kbd>/<kbd>→</kbd> 才能圈選文字；透過「文字選取模式」，單手拿遙控器用一隻大拇指就能流暢圈選任何區段的文字！</p>',
  SELECTION_STORYBOARD,
  "after",
);

// Inject Section 6 Storyboard right before Section 6 <h3>操作方式（推薦使用獨立按鍵）</h3>
html = replaceOrInsert(
  html,
  "VOICE_EDIT_SB_START",
  "VOICE_EDIT_SB_END",
  "<h3>操作方式（推薦使用獨立按鍵）</h3>",
  VOICE_EDIT_STORYBOARD,
  "before",
);

// Inject JS before closing })(); of main script
const jsRe = /\/\/ VISUAL_JS_START[\s\S]*?\/\/ VISUAL_JS_END\n?/g;
html = html.replace(jsRe, "");
const scriptEndAnchor = "    window.addEventListener(\"scroll\", onScroll, { passive: true });";
if (!html.includes(scriptEndAnchor)) {
  throw new Error("Could not find script scroll anchor");
}
html = html.replace(
  scriptEndAnchor,
  `// VISUAL_JS_START\n${VISUAL_JS}\n// VISUAL_JS_END\n${scriptEndAnchor}`,
);

writeFileSync(MANUAL_PATH, html, "utf8");
copyFileSync(MANUAL_PATH, join(REPO, "docs", "index.html"));
copyFileSync(MANUAL_PATH, join(REPO, "docs", "響－使用說明書.html"));

console.log(`MANUAL_VISUALS_UPDATED_OK bytes=${Buffer.byteLength(html, "utf8")}`);
