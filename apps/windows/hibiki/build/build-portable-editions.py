"""Build both Lite (cloud-only) and Full (cloud + offline Breeze-ASR-26) Portable ZIPs for 響 (Hibiki-Remote)."""

from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import zipfile


REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
APP_ROOT = REPO_ROOT / "apps" / "windows" / "hibiki"
VERSION_FILE = APP_ROOT / "src" / "hibiki" / "VERSION"
OUT_DIR = REPO_ROOT / "dist-archive"


def _portable_readme(version: str, variant: str) -> str:
    if variant == "lite":
        edition_title = "純雲端精簡版（Lite · 可一鍵升級離線完整版）"
        edition_note = (
            "- 本版本為純雲端精簡版（Lite）：體積最輕巧，保留完整遙控器操控、四語介面、Gemini Live 即時串流與雙軌備援\n"
            "  （Gemini / Groq / OpenAI）、長語音開關、角落讀秒圓環、無游標電視字幕、語音修改上一句、單手文字選取、鍵盤巨集與常用字字典。\n"
            "- 如需斷網執行 Breeze-ASR-26 離線模型，無須重裝：直接於「語音」頁開啟「離線辨識外掛（升級完整版）」\n"
            "  開關，即可從 GitHub Releases 自動下載外掛並就地合併為完整版。\n"
        )
    else:
        edition_title = "離線完整版（Full）"
        edition_note = (
            "- 本版本為完整版（Full）：內建本機離線 Breeze-ASR-26 辨識引擎（可於語音頁一鍵下載離線模型），\n"
            "  同時亦支援 Groq / Gemini / OpenAI 四語雲端 AI 語音直出、電視字幕與全部遙控器功能。\n"
        )

    return (
        f"HiBiKi AI — 響（Hibiki-Remote）v{version} — {edition_title}（Portable 免安裝可攜版）\n"
        "========================================================================\n\n"
        "這是解壓即用的免安裝可攜版，無須安裝 Python 或其他系統元件。\n"
        "預設採用 CPU 純軟體介面渲染，不會喚醒 NVIDIA 獨立顯卡或佔用顯存（VRAM）。\n"
        "請先完整解壓縮整個 ZIP，再雙擊資料夾內的「Hibiki-Remote.exe」啟動「響」。\n\n"
        "版本說明\n"
        "--------\n"
        f"{edition_note}\n"
        "資料夾結構\n"
        "----------\n"
        "- Hibiki-Remote.exe：主程式（支援淺色「瓷白優雅」／深色「星雲極光」雙主題，預設 Google TV G9N9N）\n"
        "- app\\：執行期元件與輔助模組（請勿移動、改名或刪除）\n"
        "- data\\：可攜版設定、按鍵對應、鍵盤巨集、常用字字典與紀錄檔皆儲存在此\n"
        "  （若將舊版匯出的 hibiki-backup.json 放入 data\\ 或本目錄，啟動時將自動完整匯入！）\n"
        "- 響－使用說明書.html：新版雙主題完整離線使用說明書（雙擊以瀏覽器開啟）\n"
        "- HiBiKi_AI_遙控器韌體與長語音設定指南.html：遙控器廠牌韌體特性與長語音設定指南\n"
        "- docs\\：完整 GPL-3.0 授權條款、上游修改聲明與第三方元件清單\n\n"
        "（若希望改與本機 %LOCALAPPDATA%\\Hibiki 共用既有設定，只需刪除或更名 data\\ 資料夾即可。）\n\n"
        "注意事項\n"
        "--------\n"
        "- 請以一般使用者權限直接啟動，勿以「系統管理員身分」啟動以免影響藍牙遙控器連線。\n"
        "- 專案首頁：https://github.com/rayriderdev/hibiki-remote\n"
        "- 線上說明書：https://rayriderdev.github.io/hibiki-remote/\n"
    )


