#!/usr/bin/env python3
"""
Converts PNG icons from zagnut531/macOS-27-Icons into valid Android Icon Pack
drawables and XML metadata (appfilter.xml, drawable.xml, icon_pack.xml).
"""
import argparse
import os
import re
import shutil
import unicodedata
from pathlib import Path
from xml.sax.saxutils import quoteattr
from PIL import Image

# Higher score = preferred when duplicate icon names appear across releases
FOLDER_PRIORITY_RULES = [
    (r"^27\.(\d+)$", lambda m: 1000 + int(m.group(1)) * 10),
    (r"^apple\s*apps$", lambda m: 950),
    (r"^creator\s*studio$", lambda m: 920),
    (r"^beta\s*(\d+)", lambda m: 100 + int(m.group(1)) * 10),
]

JAVA_KEYWORDS = {
    "abstract", "assert", "boolean", "break", "byte", "case", "catch", "char",
    "class", "const", "continue", "default", "do", "double", "else", "enum",
    "extends", "final", "finally", "float", "for", "goto", "if", "implements",
    "import", "instanceof", "int", "interface", "long", "native", "new",
    "package", "private", "protected", "public", "return", "short", "static",
    "strictfp", "super", "switch", "synchronized", "this", "throw", "throws",
    "transient", "try", "void", "volatile", "while", "true", "false", "null",
}

SKIP_FILENAME_PATTERNS = [
    r"icon[_\s-]*changes",
    r"comparison",
    r"screenshot",
    r"^readme",
    r"^preview",
]

