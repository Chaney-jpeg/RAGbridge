"""Collection read endpoints protected by verified identity and membership policy."""

import uuid

from fastapi import APIRouter, HTTPException

from app.api.dependencies import CurrentIdentity, DatabaseSession
from app.modules.auth.policy import (
    CollectionPermission,
    get_authorized_collection,
    list_accessible_collections,
)
from app.schemas.collections import CollectionResponse

router = APIRouter(prefix="/api/v1/collections", tags=["collections"])


@router.get("", response_model=list[CollectionResponse])
async def list_collections(
    identity: CurrentIdentity,
    session: DatabaseSession,
) -> list[CollectionResponse]:
    collections = await list_accessible_collections(session, identity)
    return [CollectionResponse.model_validate(collection) for collection in collections]


@router.get("/{collection_id}", response_model=CollectionResponse)
async def get_collection(
    collection_id: uuid.UUID,
    identity: CurrentIdentity,
    session: DatabaseSession,
) -> CollectionResponse:
    collection = await get_authorized_collection(
        session,
        identity,
        collection_id,
        CollectionPermission.READ,
    )
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found.")
    return CollectionResponse.model_validate(collection)
