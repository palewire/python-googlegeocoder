"""Tests for the geocoder. Google is mocked; the live ones are in test_live.py."""

import io
import json
from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlparse

import pytest

from googlegeocoder import (
    AddressComponent,
    Bounds,
    Coordinates,
    GeocoderResult,
    Geometry,
    GoogleGeocoder,
)

RESULT = {
    "address_components": [
        {"long_name": "Winnetka", "short_name": "Winnetka", "types": ["locality"]},
    ],
    "formatted_address": "Winnetka, IL, USA",
    "geometry": {
        "bounds": {
            "northeast": {"lat": 42.12, "lng": -87.71},
            "southwest": {"lat": 42.08, "lng": -87.76},
        },
        "location": {"lat": 42.1, "lng": -87.73},
        "location_type": "APPROXIMATE",
        "viewport": {
            "northeast": {"lat": 42.12, "lng": -87.71},
            "southwest": {"lat": 42.08, "lng": -87.76},
        },
    },
    "types": ["locality", "political"],
}


def fake_response(payload: dict[str, Any]) -> mock.Mock:
    """Build a stand-in for the object urlopen returns.

    Args:
        payload: The JSON body Google would send.

    Returns:
        A file-like object that reads back the payload.
    """
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


def fresh_result() -> dict[str, Any]:
    """Copy the sample result so tests cannot change each other's data.

    Returns:
        A deep copy of RESULT.
    """
    return json.loads(json.dumps(RESULT))


@pytest.fixture
def urlopen():
    """Replace urlopen with a mock that returns one good result.

    Yields:
        The mock, so tests can inspect the request.
    """
    payload = {"status": "OK", "results": [fresh_result()]}
    with mock.patch(
        "urllib.request.urlopen", return_value=fake_response(payload)
    ) as patched:
        yield patched


def sent_params(urlopen_mock: mock.Mock) -> dict[str, list[str]]:
    """Read the query string of the request that was sent.

    Args:
        urlopen_mock: The patched urlopen.

    Returns:
        The parsed query string.
    """
    request = urlopen_mock.call_args.args[0]
    return parse_qs(urlparse(request.full_url).query)


@pytest.mark.unit
def test_key_required(monkeypatch):
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    with pytest.raises(Exception, match="API key is required"):
        GoogleGeocoder()


@pytest.mark.unit
def test_key_from_environment(monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "env-key")
    assert GoogleGeocoder().key == "env-key"


@pytest.mark.unit
def test_address(urlopen):
    result = GoogleGeocoder("fake-key").get("Winnetka")
    assert isinstance(result[0], GeocoderResult)
    params = sent_params(urlopen)
    assert params["address"] == ["Winnetka"]
    assert params["key"] == ["fake-key"]
    assert params["sensor"] == ["false"]


@pytest.mark.unit
def test_latlng(urlopen):
    GoogleGeocoder("fake-key").get((34.236144, -118.500938))
    assert sent_params(urlopen)["latlng"] == ["34.236144,-118.500938"]


@pytest.mark.unit
def test_bad_submission():
    with pytest.raises(ValueError, match="could not be parsed"):
        GoogleGeocoder("fake-key").get(("a", "b", "c"))


@pytest.mark.unit
def test_bounding_box(urlopen):
    GoogleGeocoder("fake-key").get(
        "Winnetka", bounding_box=((34.17, -118.60), (34.23, -118.50))
    )
    assert sent_params(urlopen)["bounds"] == ["34.17,-118.6|34.23,-118.5"]


@pytest.mark.unit
def test_bad_bounding_box():
    with pytest.raises(ValueError, match="bad bounding box"):
        GoogleGeocoder("fake-key").get("Winnetka", bounding_box=(1, 2, 3))


@pytest.mark.unit
def test_region_and_language(urlopen):
    GoogleGeocoder("fake-key").get("Toledo", region="ES", language="ru")
    params = sent_params(urlopen)
    assert params["region"] == ["ES"]
    assert params["language"] == ["ru"]


@pytest.mark.unit
def test_error_status():
    payload = {"status": "ZERO_RESULTS", "results": []}
    with mock.patch("urllib.request.urlopen", return_value=fake_response(payload)):
        with pytest.raises(ValueError, match="ZERO_RESULTS"):
            GoogleGeocoder("fake-key").get("Nowhereville")


@pytest.mark.unit
def test_result_attributes(urlopen):
    result = GoogleGeocoder("fake-key").get("Winnetka")[0]
    assert isinstance(result.address_components, list)
    assert all(isinstance(i, AddressComponent) for i in result.address_components)
    assert result.address_components[0].long_name == "Winnetka"
    assert result.formatted_address == "Winnetka, IL, USA"
    assert isinstance(result.geometry, Geometry)
    assert isinstance(result.geometry.location, Coordinates)
    assert isinstance(result.geometry.viewport, Bounds)
    assert isinstance(result.geometry.bounds, Bounds)
    assert result.geometry.partial_match is False
    assert result.geometry.location.wkt == "POINT(-87.73 42.1)"


@pytest.mark.unit
def test_partial_match_and_missing_bounds():
    data = fresh_result()
    del data["geometry"]["bounds"]
    data["geometry"]["partial_match"] = True
    geometry = GeocoderResult(data).geometry
    assert geometry.bounds is None
    assert geometry.partial_match is True


@pytest.mark.unit
def test_text_forms(urlopen):
    result = GoogleGeocoder("fake-key").get("Winnetka")[0]
    assert str(result) == "Winnetka, IL, USA"
    assert repr(result) == "<GeocoderResult: Winnetka, IL, USA>"
    assert str(result.address_components[0]) == "Winnetka"
    assert str(result.geometry) == "Geometry"
    assert repr(result.geometry) == "<Geometry>"
    assert str(result.geometry.bounds) == "((42.08, -87.76), (42.12, -87.71))"
    assert repr(result.geometry.location) == "<Coordinates: (42.1, -87.73)>"
