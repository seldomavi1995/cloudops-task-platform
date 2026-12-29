import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text

from app.cache import get_cache
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.metrics import HTTP_REQUEST_DURATION_SECONDS, HTTP_REQUESTS_TOTAL
from app.models import Task
from app.routers.tasks import router as tasks_router
from app.schemas import HealthResponse, ReadinessResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()

SEED_TASKS = [
    {
        "title": "Enable EKS IRSA for External Secrets Operator",
        "description": "Bind IAM role via OIDC provider to eliminate static AWS keys in pods.",
        "status": "in_progress",
        "priority": "high",
        "service": "eks-cluster",
    },
    {
        "title": "Tune Prometheus alert thresholds for P95 latency",
        "description": "Set warning threshold at 300ms for 5m and critical page at 750ms.",
        "status": "todo",
        "priority": "medium",
        "service": "observability",
    },
    {
        "title": "Verify RDS automated snapshot restore drill",
        "description": "Confirm RPO <= 5m and RTO <= 20m in staging VPC before prod cutover.",
        "status": "resolved",
        "priority": "critical",
        "service": "postgres-rds",
    },
]


def _seed_initial_data() -> None:
    db = SessionLocal()
    try:
        if db.query(Task).count() == 0:
            for item in SEED_TASKS:
                db.add(Task(**item))
            db.commit()
            logger.info("Seeded %d initial CloudOps tasks", len(SEED_TASKS))
    except Exception as exc:
        logger.warning("Skipping seed step: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        _seed_initial_data()
    except Exception as exc:
        logger.warning("Database initialization deferred: %s", exc)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def record_prometheus_metrics(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start

    route = request.scope.get("route")
    path_label = route.path if route is not None else request.url.path
    if path_label != "/metrics":
        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            path=path_label,
            status_code=str(response.status_code),
        ).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method,
            path=path_label,
        ).observe(duration)
    return response


@app.get("/healthz", response_model=HealthResponse, tags=["probes"])
def liveness_probe() -> HealthResponse:
    """Kubernetes liveness probe: verifies the process is alive."""
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        environment=settings.environment,
    )


@app.get("/readyz", response_model=ReadinessResponse, tags=["probes"])
def readiness_probe() -> ReadinessResponse:
    """Kubernetes readiness probe: verifies PostgreSQL connectivity (Redis degrades gracefully)."""
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Readiness DB check failed: %s", exc)
        db_status = "unavailable"

    redis_status = "ok" if get_cache().ping() else "degraded"

    if db_status != "ok":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "database": db_status, "redis": redis_status},
        )
    return ReadinessResponse(status="ready", database=db_status, redis=redis_status)


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.include_router(tasks_router)