# Maps common macOS icon name keys -> list of Android ComponentInfo strings
APP_MAPPINGS = {
    "safari": [
        "ComponentInfo{com.android.chrome/com.google.android.apps.chrome.Main}",
        "ComponentInfo{com.sec.android.app.sbrowser/com.sec.android.app.sbrowser.SBrowserMainActivity}",
        "ComponentInfo{org.mozilla.firefox/org.mozilla.firefox.App}",
        "ComponentInfo{com.microsoft.emmx/com.microsoft.ruby.Main}",
        "ComponentInfo{com.brave.browser/com.google.android.apps.chrome.Main}",
        "ComponentInfo{com.heytap.browser/com.android.browser.BrowserActivity}",
        "ComponentInfo{com.mi.globalbrowser/com.android.browser.BrowserActivity}",
    ],
    "finder": [
        "ComponentInfo{com.google.android.apps.nbu.files/com.google.android.apps.nbu.files.home.HomeActivity}",
        "ComponentInfo{com.google.android.documentsui/com.android.documentsui.files.FilesActivity}",
        "ComponentInfo{com.sec.android.app.myfiles/com.sec.android.app.myfiles.external.ui.MainActivity}",
        "ComponentInfo{com.coloros.filemanager/com.coloros.filemanager.MainActivity}",
        "ComponentInfo{com.mi.android.globalFileexplorer/com.android.fileexplorer.FileExplorerTabActivity}",
    ],
    "app_store": [
        "ComponentInfo{com.android.vending/com.android.vending.AssetBrowserActivity}",
        "ComponentInfo{com.sec.android.app.samsungapps/com.sec.android.app.samsungapps.SamsungAppsMainActivity}",
    ],
    "settings": [
        "ComponentInfo{com.android.settings/com.android.settings.Settings}",
    ],
    "system_settings": [
        "ComponentInfo{com.android.settings/com.android.settings.Settings}",
    ],
    "mail": [
        "ComponentInfo{com.google.android.gm/com.google.android.gm.ConversationListActivityGmail}",
        "ComponentInfo{com.microsoft.office.outlook/com.microsoft.office.outlook.MainActivity}",
        "ComponentInfo{com.samsung.android.email.provider/com.samsung.android.email.ui.activity.MessageListXL}",
    ],
    "messages": [
        "ComponentInfo{com.google.android.apps.messaging/com.google.android.apps.messaging.ui.ConversationListActivity}",
        "ComponentInfo{com.samsung.android.messaging/com.android.mms.ui.ConversationComposer}",
        "ComponentInfo{com.android.mms/com.android.mms.ui.ConversationList}",
    ],
    "photos": [
        "ComponentInfo{com.google.android.apps.photos/com.google.android.apps.photos.home.HomeActivity}",
        "ComponentInfo{com.sec.android.gallery3d/com.samsung.android.gallery.app.activity.GalleryActivity}",
        "ComponentInfo{com.coloros.gallery3d/com.coloros.gallery3d.app.MainActivity}",
        "ComponentInfo{com.oneplus.gallery/com.oneplus.gallery.OPGalleryActivity}",
        "ComponentInfo{com.miui.gallery/com.miui.gallery.activity.HomePageActivity}",
    ],
    "camera": [
        "ComponentInfo{com.android.camera/com.android.camera.Camera}",
        "ComponentInfo{com.sec.android.app.camera/com.sec.android.app.camera.Camera}",
        "ComponentInfo{com.google.android.GoogleCamera/com.android.camera.CameraLauncher}",
        "ComponentInfo{com.oplus.camera/com.oplus.camera.Camera}",
    ],
    "calendar": [
        "ComponentInfo{com.google.android.calendar/com.android.calendar.AllInOneActivity}",
        "ComponentInfo{com.samsung.android.calendar/com.samsung.android.app.calendar.activity.MainActivity}",
        "ComponentInfo{com.coloros.calendar/com.android.calendar.AllInOneActivity}",
    ],
    "calculator": [
        "ComponentInfo{com.google.android.calculator/com.android.calculator2.Calculator}",
        "ComponentInfo{com.sec.android.app.popupcalculator/com.sec.android.app.popupcalculator.Calculator}",
        "ComponentInfo{com.coloros.calculator/com.android.calculator2.Calculator}",
        "ComponentInfo{com.miui.calculator/com.miui.calculator.cal.CalculatorActivity}",
    ],
    "clock": [
        "ComponentInfo{com.google.android.deskclock/com.android.deskclock.DeskClock}",
        "ComponentInfo{com.sec.android.app.clockpackage/com.sec.android.app.clockpackage.ClockPackage}",
        "ComponentInfo{com.coloros.alarmclock/com.coloros.alarmclock.AlarmClock}",
    ],
    "notes": [
        "ComponentInfo{com.google.android.keep/com.google.android.keep.activities.BrowseActivity}",
        "ComponentInfo{com.samsung.android.app.notes/com.samsung.android.app.notes.memolist.MemoListActivity}",
        "ComponentInfo{com.coloros.note/com.nearme.note.main.MainActivity}",
        "ComponentInfo{md.obsidian/md.obsidian.MainActivity}",
        "ComponentInfo{notion.id/notion.local.id.MainActivity}",
    ],
    "reminders": [
        "ComponentInfo{com.google.android.apps.tasks/com.google.android.apps.tasks.ui.TaskListsActivity}",
        "ComponentInfo{com.microsoft.todos/com.microsoft.todos.ui.LaunchActivity}",
        "ComponentInfo{com.samsung.android.app.reminder/com.samsung.android.app.reminder.ui.LaunchMainActivity}",
    ],
    "contacts": [
        "ComponentInfo{com.google.android.contacts/com.android.contacts.activities.PeopleActivity}",
        "ComponentInfo{com.samsung.android.app.contacts/com.samsung.android.contacts.contactslist.PeopleActivity}",
    ],
    "maps": [
        "ComponentInfo{com.google.android.apps.maps/com.google.android.maps.MapsActivity}",
    ],
    "music": [
        "ComponentInfo{com.google.android.apps.youtube.music/com.google.android.apps.youtube.music.activities.MusicActivity}",
        "ComponentInfo{com.spotify.music/com.spotify.music.MainActivity}",
        "ComponentInfo{com.apple.android.music/com.apple.android.music.onboarding.activities.SplashActivity}",
        "ComponentInfo{com.sec.android.app.music/com.sec.android.app.music.common.activity.MusicMainActivity}",
    ],
    "podcasts": [
        "ComponentInfo{com.google.android.apps.podcasts/com.google.android.apps.podcasts.PodcastsActivity}",
        "ComponentInfo{com.spotify.music/com.spotify.music.MainActivity}",
    ],
    "tv": [
        "ComponentInfo{com.google.android.youtube/com.google.android.youtube.app.honeycomb.Shell$HomeActivity}",
        "ComponentInfo{com.google.android.videos/com.google.android.youtube.videos.EntryPoint}",
        "ComponentInfo{com.netflix.mediaclient/com.netflix.mediaclient.ui.launch.UIWebViewActivity}",
    ],
    "books": [
        "ComponentInfo{com.google.android.apps.books/com.google.android.apps.books.app.BooksActivity}",
        "ComponentInfo{com.amazon.kindle/com.amazon.kindle.UpgradePage}",
    ],
    "weather": [
        "ComponentInfo{com.sec.android.daemonapp/com.sec.android.daemonapp.app.MainActivity}",
        "ComponentInfo{com.google.android.apps.weather/com.google.android.apps.weather.HomeActivity}",
        "ComponentInfo{com.coloros.weather2/com.coloros.weather.main.view.WeatherMainActivity}",
    ],
    "voice_memos": [
        "ComponentInfo{com.google.android.apps.recorder/com.google.android.apps.recorder.ui.recordings.RecordingsActivity}",
        "ComponentInfo{com.sec.android.app.voicenote/com.sec.android.app.voicenote.main.VNMainActivity}",
        "ComponentInfo{com.coloros.soundrecorder/com.coloros.soundrecorder.SoundRecorder}",
    ],
    "facetime": [
        "ComponentInfo{com.google.android.apps.tachyon/com.google.android.apps.tachyon.MainActivity}",
        "ComponentInfo{us.zoom.videomeetings/com.zipow.videobox.LauncherActivity}",
        "ComponentInfo{com.google.android.apps.meetings/com.google.android.apps.meetings.splash.SplashActivity}",
    ],
    "phone": [
        "ComponentInfo{com.google.android.dialer/com.google.android.dialer.extensions.GoogleDialtactsActivity}",
        "ComponentInfo{com.samsung.android.dialer/com.samsung.android.dialer.DialtactsActivity}",
    ],
    "terminal": [
        "ComponentInfo{com.termux/com.termux.app.TermuxActivity}",
    ],
    "passwords": [
        "ComponentInfo{com.x8bit.bitwarden/com.x8bit.bitwarden.MainActivity}",
        "ComponentInfo{com.onepassword.android/com.onepassword.android.client.activity.UnlockActivity}",
    ],
    "translate": [
        "ComponentInfo{com.google.android.apps.translate/com.google.android.apps.translate.TranslateActivity}",
    ],
    "preview": [
        "ComponentInfo{com.google.android.apps.docs/com.google.android.apps.docs.app.NewMainProxyActivity}",
        "ComponentInfo{com.adobe.reader/com.adobe.reader.AdobeReader}",
    ],
    "freeform": [
        "ComponentInfo{com.google.android.apps.docs.editors.docs/com.google.android.apps.docs.app.NewMainProxyActivity}",
    ],
    "shortcuts": [
        "ComponentInfo{com.llamalab.automate/com.llamalab.automate.FlowListActivity}",
        "ComponentInfo{net.dinglisch.android.taskerm/net.dinglisch.android.taskerm.Tasker}",
    ],
    "home": [
        "ComponentInfo{com.google.android.apps.chromecast.app/com.google.android.apps.chromecast.app.DiscoveryActivity}",
    ],
    "quicktime_player": [
        "ComponentInfo{org.videolan.vlc/org.videolan.vlc.StartActivity}",
        "ComponentInfo{com.mxtech.videoplayer.ad/com.mxtech.videoplayer.ad.ActivityWelcomeMX}",
    ],
    "chrome": [
        "ComponentInfo{com.android.chrome/com.google.android.apps.chrome.Main}",
    ],
    "firefox": [
        "ComponentInfo{org.mozilla.firefox/org.mozilla.firefox.App}",
    ],
    "discord": [
        "ComponentInfo{com.discord/com.discord.main.MainDefault}",
    ],
    "spotify": [
        "ComponentInfo{com.spotify.music/com.spotify.music.MainActivity}",
    ],
    "telegram": [
        "ComponentInfo{org.telegram.messenger/org.telegram.ui.LaunchActivity}",
    ],
    "whatsapp": [
        "ComponentInfo{com.whatsapp/com.whatsapp.Main}",
    ],
    "youtube": [
        "ComponentInfo{com.google.android.youtube/com.google.android.youtube.app.honeycomb.Shell$HomeActivity}",
    ],
}

