import logging
from fastapi import APIRouter, HTTPException
from schemas.routing import RouteRequest, RouteResponse
from services.routing_service import calculate_routes

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/routing",
    tags=["Route Recommendation"]
)


@router.post("/", response_model=RouteResponse)
def recommend_route(request: RouteRequest):

    if request.origin == request.destination:
        raise HTTPException(
            status_code=400,
            detail="Origin and destination must be different."
        )

    try:
        return calculate_routes(request)

    except HTTPException:
        raise

    except Exception:
        logger.exception("Route calculation failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process route recommendation."
        )