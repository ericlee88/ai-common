#!/usr/bin/env bash
# Recreates a real merged PR as one commit on branch 'review' on top of its base on 'main',
# with no later history (so the fix can't leak). Source: https://github.com/stablyai/orca (fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=1 https://github.com/stablyai/orca 419bff6eb00c99d95eecb9804cbc262f247cbfce e8c8d09d1071f6ccad6c429df434ce518083d4f7
git -c advice.detachedHead=false checkout -q 419bff6eb00c99d95eecb9804cbc262f247cbfce
git branch -q -f main 419bff6eb00c99d95eecb9804cbc262f247cbfce
git checkout -q main
git checkout -q -b review
git read-tree -u --reset e8c8d09d1071f6ccad6c429df434ce518083d4f7
git -c user.name=pr-author -c user.email=pr@example.invalid commit -q -m "$(git log -1 --format=%B e8c8d09d1071f6ccad6c429df434ce518083d4f7)"
git reflog expire --expire=now --all
git gc -q --prune=now