# Preferred launcher icon names in priority order
LAUNCHER_ICON_CANDIDATES = [
    "finder",
    "app_store",
    "system_settings",
    "settings",
    "safari",
    "photos",
]


def top_folder_score(rel_parts):
    if not rel_parts:
        return -1
    top = rel_parts[0].strip().lower()
    for pat, fn in FOLDER_PRIORITY_RULES:
        m = re.match(pat, top, flags=re.IGNORECASE)
        if m:
            return fn(m)
    return 500


def should_skip_file(path: Path, source_root: Path):
    rel = path.relative_to(source_root)
    # Skip hidden directories (like .git)
    if any(part.startswith(".") for part in rel.parts):
        return True
    # Skip root-level changelog images
    if len(rel.parts) == 1:
        return True
    stem_low = path.stem.lower()
    for pat in SKIP_FILENAME_PATTERNS:
        if re.search(pat, stem_low):
            return True
    return False


def sanitize_res_name(stem: str) -> str:
    # Strip trailing ".app" or resolution tags
    s = re.sub(r"\.app$", "", stem, flags=re.IGNORECASE)
    s = re.sub(r"\s*\(\s*\d+x\d+\s*\)", "", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    s = re.sub(r"_+", "_", s)
    if not s:
        s = "icon"
    if s[0].isdigit():
        s = "ic_" + s
    if s in JAVA_KEYWORDS:
        s = s + "_icon"
    # Keep Android resource names reasonably short
    return s[:60].rstrip("_")


def is_valid_icon_image(img_path: Path):
    try:
        with Image.open(img_path) as im:
            w, h = im.size
            if w < 32 or h < 32:
                return False
            ratio = w / float(h)
            if ratio < 0.7 or ratio > 1.4:
                return False
            return True
    except Exception:
        return False


def save_resized_png(src: Path, dst: Path, size: int):
    with Image.open(src) as im:
        rgba = im.convert("RGBA")
        # Fit preserving aspect ratio centered inside a square canvas
        w, h = rgba.size
        if w != h:
            side = max(w, h)
            canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
            canvas.paste(rgba, ((side - w) // 2, (side - h) // 2))
            rgba = canvas
        if rgba.size != (size, size):
            rgba = rgba.resize((size, size), Image.Resampling.LANCZOS)
        rgba.save(dst, format="PNG", optimize=True)


def write_xml_files(project: Path, drawable_names: list[str], app_label: str):
    xml_dir = project / "app/src/main/res/xml"
    values_dir = project / "app/src/main/res/values"
    assets_dir = project / "app/src/main/assets"
    xml_dir.mkdir(parents=True, exist_ok=True)
    values_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    # 1. strings.xml
    safe_label = (
        app_label.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    (values_dir / "strings.xml").write_text(
        f'<?xml version="1.0" encoding="utf-8"?>\n'
        f"<resources>\n"
        f'    <string name="app_name">{safe_label}</string>\n'
        f"</resources>\n",
        encoding="utf-8",
    )

    # 2. drawable.xml
    drawable_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<resources>",
        "    <version>1</version>",
        '    <category title="macOS 27 Icons" />',
    ]
    for name in drawable_names:
        drawable_lines.append(f"    <item drawable={quoteattr(name)} />")
    drawable_lines.append("</resources>")
    (xml_dir / "drawable.xml").write_text("\n".join(drawable_lines) + "\n", encoding="utf-8")

    # 3. icon_pack.xml (string-array in values/ for Apex/ADW/etc.)
    array_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<resources>",
        '    <string-array name="icon_pack" translatable="false">',
    ]
    for name in drawable_names:
        array_lines.append(f"        <item>{name}</item>")
    array_lines.append("    </string-array>")
    array_lines.append("</resources>")
    (values_dir / "icon_pack.xml").write_text("\n".join(array_lines) + "\n", encoding="utf-8")

    # 4. appfilter.xml (both res/xml/ and assets/)
    available = set(drawable_names)
    appfilter_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<resources>",
        '    <iconback img1="" />',
        '    <scale factor="1.0" />',
    ]
    # Remove empty iconback line so launchers do not look up an empty drawable
    appfilter_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<resources>",
        '    <scale factor="1.0" />',
    ]

    mapped_components = set()
    mapped_pairs = []
    for key, components in APP_MAPPINGS.items():
        matched_name = None
        if key in available:
            matched_name = key
        else:
            # Soft fallback for variants like "safari_beta" or "apple_music"
            candidates = [n for n in drawable_names if n == f"apple_{key}" or n.startswith(f"{key}_")]
            if candidates:
                matched_name = candidates[0]
        if matched_name:
            for comp in components:
                if comp not in mapped_components:
                    mapped_components.add(comp)
                    mapped_pairs.append((comp, matched_name))
                    appfilter_lines.append(
                        f"    <item component={quoteattr(comp)} drawable={quoteattr(matched_name)} />"
                    )
    appfilter_lines.append("</resources>")
    appfilter_xml = "\n".join(appfilter_lines) + "\n"
    (xml_dir / "appfilter.xml").write_text(appfilter_xml, encoding="utf-8")
    (assets_dir / "appfilter.xml").write_text(appfilter_xml, encoding="utf-8")
    return mapped_pairs


