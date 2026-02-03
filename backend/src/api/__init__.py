"""API routers."""
from .projects import router as projects_router
from .documents import router as documents_router
from .templates import router as templates_router
from .extractions import router as extractions_router
from .reviews import router as reviews_router
from .exports import router as exports_router

__all__ = [
    "projects_router",
    "documents_router",
    "templates_router",
    "extractions_router",
    "reviews_router",
    "exports_router",
]
