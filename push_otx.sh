#!/bin/bash
set -e
cd /tmp/emu-test
T="$(cat '/home/sandbox/.vault/github-token-agent-app-builds-30-days-repo-workflow-087399/password')"
git add -A
if ! git diff --cached --quiet; then
  git -c user.email=a@b -c user.name=ci commit -q -F COMMIT_MSG.txt
fi
git push -q "https://x-access-token:$T@github.com/mahmmudbasha2014-boop/matube-emu-test.git" HEAD:otx --force
echo PUSHED-OTX
