#!/usr/bin/env bash
# Recreates a real merged PR as one commit on branch 'review' on top of its base on 'main',
# with no later history (so the fix can't leak). Source: https://github.com/skrub-data/skrub (fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=1 https://github.com/skrub-data/skrub b92084f5ec0e1c8000067a2d2ff31b673871ec5b 29aa183d897ec1bceee37cfb2b49f896aa030e63
git -c advice.detachedHead=false checkout -q b92084f5ec0e1c8000067a2d2ff31b673871ec5b
git branch -q -f main b92084f5ec0e1c8000067a2d2ff31b673871ec5b
git checkout -q main
git checkout -q -b review
git read-tree -u --reset 29aa183d897ec1bceee37cfb2b49f896aa030e63
git -c user.name=pr-author -c user.email=pr@example.invalid commit -q -m "$(git log -1 --format=%B 29aa183d897ec1bceee37cfb2b49f896aa030e63)"
git reflog expire --expire=now --all
git gc -q --prune=now
