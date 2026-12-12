# retrykit

`retry(func, policy)` calls `func` until it succeeds or the policy gives up, sleeping with
exponential backoff between attempts. The last error is re-raised.
