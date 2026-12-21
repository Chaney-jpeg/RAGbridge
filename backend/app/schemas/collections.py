"""Collection API response models."""

import uuid

from pydantic import BaseModel, ConfigDict


class CollectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    external_reference: str | None
