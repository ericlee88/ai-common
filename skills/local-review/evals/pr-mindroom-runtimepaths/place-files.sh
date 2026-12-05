#!/usr/bin/env bash
# Recreates a real merged PR as a branch to review, with no later history
# (so the fix can't leak). Source: https://github.com/mindroom-ai/mindroom (MIT/Apache code is fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=2 https://github.com/mindroom-ai/mindroom 41c197162b504d9e91502c3ce03725a9ef419651
git checkout -q -B main 94d606be920e9d802b98010e0a6a7e349521fa27
git checkout -q -b review 41c197162b504d9e91502c3ce03725a9ef419651
git reflog expire --expire=now --all && git gc -q --prune=now
