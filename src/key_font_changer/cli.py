"""CLI エントリポイント。typer を使ったサブコマンド定義。"""

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from key_font_changer.applescript import change_fonts_via_applescript
from key_font_changer.backup import create_backup
from key_font_changer.fonts import list_postscript_fonts
from key_font_changer.iwa import change_fonts_in_iwa, find_remaining_fonts

app = typer.Typer(
    name="key-font-changer",
    help="Keynote (.key) ファイルのフォントを一括変更する macOS 専用ツール",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)


def _validate_key_file(path: Path) -> None:
    if not path.exists():
        err_console.print(f"[red]エラー:[/red] ファイルが見つかりません: {path}")
        raise typer.Exit(1)
    if path.suffix.lower() != ".key":
        err_console.print(f"[red]エラー:[/red] .key ファイルを指定してください: {path}")
        raise typer.Exit(1)


@app.command()
def change(
    keynote_file: Path = typer.Argument(..., help="変更対象の .key ファイル"),
    font_name: str = typer.Argument(..., help="変更後フォントの PostScript 名（例: HiraginoSans-W3）"),
    stage1_only: bool = typer.Option(False, "--stage1-only", help="AppleScript による変更のみ実行"),
    stage2_only: bool = typer.Option(False, "--stage2-only", help="IWA 直接編集のみ実行"),
    no_backup: bool = typer.Option(False, "--no-backup", help="バックアップを作成しない（危険）"),
    backup_dir: Path | None = typer.Option(None, "--backup-dir", help="バックアップ先ディレクトリ"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="詳細ログを出力"),
) -> None:
    """Keynote ファイルのフォントを一括変更する。

    Stage 1（AppleScript）と Stage 2（IWA 編集）を順に実行する。
    Keynote が開いている状態では Stage 1 のみ（--stage1-only）を推奨。
    Stage 2 は Keynote を閉じてから実行すること。
    """
    _validate_key_file(keynote_file)

    if stage1_only and stage2_only:
        err_console.print("[red]エラー:[/red] --stage1-only と --stage2-only は同時に指定できません")
        raise typer.Exit(1)

    console.print(f"\n[bold]KeyFontChanger[/bold]  {keynote_file.name}  →  [cyan]{font_name}[/cyan]\n")

    # バックアップ作成
    if not no_backup:
        backup_path = create_backup(keynote_file, backup_dir)
        console.print(f"[green]✓[/green] バックアップ作成: {backup_path}")

    # Stage 1: AppleScript
    if not stage2_only:
        console.print("\n[bold]Stage 1[/bold]: AppleScript でフォントを変更中...")
        result1 = change_fonts_via_applescript(
            keynote_file, font_name, verbose=verbose
        )
        if result1.success:
            console.print(f"[green]✓[/green] Stage 1 完了: {result1.changed_count} 箇所変更")
        else:
            for err in result1.errors:
                err_console.print(f"[red]✗[/red] Stage 1 エラー: {err}")
            if result1.stderr:
                err_console.print(result1.stderr)
            if not stage1_only:
                err_console.print("[yellow]Stage 1 失敗のため Stage 2 もスキップします[/yellow]")
                raise typer.Exit(1)

    # Stage 2: IWA 直接編集
    if not stage1_only:
        console.print("\n[bold]Stage 2[/bold]: IWA ファイルを直接編集中...")
        console.print("  [dim]（Keynote が開いている場合は閉じてから実行してください）[/dim]")
        result2 = change_fonts_in_iwa(keynote_file, font_name, verbose=verbose)
        if result2.errors:
            for err in result2.errors:
                err_console.print(f"[red]✗[/red] Stage 2 エラー: {err}")
            raise typer.Exit(1)
        console.print(
            f"[green]✓[/green] Stage 2 完了: "
            f"{len(result2.modified_files)} ファイル / {result2.total_replacements} 箇所変更"
        )
        if result2.skipped_files:
            console.print(f"  [yellow]スキップ:[/yellow] {', '.join(result2.skipped_files)}")

    console.print("\n[bold green]完了！[/bold green] Keynote で開き直して確認してください。")


@app.command("list-fonts")
def list_fonts(
    filter_str: str | None = typer.Option(None, "--filter", "-f", help="フィルタ文字列（部分一致）"),
    as_json: bool = typer.Option(False, "--json", help="JSON 形式で出力"),
) -> None:
    """インストール済みフォントの PostScript 名を一覧表示する。"""
    fonts = list_postscript_fonts(filter_str)

    if not fonts:
        console.print("[yellow]フォントが見つかりませんでした[/yellow]")
        raise typer.Exit(0)

    if as_json:
        import json
        print(json.dumps([
            {"postscript_name": f.postscript_name, "family": f.family, "style": f.style}
            for f in fonts
        ], ensure_ascii=False, indent=2))
        return

    table = Table(title=f"PostScript フォント名一覧（{len(fonts)} 件）")
    table.add_column("PostScript 名", style="cyan")
    table.add_column("ファミリー")
    table.add_column("スタイル")
    for f in fonts:
        table.add_row(f.postscript_name, f.family, f.style)
    console.print(table)


@app.command()
def verify(
    keynote_file: Path = typer.Argument(..., help="検証対象の .key ファイル"),
    expected_font: str = typer.Argument(..., help="期待するフォント PostScript 名"),
    show_remaining: bool = typer.Option(False, "--show-remaining", help="残存フォント名を表示"),
) -> None:
    """IWA を解析してフォントが期待値に統一されているか確認する。"""
    _validate_key_file(keynote_file)

    console.print(f"\n[bold]検証:[/bold] {keynote_file.name}  期待値: [cyan]{expected_font}[/cyan]\n")

    remaining = find_remaining_fonts(keynote_file, expected_font)

    if not remaining:
        console.print("[green bold]✓ すべての fontName が期待フォントで統一されています[/green bold]")
        raise typer.Exit(0)

    from collections import Counter
    counts = Counter(remaining)
    err_console.print(f"[red]✗ 期待フォント以外が {len(remaining)} 箇所残っています[/red]")

    if show_remaining:
        table = Table(title="残存フォント")
        table.add_column("フォント名", style="yellow")
        table.add_column("件数", justify="right")
        for font, cnt in counts.most_common():
            table.add_row(font, str(cnt))
        console.print(table)

    raise typer.Exit(1)
