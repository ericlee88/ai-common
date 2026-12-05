#!/usr/bin/env bash
# Recreates a real merged PR as a branch to review, with no later history
# (so the fix can't leak). Source: https://github.com/tobymao/sqlglot (MIT/Apache code is fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=2 https://github.com/tobymao/sqlglot c14c9698e28527103b8a5cfe1c183d1334291d98
git checkout -q -B main 6b1cfdeaae8cbeeb42bf2d9b3e27388eadd0f2f8
git checkout -q -b review c14c9698e28527103b8a5cfe1c183d1334291d98
git reflog expire --expire=now --all && git gc -q --prune=now
