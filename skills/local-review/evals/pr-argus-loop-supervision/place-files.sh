#!/usr/bin/env bash
# Recreates a real merged PR as one commit on branch 'review' on top of its base on 'main',
# with no later history (so the fix can't leak). Source: https://github.com/2Mundos/argus (fetched, not vendored).
set -eu
git init -q -b main .
git fetch -q --depth=1 https://github.com/2Mundos/argus 3877d8e1f44d9e2bfa777d895fcef86f4a88add9 d12d9698c80e3f4522515741a03a54b834a97f31
git -c advice.detachedHead=false checkout -q 3877d8e1f44d9e2bfa777d895fcef86f4a88add9
git branch -q -f main 3877d8e1f44d9e2bfa777d895fcef86f4a88add9
git checkout -q main
git checkout -q -b review
git read-tree -u --reset d12d9698c80e3f4522515741a03a54b834a97f31
git -c user.name=pr-author -c user.email=pr@example.invalid commit -q -m "$(git log -1 --format=%B d12d9698c80e3f4522515741a03a54b834a97f31)"
git reflog expire --expire=now --all
git gc -q --prune=now
