#!/usr/bin/env bash
# Recreates a real merged PR as a branch to review, with no later history
# (so the fix can't leak). Source: https://github.com/stablyai/orca (MIT/Apache code is fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=2 https://github.com/stablyai/orca e8c8d09d1071f6ccad6c429df434ce518083d4f7
git checkout -q -B main 419bff6eb00c99d95eecb9804cbc262f247cbfce
git checkout -q -b review e8c8d09d1071f6ccad6c429df434ce518083d4f7
git reflog expire --expire=now --all && git gc -q --prune=now
