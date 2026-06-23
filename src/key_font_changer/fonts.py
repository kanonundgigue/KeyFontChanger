"""インストール済みフォントの PostScript 名列挙モジュール。"""

import subprocess
from dataclasses import dataclass


@dataclass
class FontInfo:
    """フォント情報。"""

    postscript_name: str
    family: str
    style: str


def list_postscript_fonts(filter_str: str | None = None) -> list[FontInfo]:
    """
    インストール済みフォントの PostScript 名を列挙する。

    `fc-list` コマンドを使用するため、Homebrew 等で fontconfig が
    インストールされている必要がある。入っていない場合は `osascript`
    経由で NSFontManager からフォールバック取得する。

    Parameters
    ----------
    filter_str : str | None
        絞り込み文字列（部分一致・大小文字無視）。None の場合は全件返す

    Returns
    -------
    list[FontInfo]
        フォント情報のリスト
    """
    fonts = _list_via_fc_list()
    if not fonts:
        fonts = _list_via_osascript()

    if filter_str:
        lower = filter_str.lower()
        fonts = [f for f in fonts if lower in f.postscript_name.lower()]

    return sorted(fonts, key=lambda f: f.postscript_name)


def _list_via_fc_list() -> list[FontInfo]:
    """fc-list コマンドでフォント情報を取得する。"""
    try:
        proc = subprocess.run(
            ["fc-list", "--format=%{postscriptname}\\t%{family}\\t%{style}\\n"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        return []

    fonts: list[FontInfo] = []
    for line in proc.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 1 and parts[0].strip():
            ps = parts[0].strip()
            family = parts[1].strip() if len(parts) > 1 else ""
            style = parts[2].strip() if len(parts) > 2 else ""
            fonts.append(FontInfo(postscript_name=ps, family=family, style=style))
    return fonts


def _list_via_osascript() -> list[FontInfo]:
    """NSFontManager 経由でフォント一覧を取得する（fc-list が使えない場合のフォールバック）。"""
    script = (
        "use framework \"AppKit\"\n"
        "set mgr to current application's NSFontManager's sharedFontManager()\n"
        "set fnts to (mgr's availableFonts()) as list\n"
        "return fnts"
    )
    try:
        proc = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e",
             "var mgr = $.NSFontManager.sharedFontManager;"
             "var fonts = mgr.availableFonts;"
             "var arr = [];"
             "for (var i = 0; i < fonts.count; i++) { arr.push(fonts.objectAtIndex(i).js); }"
             "arr.sort().join('\\n');"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        return []

    fonts: list[FontInfo] = []
    for line in proc.stdout.splitlines():
        ps = line.strip()
        if ps:
            fonts.append(FontInfo(postscript_name=ps, family="", style=""))
    return fonts
