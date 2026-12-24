"""Tests that call Google for real. Run them with ``make test-live``."""

import os

import pytest

from googlegeocoder import (
    AddressComponent,
    Bounds,
    Coordinates,
    GeocoderResult,
    Geometry,
    GoogleGeocoder,
)

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not os.getenv("GOOGLE_MAPS_API_KEY"),
        reason="GOOGLE_MAPS_API_KEY is not set",
    ),
]


@pytest.fixture
def geocoder() -> GoogleGeocoder:
    """Build a geocoder that reads its key from the environment.

    Returns:
        The geocoder.
    """
    return GoogleGeocoder()


def test_address(geocoder):
    result = geocoder.get("Winnetka")
    assert isinstance(result[0], GeocoderResult)


def test_latlng(geocoder):
    result = geocoder.get((34.236144, -118.500938))
    assert len(result) == 10
    with pytest.raises(ValueError, match="could not be parsed"):
        geocoder.get(("a", "b", "c"))


def test_result_attributes(geocoder):
    result = geocoder.get("Winnetka")[0]
    assert all(isinstance(i, AddressComponent) for i in result.address_components)
    assert isinstance(result.geometry, Geometry)
    assert isinstance(result.geometry.location, Coordinates)
    assert isinstance(result.geometry.viewport, Bounds)
    assert isinstance(result.geometry.bounds, Bounds)
    assert isinstance(result.geometry.partial_match, bool)
    assert result.geometry.location.wkt.startswith("POINT(-87")


def test_viewport_bias(geocoder):
    result = geocoder.get(
        "Winnetka",
        bounding_box=((34.172684, -118.604794), (34.236144, -118.500938)),
    )
    assert result[0].formatted_address == "Winnetka, Los Angeles, CA, USA"
    with pytest.raises(ValueError, match="bad bounding box"):
        geocoder.get("Winnetka", bounding_box=(1, 2, 3))


def test_region_bias(geocoder):
    assert geocoder.get("Toledo", region="ES")[0].formatted_address == "Toledo, Spain"


def test_language(geocoder):
    assert (
        geocoder.get("Moscow", language="ru")[0].formatted_address == "Москва, Россия"
    )
