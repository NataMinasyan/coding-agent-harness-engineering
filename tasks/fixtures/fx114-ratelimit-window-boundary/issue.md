We allow each user 3 API requests per 10 seconds. A user whose first request was at
second 0 is still rejected at exactly second 10, even though ten full seconds have passed.
They only get through at 10.01 or later. Clients that retry on a fixed 10-second timer keep
getting rejected on their first retry.