def _sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_variant(variant: str, version: str) -> tuple[pathlib.Path, str, float, float]:
    tag = "Lite" if variant == "lite" else "Full"
    pkg_name = f"Hibiki-Remote-{version}-TW-{tag}-Portable"
    dist_dir = APP_ROOT / f"dist-portable-{variant}"
    work_dir = APP_ROOT / "build" / f"pyinstaller-work-{variant}"

    for d in (dist_dir, work_dir):
        if d.exists():
            shutil.rmtree(d)

    env = dict(os.environ)
    env["HIBIKI_BUILD_VARIANT"] = variant

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(APP_ROOT / "build" / "Hibiki.spec"),
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--noconfirm",
    ]
    print(f"=== Building {pkg_name} (HIBIKI_BUILD_VARIANT={variant}) ===", flush=True)
    subprocess.run(cmd, cwd=str(APP_ROOT), env=env, check=True)

    built = dist_dir / "Hibiki-Remote"
    exe = built / "Hibiki-Remote.exe"
    if not exe.is_file():
        raise RuntimeError(f"Expected executable missing: {exe}")

    # Verify frozen executable health checks (--dry-run and --qt-runtime-check)
    rc1 = subprocess.run([str(exe), "--dry-run"], check=False).returncode
    if rc1 != 0:
        raise RuntimeError(f"{pkg_name}: --dry-run failed with {rc1}")
    qt_env = dict(os.environ)
    qt_env["QT_QPA_PLATFORM"] = "offscreen"
    rc2 = subprocess.run([str(exe), "--qt-runtime-check"], env=qt_env, check=False).returncode
    if rc2 != 0:
        raise RuntimeError(f"{pkg_name}: --qt-runtime-check failed with {rc2}")

    # Confirm opengl32sw.dll was stripped and Lite excludes ctranslate2/onnxruntime
    assert not (built / "app" / "PySide6" / "opengl32sw.dll").exists(), "opengl32sw.dll should be excluded"
    if variant == "lite":
        assert not (built / "app" / "ctranslate2").exists(), "Lite build should not bundle ctranslate2"
        assert not (built / "app" / "onnxruntime").exists(), "Lite build should not bundle onnxruntime"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stage = OUT_DIR / pkg_name
    if stage.exists():
        shutil.rmtree(stage)
    shutil.copytree(built, stage)
    (stage / "data").mkdir(exist_ok=True)
    docs_dir = stage / "docs"
    docs_dir.mkdir(exist_ok=True)

    manual_src = REPO_ROOT / "響－使用說明書.html"
    shutil.copy2(manual_src, stage / "響－使用說明書.html")
    shutil.copy2(manual_src, docs_dir / "響－使用說明書.html")
    fw_guide_src = REPO_ROOT / "HiBiKi_AI_遙控器韌體與長語音設定指南.html"
    if fw_guide_src.is_file():
        shutil.copy2(fw_guide_src, stage / fw_guide_src.name)
        shutil.copy2(fw_guide_src, docs_dir / fw_guide_src.name)
    for rel in (
        "LICENSE.md",
        "COPYRIGHT.md",
        "THIRD_PARTY_NOTICES.md",
        "THIRD_PARTY_SOURCE.md",
        "ASSET_LICENSES.md",
        "apps/windows/hibiki/ATTRIBUTION.md",
    ):
        src = REPO_ROOT / rel
        if src.is_file():
            shutil.copy2(src, docs_dir / src.name)

    (stage / "使用說明.txt").write_text(_portable_readme(version, variant), encoding="utf-8-sig")

    # Smoke-test staged portable exe then wipe any temp logs under data/
    rc3 = subprocess.run([str(stage / "Hibiki-Remote.exe"), "--dry-run"], check=False).returncode
    if rc3 != 0:
        raise RuntimeError(f"{pkg_name}: staged --dry-run failed with {rc3}")
    for p in list((stage / "data").iterdir()):
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()

    unpacked_mb = sum(f.stat().st_size for f in stage.rglob("*") if f.is_file()) / (1024 * 1024)

    zip_path = OUT_DIR / f"{pkg_name}.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr(f"{pkg_name}/data/", b"")
        for item in sorted(stage.rglob("*")):
            if item.is_file():
                arcname = f"{pkg_name}/" + item.relative_to(stage).as_posix()
                zf.write(item, arcname)

    zip_mb = zip_path.stat().st_size / (1024 * 1024)
    digest = _sha256_file(zip_path)

    shutil.rmtree(work_dir, ignore_errors=True)
    print(f"BUILT_OK variant={variant} unpacked_mb={unpacked_mb:.1f} zip_mb={zip_mb:.1f} sha256={digest}", flush=True)
    return zip_path, digest, unpacked_mb, zip_mb


