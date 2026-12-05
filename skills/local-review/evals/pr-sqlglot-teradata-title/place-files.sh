#!/usr/bin/env bash
# Recreates a real merged PR as one commit on branch 'review' on top of its base on 'main',
# with no later history (so the fix can't leak). Source: https://github.com/tobymao/sqlglot (fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=1 https://github.com/tobymao/sqlglot 6b1cfdeaae8cbeeb42bf2d9b3e27388eadd0f2f8 c14c9698e28527103b8a5cfe1c183d1334291d98
git -c advice.detachedHead=false checkout -q 6b1cfdeaae8cbeeb42bf2d9b3e27388eadd0f2f8
git branch -q -f main 6b1cfdeaae8cbeeb42bf2d9b3e27388eadd0f2f8
git checkout -q main
git checkout -q -b review
git read-tree -u --reset c14c9698e28527103b8a5cfe1c183d1334291d98
git -c user.name=pr-author -c user.email=pr@example.invalid commit -q -m "$(git log -1 --format=%B c14c9698e28527103b8a5cfe1c183d1334291d98)"
git reflog expire --expire=now --all
git gc -q --prune=now
