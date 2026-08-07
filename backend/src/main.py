from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.v1.catalog import router as catalog_router
from .api.v1.inventory import router as inventory_router
from .api.v1.onboarding import router as onboarding_router
from .api.v1.purchase_orders import router as purchase_orders_router
from .api.v1.receiving import router as receiving_router
from .api.v1.requisitions import router as requisitions_router
from .api.v1.users import router as users_router
from .core.config import settings

app = FastAPI(
    title="Controle de Embalagens API",
    description="API do sistema de estoque e compras da rotisseria.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "Idempotency-Key",
        "X-Initial-Setup-Token",
    ],
)

app.include_router(requisitions_router, prefix="/api/v1")
app.include_router(catalog_router, prefix="/api/v1")
app.include_router(onboarding_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(inventory_router, prefix="/api/v1")
app.include_router(receiving_router, prefix="/api/v1")
app.include_router(purchase_orders_router, prefix="/api/v1")


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}
