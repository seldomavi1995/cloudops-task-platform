from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "cloudops_http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "cloudops_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

CACHE_OPERATIONS_TOTAL = Counter(
    "cloudops_cache_operations_total",
    "Total Redis cache operations by outcome",
    ["operation", "result"],
)

TASKS_BY_STATUS = Gauge(
    "cloudops_tasks_by_status",
    "Current count of operational tasks grouped by status",
    ["status"],
)
