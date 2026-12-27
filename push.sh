#!/bin/bash
set -e
cd /tmp/emu-test
T="$(cat '/home/sandbox/.vault/github-token-agent-app-builds-30-days-repo-workflow-087399/password')"
git init -q
git add -A
git -c user.email=a@b -c user.name=ci commit -q -F /tmp/emu-test/COMMIT_MSG.txt
git push -q "https://x-access-token:$T@github.com/mahmmudbasha2014-boop/matube-emu-test.git" HEAD:main --force
echo PUSHED
