"""Stage 1: AppleScript 経由で Keynote の全テキストフォントを変更するモジュール。"""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AppleScriptResult:
    """AppleScript 実行結果。"""

    success: bool
    changed_count: int = 0
    errors: list[str] = field(default_factory=list)
    stderr: str = ""


# フォント名を引数として受け取り全オブジェクトを再帰的に走査する AppleScript テンプレート。
# グループ内テキスト・表セル・プレースホルダすべてをカバーする。
_APPLESCRIPT_TEMPLATE = """\
on setFont(obj, f)
    set n to 0
    tell application "Keynote"
        try
            set font of object text of obj to f
            set n to n + 1
        end try
        try
            repeat with c in cells of obj
                try
                    set font of c to f
                    set n to n + 1
                end try
            end repeat
        end try
        try
            repeat with child in iWork items of obj
                set n to n + (my setFont(child, f))
            end repeat
        end try
    end tell
    return n
end setFont

set targetFont to "{font_name}"
set totalChanged to 0
set keyPath to POSIX file "{keynote_path}"

tell application "Keynote"
    set theDoc to open keyPath
    repeat with theSlide in slides of theDoc
        repeat with theItem in iWork items of theSlide
            set totalChanged to totalChanged + (my setFont(theItem, targetFont))
        end repeat
        try
            set totalChanged to totalChanged + (my setFont(default title item of theSlide, targetFont))
        end try
        try
            set totalChanged to totalChanged + (my setFont(default body item of theSlide, targetFont))
        end try
    end repeat
    save theDoc
    close theDoc
end tell

return totalChanged
"""


def change_fonts_via_applescript(
    keynote_path: Path,
    target_font: str,
    *,
    timeout: int = 300,
    verbose: bool = False,
) -> AppleScriptResult:
    """
    AppleScript 経由で Keynote ファイルの全テキストフォントを変更する。

    フォント名は PostScript 名（例: HiraginoSans-W3）で指定すること。
    ファミリー名（例: ヒラギノ角ゴ）では変更が反映されない場合がある。

    Parameters
    ----------
    keynote_path : Path
        変更対象の .key ファイル（絶対パス推奨）
    target_font : str
        変更後のフォント PostScript 名
    timeout : int
        osascript コマンドのタイムアウト秒数
    verbose : bool
        True の場合、変更件数をログ出力する

    Returns
    -------
    AppleScriptResult
        実行結果
    """
    # AppleScript 内に埋め込むため " をエスケープ
    safe_font = target_font.replace('"', '\\"')
    safe_path = str(keynote_path.resolve()).replace('"', '\\"')

    script = _APPLESCRIPT_TEMPLATE.format(font_name=safe_font, keynote_path=safe_path)

    try:
        proc = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return AppleScriptResult(
            success=False,
            errors=[f"osascript がタイムアウトしました（{timeout}秒）"],
        )
    except FileNotFoundError:
        return AppleScriptResult(
            success=False,
            errors=["osascript が見つかりません。macOS 上で実行してください"],
        )

    if proc.returncode != 0:
        return AppleScriptResult(
            success=False,
            errors=[f"AppleScript エラー (exit {proc.returncode})"],
            stderr=proc.stderr,
        )

    changed = 0
    try:
        changed = int(proc.stdout.strip())
    except ValueError:
        pass

    if verbose:
        print(f"  Stage 1: {changed} 箇所のフォントを変更しました")

    return AppleScriptResult(success=True, changed_count=changed, stderr=proc.stderr)
