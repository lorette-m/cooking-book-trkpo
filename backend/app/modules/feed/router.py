from typing import Annotated

from fastapi import APIRouter, Query

from app.core.constants import POSTGRES_INTEGER_MAX, RECIPE_MAX_DIET_TAGS
from app.core.deps import SessionDep
from app.core.errors import ErrorBody
from app.modules.feed.schemas import FeedPage
from app.modules.feed.service import FeedService

router = APIRouter(prefix="/feed", tags=["Лента"])


@router.get("", responses={422: {"model": ErrorBody}})
async def get_feed(
    session: SessionDep,
    cursor: str | None = None,
    diet_tags: Annotated[
        list[Annotated[int, Query(gt=0, le=POSTGRES_INTEGER_MAX)]] | None,
        Query(max_length=RECIPE_MAX_DIET_TAGS),
    ] = None,
) -> FeedPage:
    return await FeedService(session).load(cursor, tuple(sorted(set(diet_tags or ()))))
