"""Stage 2: keynote-parser を使った IWA ファイルの直接編集モジュール。

.key ファイル（実体は ZIP）の Index/*.iwa（Snappy 圧縮 Protocol Buffers）を
keynote-parser の CLI 経由で YAML に展開・編集・再パックする。
Data/ エントリ（画像）には一切触れず、変更した IWA のみを元の ZIP に上書きする。
"""

import os
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class IWAEditResult:
    """IWA 編集結果。"""

    modified_files: list[str] = field(default_factory=list)
    total_replacements: int = 0
    skipped_files: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _replace_font_in_data(
    data: Any,
    old_font: str | None,
    new_font: str,
) -> int:
    """
    YAML パース済みデータを再帰的に走査して fontName フィールドを置換する。

    Parameters
    ----------
    data : Any
        YAML からロードした Python オブジェクト
    old_font : str | None
        置換前フォント名。None の場合はすべての fontName を置換
    new_font : str
        置換後フォント名

    Returns
    -------
    int
        置換した件数
    """
    count = 0
    if isinstance(data, dict):
        for key in list(data.keys()):
            val = data[key]
            if key == "fontName" and isinstance(val, str):
                if old_font is None or val == old_font:
                    data[key] = new_font
                    count += 1
            else:
                count += _replace_font_in_data(val, old_font, new_font)
    elif isinstance(data, list):
        for item in data:
            count += _replace_font_in_data(item, old_font, new_font)
    return count


