#!/usr/bin/env bash
# Recreates a real merged PR as one commit on branch 'review' on top of its base on 'main',
# with no later history (so the fix can't leak). Source: https://github.com/mindroom-ai/mindroom (fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=1 https://github.com/mindroom-ai/mindroom 94d606be920e9d802b98010e0a6a7e349521fa27 41c197162b504d9e91502c3ce03725a9ef419651
git -c advice.detachedHead=false checkout -q 94d606be920e9d802b98010e0a6a7e349521fa27
git branch -q -f main 94d606be920e9d802b98010e0a6a7e349521fa27
git checkout -q main
git checkout -q -b review
git read-tree -u --reset 41c197162b504d9e91502c3ce03725a9ef419651
git -c user.name=pr-author -c user.email=pr@example.invalid commit -q -m "$(git log -1 --format=%B 41c197162b504d9e91502c3ce03725a9ef419651)"
git reflog expire --expire=now --all
git gc -q --prune=now
