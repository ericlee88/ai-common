#!/usr/bin/env bash
# Recreates a real merged PR as one commit on branch 'review' on top of its base on 'main',
# with no later history (so the fix can't leak). Source: https://github.com/DataTalksClub/relay (fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=1 https://github.com/DataTalksClub/relay 421f38840998e047a39281a51e4d0920b09a61c9 b8e3c0fe9d1b6d5b7fc1868f0dacc66462e6ba9a
git -c advice.detachedHead=false checkout -q 421f38840998e047a39281a51e4d0920b09a61c9
git branch -q -f main 421f38840998e047a39281a51e4d0920b09a61c9
git checkout -q main
git checkout -q -b review
git read-tree -u --reset b8e3c0fe9d1b6d5b7fc1868f0dacc66462e6ba9a
git -c user.name=pr-author -c user.email=pr@example.invalid commit -q -m "$(git log -1 --format=%B b8e3c0fe9d1b6d5b7fc1868f0dacc66462e6ba9a)"
git reflog expire --expire=now --all
git gc -q --prune=now
