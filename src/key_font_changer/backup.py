"""バックアップ作成・管理モジュール。"""

import shutil
from datetime import datetime
from pathlib import Path


def create_backup(keynote_path: Path, backup_dir: Path | None = None) -> Path:
    """
    .key ファイルのバックアップを作成する。

    Parameters
    ----------
    keynote_path : Path
        バックアップ対象の .key ファイル
    backup_dir : Path | None
        バックアップ先ディレクトリ。None の場合は同ディレクトリに作成

    Returns
    -------
    Path
        作成したバックアップファイルのパス
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = keynote_path.stem
    suffix = keynote_path.suffix

    if backup_dir is None:
        dest = keynote_path.with_name(f"{stem}_{ts}{suffix}.bak")
    else:
        backup_dir.mkdir(parents=True, exist_ok=True)
        dest = backup_dir / f"{stem}_{ts}{suffix}.bak"

    shutil.copy2(keynote_path, dest)
    return dest
