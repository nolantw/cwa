from . import _time
from ._cyclone_data import CYCLONE_DATASET, TropicalCyclone, cyclones
from ._datasets import AsyncDatasetResource, DatasetResource


class TyphoonsResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    def active(self) -> tuple[TropicalCyclone, ...]:
        """Retrieve active cyclones from the analysis and forecast product."""
        body = self._datasets.retrieve_raw(CYCLONE_DATASET, params={"format": "XML"})
        return cyclones(body.value, body.retrieved_at, _time.now())


class AsyncTyphoonsResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    async def active(self) -> tuple[TropicalCyclone, ...]:
        """Retrieve active cyclones from the analysis and forecast product."""
        body = await self._datasets.retrieve_raw(
            CYCLONE_DATASET, params={"format": "XML"}
        )
        return cyclones(body.value, body.retrieved_at, _time.now())
