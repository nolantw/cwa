from ._datasets import AsyncDatasetResource, DatasetResource
from ._earthquake_data import Earthquake, Language, recent_reports, report_products


def _check_limit(limit: int) -> None:
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer.")


class EarthquakesResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    def latest(self, *, language: Language = "zh-TW") -> Earthquake | None:
        """Return the newest available felt earthquake report."""
        result = self.recent(limit=1, language=language)
        return result[0] if result else None

    def recent(
        self, *, limit: int = 20, language: Language = "zh-TW"
    ) -> tuple[Earthquake, ...]:
        """Read both report feeds and order reports by occurrence time."""
        _check_limit(limit)
        products = report_products(language)
        return recent_reports(self._datasets.retrieve_all(products), limit, products)


class AsyncEarthquakesResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    async def latest(self, *, language: Language = "zh-TW") -> Earthquake | None:
        """Return the newest available felt earthquake report."""
        result = await self.recent(limit=1, language=language)
        return result[0] if result else None

    async def recent(
        self, *, limit: int = 20, language: Language = "zh-TW"
    ) -> tuple[Earthquake, ...]:
        """Read both report feeds and order reports by occurrence time."""
        _check_limit(limit)
        products = report_products(language)
        return recent_reports(
            await self._datasets.retrieve_all(products), limit, products
        )
