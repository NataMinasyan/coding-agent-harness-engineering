We configured our job runner to make 3 attempts, but it only ever tries twice before giving up.
A flaky service that succeeds on its third try is always reported as failed. Jobs that succeed
on the first or second try are fine.
