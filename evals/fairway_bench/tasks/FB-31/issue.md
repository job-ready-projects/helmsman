# Refactor: make "today" injectable

Five endpoints (`risk-score`, batch scoring, watchlist, CSV export, band
counts) default `as_of` to today by calling `datetime.now(UTC)` inline. We
can't test those defaults without freezing time globally, so they're untested.

Please add a FastAPI dependency **`get_today()`** in `risk_api.api.deps`
returning today's date in UTC, and make every endpoint get its default date
from it (so tests can use `app.dependency_overrides[get_today]`). No endpoint
should read the clock directly. No API change.
