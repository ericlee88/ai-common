#!/bin/sh
# Bootstrap ai-common skills into the current user's environment.
#
#   sh install.sh [--source DIR] [ai-skills install args...]   (default: --all)
#
# --source DIR  use an existing checkout (e.g. a cloud session's attached repo)
#               instead of cloning; ~/.agents/ai-common becomes a link to it.
# Env: AI_COMMON_REPO (clone URL), AI_SKILLS_NO_AUTOUPDATE=1 to skip hook/cron.
set -eu
REPO="${AI_COMMON_REPO:-https://github.com/ericlee88/ai-common.git}"
DEST="$HOME/.agents/ai-common"
SOURCE=""
if [ "${1:-}" = "--source" ]; then SOURCE=$(cd "$2" && pwd -P); shift 2; fi

mkdir -p "$HOME/.agents"
if [ -n "$SOURCE" ]; then
  if [ -e "$DEST" ] && [ ! -L "$DEST" ]; then
    echo "ai-common: $DEST exists and is not a link; using it instead of $SOURCE" >&2
  else
    ln -sfn "$SOURCE" "$DEST"
  fi
elif [ ! -d "$DEST/.git" ]; then
  git clone --quiet "$REPO" "$DEST"
fi

mkdir -p "$HOME/.local/bin"
ln -sfn "$DEST/bin/ai-skills" "$HOME/.local/bin/ai-skills"

[ $# -eq 0 ] && set -- --all
"$DEST/bin/ai-skills" install "$@"
[ "${AI_SKILLS_NO_AUTOUPDATE:-0}" = 1 ] || "$DEST/bin/ai-skills" autoupdate on
