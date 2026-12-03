from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator


Subject = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Complaint = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class TicketCreate(BaseModel):
    customer_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    subject: Subject
    complaint: Complaint
    order_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Subject | None = None
    complaint: Complaint | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Provide a subject or complaint to update.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("A supplied subject or complaint cannot be null.")
        return self