def _keynote_parser_unpack(key_path: Path, output_dir: Path, timeout: int = 120) -> tuple[bool, str]:
    """
    keynote-parser unpack で .key を YAML ディレクトリに展開する。

    Parameters
    ----------
    key_path : Path
        展開対象の .key ファイル
    output_dir : Path
        展開先ディレクトリ
    timeout : int
        コマンドタイムアウト秒数

    Returns
    -------
    tuple[bool, str]
        (成功フラグ, stderr 文字列)
    """
    proc = subprocess.run(
        ["keynote-parser", "unpack", str(key_path), "--output", str(output_dir)],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode == 0, proc.stderr


def _keynote_parser_pack(input_dir: Path, output_key: Path, timeout: int = 120) -> tuple[bool, str]:
    """
    keynote-parser pack で YAML ディレクトリを .key に再パックする。

    Parameters
    ----------
    input_dir : Path
        パック元ディレクトリ
    output_key : Path
        出力する .key ファイルパス
    timeout : int
        コマンドタイムアウト秒数

    Returns
    -------
    tuple[bool, str]
        (成功フラグ, stderr 文字列)
    """
    proc = subprocess.run(
        ["keynote-parser", "pack", str(input_dir), str(output_key)],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode == 0, proc.stderr


def _update_zip_iwa_entries(
    original_key: Path,
    repacked_key: Path,
    iwa_names: list[str],
) -> None:
    """
    変更された IWA ファイルのみを元の .key ZIP に上書きする。

    Data/ エントリ（画像）を含む他のエントリはすべて元のまま保持する。
    atomic rename (os.replace) で安全に書き換える。

    Parameters
    ----------
    original_key : Path
        更新対象の元 .key ファイル
    repacked_key : Path
        新しい IWA を含む再パック済み .key ファイル
    iwa_names : list[str]
        更新する IWA エントリ名（例: ["Index/DocumentStylesheet.iwa"]）
    """
    new_iwa_data: dict[str, bytes] = {}
    with zipfile.ZipFile(repacked_key, "r") as zf_new:
        for name in iwa_names:
            if name in zf_new.namelist():
                new_iwa_data[name] = zf_new.read(name)

    # 元ファイルと同ディレクトリに一時 ZIP を作成（atomic rename のため）
    tmp_path = original_key.with_suffix(".tmp.key")
    try:
        with zipfile.ZipFile(original_key, "r") as zf_old, zipfile.ZipFile(
            tmp_path, "w"
        ) as zf_out:
            for item in zf_old.infolist():
                if item.filename in new_iwa_data:
                    # 変更 IWA は新しいバイト列で上書き
                    zf_out.writestr(item, new_iwa_data[item.filename])
                else:
                    # Data/ 含む他エントリはそのままコピー
                    zf_out.writestr(item, zf_old.read(item.filename))
        os.replace(tmp_path, original_key)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def change_fonts_in_iwa(
    keynote_path: Path,
    target_font: str,
    old_font: str | None = None,
    *,
    dry_run: bool = False,
    verbose: bool = False,
    timeout: int = 120,
) -> IWAEditResult:
    """
    .key ファイルの IWA を解析してフォント名を置換する。

    keynote-parser で YAML に展開 → fontName フィールドを置換 → 再パック →
    変更した IWA のみを元の ZIP に上書き、という順で処理する。

    Parameters
    ----------
    keynote_path : Path
        変更対象の .key ファイル
    target_font : str
        変更後のフォント PostScript 名
    old_font : str | None
        置換前フォント名。None の場合はすべての fontName を置換
    dry_run : bool
        True の場合、置換件数の計算のみ行い実際のファイル変更はしない
    verbose : bool
        True の場合、詳細ログを出力する
    timeout : int
        keynote-parser コマンドのタイムアウト秒数

    Returns
    -------
    IWAEditResult
        編集結果
    """
    result = IWAEditResult()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        unpacked_dir = tmpdir_path / "unpacked"
        repacked_key = tmpdir_path / "repacked.key"

        # 1. keynote-parser unpack
        ok, stderr = _keynote_parser_unpack(keynote_path, unpacked_dir, timeout)
        if not ok:
            result.errors.append(f"keynote-parser unpack 失敗: {stderr}")
            return result

        index_dir = unpacked_dir / "Index"
        if not index_dir.exists():
            result.errors.append("展開後に Index/ ディレクトリが見つかりません")
            return result

        # 2. Index/*.yaml の fontName フィールドを置換
        yaml_files = sorted(index_dir.glob("*.yaml"))
        for yaml_path in yaml_files:
            try:
                with open(yaml_path, encoding="utf-8") as f:
                    data = yaml.safe_load(f)
            except Exception as e:
                result.skipped_files.append(yaml_path.name)
                if verbose:
                    print(f"  スキップ: {yaml_path.name} ({e})")
                continue

            n = _replace_font_in_data(data, old_font, target_font)
            if n > 0:
                iwa_name = f"Index/{yaml_path.stem}.iwa"
                result.modified_files.append(iwa_name)
                result.total_replacements += n
                if not dry_run:
                    with open(yaml_path, "w", encoding="utf-8") as f:
                        yaml.dump(data, f, allow_unicode=True, sort_keys=False)
                if verbose:
                    print(f"  {yaml_path.name}: {n} 箇所置換")

        if dry_run or not result.modified_files:
            return result

        # 3. keynote-parser pack で再パック
        ok, stderr = _keynote_parser_pack(unpacked_dir, repacked_key, timeout)
        if not ok:
            result.errors.append(f"keynote-parser pack 失敗: {stderr}")
            return result

        # 4. 変更した IWA のみを元の .key に上書き（Data/ 保護）
        _update_zip_iwa_entries(
            original_key=keynote_path,
            repacked_key=repacked_key,
            iwa_names=result.modified_files,
        )

    return result


def find_remaining_fonts(keynote_path: Path, expected_font: str, timeout: int = 120) -> list[str]:
    """
    .key ファイルの IWA を解析して期待フォント以外の fontName を列挙する。

    Parameters
    ----------
    keynote_path : Path
        検証対象の .key ファイル
    expected_font : str
        期待するフォント PostScript 名
    timeout : int
        keynote-parser コマンドのタイムアウト秒数

    Returns
    -------
    list[str]
        期待フォント以外に見つかった fontName 値のリスト（重複あり）
    """
    remaining: list[str] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        unpacked_dir = Path(tmpdir) / "unpacked"
        ok, _ = _keynote_parser_unpack(keynote_path, unpacked_dir, timeout)
        if not ok:
            return []

        index_dir = unpacked_dir / "Index"
        for yaml_path in sorted(index_dir.glob("*.yaml")):
            try:
                with open(yaml_path, encoding="utf-8") as f:
                    data = yaml.safe_load(f)
            except Exception:
                continue
            _collect_unexpected_fonts(data, expected_font, remaining)

    return remaining


def _collect_unexpected_fonts(data: Any, expected_font: str, out: list[str]) -> None:
    """再帰的に走査して期待フォント以外の fontName を収集する。"""
    if isinstance(data, dict):
        for key, val in data.items():
            if key == "fontName" and isinstance(val, str) and val != expected_font:
                out.append(val)
            else:
                _collect_unexpected_fonts(val, expected_font, out)
    elif isinstance(data, list):
        for item in data:
            _collect_unexpected_fonts(item, expected_font, out)
