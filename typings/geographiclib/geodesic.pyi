from typing import ClassVar

class Geodesic:
    DISTANCE: ClassVar[int]
    WGS84: ClassVar[Geodesic]
    def Inverse(
        self, lat1: float, lon1: float, lat2: float, lon2: float, outmask: int = ...
    ) -> dict[str, float]: ...