def generate_launcher_icons(project: Path, drawable_dir: Path, drawable_names: list[str]):
    chosen = None
    for cand in LAUNCHER_ICON_CANDIDATES:
        if cand in drawable_names:
            chosen = drawable_dir / f"{cand}.png"
            break
    if chosen is None and drawable_names:
        chosen = drawable_dir / f"{drawable_names[0]}.png"

    mipmap_sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    res_root = project / "app/src/main/res"
    for folder, px in mipmap_sizes.items():
        out_dir = res_root / folder
        out_dir.mkdir(parents=True, exist_ok=True)
        dst = out_dir / "ic_launcher.png"
        if chosen and chosen.exists():
            save_resized_png(chosen, dst, px)
        else:
            img = Image.new("RGBA", (px, px), (28, 114, 244, 255))
            img.save(dst, format="PNG")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--include-older-betas", default="true")
    parser.add_argument("--app-label", default="macOS 27 Icons")
    args = parser.parse_args()

    source_root = Path(args.source).resolve()
    project = Path(args.project).resolve()
    include_older = str(args.include_older_betas).strip().lower() not in ("false", "0", "no")

    drawable_dir = project / "app/src/main/res/drawable-nodpi"
    if drawable_dir.exists():
        shutil.rmtree(drawable_dir)
    drawable_dir.mkdir(parents=True, exist_ok=True)

    # Gather all candidate PNGs ranked by folder release score
    # Keep newest version per sanitized name
    chosen_by_name = {}
    all_pngs = sorted(source_root.rglob("*.png"))
    skipped = 0
    for png in all_pngs:
        if should_skip_file(png, source_root):
            skipped += 1
            continue
        rel = png.relative_to(source_root)
        score = top_folder_score(rel.parts)
        if not include_older and score < 900:
            skipped += 1
            continue
        if not is_valid_icon_image(png):
            skipped += 1
            continue

        base_name = sanitize_res_name(png.stem)
        # Disambiguate if dark/tinted/light subfolder variants exist inside the same release tier
        parent_str = "/".join(p.lower() for p in rel.parts[1:-1])
        if "dark" in parent_str and not base_name.endswith("_dark"):
            base_name = f"{base_name}_dark"[:60].rstrip("_")
        elif "clear" in parent_str and not base_name.endswith("_clear"):
            base_name = f"{base_name}_clear"[:60].rstrip("_")
        elif "tinted" in parent_str and not base_name.endswith("_tinted"):
            base_name = f"{base_name}_tinted"[:60].rstrip("_")

        # Prefer higher release score; tie-break by larger file size (higher detail)
        rank = (score, png.stat().st_size, -len(rel.parts))
        prev = chosen_by_name.get(base_name)
        if prev is None or rank > prev[0]:
            chosen_by_name[base_name] = (rank, png, str(rel))

    if not chosen_by_name:
        raise RuntimeError(f"No valid PNG icons found in {source_root}")

    drawable_names = sorted(chosen_by_name.keys())
    for name in drawable_names:
        _, src_path, _ = chosen_by_name[name]
        save_resized_png(src_path, drawable_dir / f"{name}.png", args.size)

    mapped_pairs = write_xml_files(project, drawable_names, args.app_label)
    generate_launcher_icons(project, drawable_dir, drawable_names)

    summary_lines = [
        f"Source: zagnut531/macOS-27-Icons",
        f"Icon size: {args.size}x{args.size}px",
        f"Total icons packed: {len(drawable_names)}",
        f"Skipped files (non-icons/older duplicates/root previews): {skipped}",
        f"Auto-mapped Android components: {len(mapped_pairs)}",
        "",
        "=== Auto-mapped components ===",
    ]
    for comp, dname in mapped_pairs:
        summary_lines.append(f"  {dname} -> {comp}")
    summary_lines.append("")
    summary_lines.append("=== All drawables ===")
    for dname in drawable_names:
        summary_lines.append(f"  {dname} ({chosen_by_name[dname][2]})")

    (project / "icon_summary.txt").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print(f"Prepared {len(drawable_names)} icons ({len(mapped_pairs)} auto-mapped components).")


if __name__ == "__main__":
    main()
