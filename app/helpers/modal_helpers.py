from enum import Enum
from typing import Any, Dict


def to_dict(modal_object, return_dict=False) -> Dict[str, Any]:
    doc = {}
    for field, value in vars(modal_object).items():
        if field.startswith("_"):
            continue
        if value is None:
            continue

        # Handle Bid by class name (avoids circular import)
        if value.__class__.__name__ == "Bid" and value.__class__.__module__.endswith("Bid_modal"):
            doc[field] = to_dict(value)
        elif isinstance(value, list):
            doc[field] = [
                to_dict(item) if item.__class__.__name__ == "Bid" and item.__class__.__module__.endswith("Bid_modal")
                else (item.value if isinstance(item, Enum) else item)
                for item in value
            ]
        elif isinstance(value, Enum):  # convert Enum to its value
            doc[field] = value.value
        else:
            doc[field] = value

    if not return_dict and "_id" in doc:
        del doc["_id"]

    return doc