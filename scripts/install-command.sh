#!/usr/bin/env bash
# Symlink the KeyFontChanger launcher into an arbitrary PATH directory.

set -euo pipefail

usage() {
  cat <<'EOF_USAGE'
Usage: scripts/install-command.sh [INSTALL_DIR] [COMMAND_NAME]

Examples:
  scripts/install-command.sh
  scripts/install-command.sh ~/.local/bin
  scripts/install-command.sh /opt/homebrew/bin key-font-changer

Default:
  INSTALL_DIR  ~/.local/bin
  COMMAND_NAME key-font-changer
EOF_USAGE
}

expand_path() {
  case "$1" in
    ~) printf '%s\n' "$HOME" ;;
    ~/*) printf '%s/%s\n' "$HOME" "${1#~/}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

absolute_dir() {
  local path="$1"
  mkdir -p "$path"
  cd -P "$path" >/dev/null 2>&1
  pwd
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  usage
  exit 0
fi

INSTALL_DIR="$(expand_path "${1:-~/.local/bin}")"
COMMAND_NAME="${2:-key-font-changer}"

SCRIPT_DIR="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
PROJECT_ROOT="$(cd -P "$SCRIPT_DIR/.." >/dev/null 2>&1 && pwd)"
LAUNCHER="$PROJECT_ROOT/bin/key-font-changer"
TARGET_DIR="$(absolute_dir "$INSTALL_DIR")"
TARGET="$TARGET_DIR/$COMMAND_NAME"

if [ ! -x "$LAUNCHER" ]; then
  echo "エラー: ランチャーが見つからないか実行可能ではありません: $LAUNCHER" >&2
  exit 1
fi

if [ -e "$TARGET" ] || [ -L "$TARGET" ]; then
  CURRENT_TARGET="$(readlink "$TARGET" 2>/dev/null || true)"
  if [ "$CURRENT_TARGET" != "$LAUNCHER" ]; then
    cat >&2 <<EOF_EXISTS
エラー: 既に別のファイルが存在します: $TARGET

上書きはしません。不要なら手動で退避/削除してから再実行してください。
EOF_EXISTS
    exit 1
  fi
else
  ln -s "$LAUNCHER" "$TARGET"
fi

cat <<EOF_DONE
インストール完了: $TARGET -> $LAUNCHER

使い方:
  $COMMAND_NAME --help
  $COMMAND_NAME list-fonts --filter Hiragino
  $COMMAND_NAME change presentation.key HiraginoSans-W3
EOF_DONE

case ":$PATH:" in
  *":$TARGET_DIR:"*) ;;
  *)
    cat <<EOF_PATH

注意: $TARGET_DIR は現在の PATH に含まれていません。
必要ならシェル設定に追記してください:
  export PATH="$TARGET_DIR:\$PATH"
EOF_PATH
    ;;
esac