def build_offline_asr_addon(version: str) -> tuple[pathlib.Path, str, float, float]:
    """Package the modular Offline ASR Engine Add-on ZIP for upgrading Lite → Full.

    Collects faster_whisper, ctranslate2, onnxruntime, tokenizers, av (+ DLL libs),
    huggingface_hub, and supporting runtime modules from the active venv's
    site-packages into ``dist-archive/Hibiki-Offline-ASR-Addon-<version>-win64.zip``.
    """

    import site

    pkg_name = f"Hibiki-Offline-ASR-Addon-{version}-win64"
    zip_path = OUT_DIR / f"{pkg_name}.zip"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    site_dirs = [pathlib.Path(p) for p in site.getsitepackages() if pathlib.Path(p).is_dir()]
    addon_entries = (
        "faster_whisper",
        "ctranslate2",
        "tokenizers",
        "onnxruntime",
        "av",
        "av.libs",
        "huggingface_hub",
        "tqdm",
        "yaml",
        "filelock",
        "fsspec",
        "packaging",
        "coloredlogs",
        "humanfriendly",
        "flatbuffers",
        "mpmath",
        "sympy",
        "numpy",
        "numpy.libs",
        "hf_xet",
    )

    stage = OUT_DIR / pkg_name
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)

    copied = 0
    for name in addon_entries:
        for base in site_dirs:
            src_dir = base / name
            src_file = base / f"{name}.py"
            if src_dir.is_dir():
                shutil.copytree(
                    src_dir,
                    stage / name,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "tests"),
                )
                copied += 1
                break
            if src_file.is_file():
                shutil.copy2(src_file, stage / src_file.name)
                copied += 1
                break

    if not ((stage / "faster_whisper").is_dir() and (stage / "ctranslate2").is_dir()):
        raise RuntimeError("Offline ASR add-on build missing faster_whisper or ctranslate2 in venv")

    unpacked_mb = sum(f.stat().st_size for f in stage.rglob("*") if f.is_file()) / (1024 * 1024)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in sorted(stage.rglob("*")):
            if item.is_file():
                arcname = item.relative_to(stage).as_posix()
                zf.write(item, arcname)
    zip_mb = zip_path.stat().st_size / (1024 * 1024)
    digest = _sha256_file(zip_path)
    shutil.rmtree(stage, ignore_errors=True)
    print(
        f"BUILT_OK variant=addon entries={copied} unpacked_mb={unpacked_mb:.1f} zip_mb={zip_mb:.1f} sha256={digest}",
        flush=True,
    )
    return zip_path, digest, unpacked_mb, zip_mb


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--variants",
        nargs="+",
        choices=("lite", "full", "addon"),
        default=["lite", "addon"],
    )
    args = parser.parse_args()

    version = VERSION_FILE.read_text(encoding="ascii").strip()
    # Clean legacy single-edition archive if present
    for old in (
        OUT_DIR / f"Hibiki-Remote-{version}-TW-Portable",
        OUT_DIR / f"Hibiki-Remote-{version}-TW-Portable.zip",
    ):
        if old.is_dir():
            shutil.rmtree(old)
        elif old.is_file():
            old.unlink()

    results = []
    for variant in args.variants:
        if variant == "addon":
            results.append((variant, *build_offline_asr_addon(version)))
        else:
            results.append((variant, *build_variant(variant, version)))

    sums_lines = [f"{digest}  {zip_path.name}\n" for _, zip_path, digest, _, _ in results]
    sums_path = OUT_DIR / "SHA256SUMS.txt"
    sums_path.write_text("".join(sums_lines), encoding="utf-8", newline="\n")
    print("ALL_EDITIONS_OK", sums_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
