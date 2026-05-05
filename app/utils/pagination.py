"""
app/utils/pagination.py
────────────────────────
Reusable pagination helper.

Usage:
    paginate(query, page=1, per_page=10)
    → returns (items, total, pages)
"""

import math
from sqlalchemy.orm import Query


def paginate(query: Query, page: int = 1, per_page: int = 10):
    
    # Safety caps
    page     = max(1, page)
    per_page = min(max(1, per_page), 100)

    total = query.count()
    pages = math.ceil(total / per_page) if total > 0 else 1

    items = query.offset((page - 1) * per_page).limit(per_page).all()

    return items, total, pages