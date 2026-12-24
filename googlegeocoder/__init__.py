"""A simple Python wrapper on version 3 of Google's geocoder API."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import TYPE_CHECKING, Any


class GoogleGeocoder:
    """A simple wrapper on version 3 of Google's geocoder API."""

    BASE_URI = "https://maps.googleapis.com/maps/api/geocode/json"

    def __init__(self, key: str | None = None) -> None:
        """Prepare the geocoder.

        Args:
            key: A Google Maps API key. Falls back to the
                ``GOOGLE_MAPS_API_KEY`` environment variable.

        Raises:
            Exception: If no key is given and none is in the environment.

        Examples:
            >>> GoogleGeocoder("fake-key").key
            'fake-key'
        """
        key = key or os.getenv("GOOGLE_MAPS_API_KEY")
        if not key:
            raise Exception("An API key is required by Google.")
        self.key = key

    def _fetch_json(self, params: dict[str, Any]) -> dict[str, Any]:
        """Configure a HTTP request, fire it off and return the response.

        Args:
            params: The query string parameters to send.

        Returns:
            The decoded JSON response from Google.

        Examples:
            >>> geocoder = GoogleGeocoder("fake-key")
            >>> geocoder._fetch_json.__name__
            '_fetch_json'
        """
        query = urllib.parse.urlencode(params, doseq=True)
        request = urllib.request.Request(self.BASE_URI + "?" + query)
        response = urllib.request.urlopen(request)
        return json.loads(response.read().decode("utf-8"))

    def get(
        self,
        submission: str | tuple[float, float],
        sensor: str = "false",
        bounding_box: tuple[tuple[float, float], tuple[float, float]] | None = None,
        region: str | None = None,
        language: str | None = None,
    ) -> list[GeocoderResult]:
        """Geocode an address or reverse geocode a lat/lng pair.

        Args:
            submission: An address string, or a (lat, lng) pair.
            sensor: Passed through to Google as the ``sensor`` parameter.
            bounding_box: Two (lat, lng) corners used to bias the results.
            region: A country code used to bias the results.
            language: A language code for the results.

        Returns:
            The results, as a list of GeocoderResult objects.

        Raises:
            ValueError: If the submission or bounding box cannot be parsed,
                or Google returns a status other than "OK".

        Examples:
            >>> GoogleGeocoder("fake-key").get((1, 2, 3))
            Traceback (most recent call last):
            ...
            ValueError: Your submission could not be parsed.
        """
        params: dict[str, Any] = {"sensor": sensor, "key": self.key}
        if isinstance(submission, str):
            params["address"] = submission
        elif len(submission) == 2:
            params["latlng"] = ",".join(map(str, submission))
        else:
            raise ValueError("Your submission could not be parsed.")
        if bounding_box:
            if len(bounding_box) != 2:
                raise ValueError("You have submitted a bad bounding box.")
            # ... then tack it on the end.
            params["bounds"] = (
                f"{bounding_box[0][0]},{bounding_box[0][1]}|{bounding_box[1][0]},{bounding_box[1][1]}"
            )
        if region:
            params["region"] = region
        if language:
            params["language"] = language
        data = self._fetch_json(params)
        if data["status"] != "OK":
            raise ValueError(data["status"])
        return [GeocoderResult(i) for i in data.get("results", [])]


def _sample_result() -> dict[str, Any]:
    """Build a trimmed example of what Google returns, used by the doctests.

    Returns:
        A fresh result dictionary.

    Examples:
        >>> _sample_result()["formatted_address"]
        'Winnetka, IL, USA'
    """
    return {
        "formatted_address": "Winnetka, IL, USA",
        "types": ["locality", "political"],
        "address_components": [
            {"long_name": "Winnetka", "short_name": "Winnetka", "types": ["locality"]}
        ],
        "geometry": {
            "location": {"lat": 42.1, "lng": -87.7},
            "location_type": "APPROXIMATE",
            "viewport": {
                "southwest": {"lat": 42.0, "lng": -87.8},
                "northeast": {"lat": 42.2, "lng": -87.6},
            },
        },
    }


class UnicodeMixin:
    """Mixin class to handle defining the proper __str__/__unicode__ methods in Python 2 or 3."""

    def __unicode__(self) -> str:
        """Return the text form of the object, which subclasses define.

        Returns:
            The text form of the object.

        Raises:
            NotImplementedError: Always, unless a subclass overrides it.

        Examples:
            >>> UnicodeMixin().__unicode__()
            Traceback (most recent call last):
            ...
            NotImplementedError
        """
        raise NotImplementedError

    def __str__(self) -> str:
        """Return the text form of the object.

        Returns:
            The result of ``__unicode__``.

        Examples:
            >>> str(Coordinates({"lat": 1, "lng": 2}))
            '(1, 2)'
        """
        return self.__unicode__()


class BaseAPIObject(UnicodeMixin):
    """A generic object to be returned by the API."""

    def __init__(self, d: dict[str, Any]) -> None:
        """Wrap a dictionary returned by the API.

        Args:
            d: The dictionary, whose keys become attributes.

        Examples:
            >>> BaseAPIObject({"a": 1}).a
            1
        """
        self.__dict__ = d

    if TYPE_CHECKING:

        def __getattr__(self, name: str) -> Any:
            """Tell type checkers that API fields exist; never runs normally."""
            ...

    def __repr__(self) -> str:
        """Return a developer-friendly text form.

        Returns:
            The class name and text form in angle brackets.

        Examples:
            >>> repr(Coordinates({"lat": 1, "lng": 2}))
            '<Coordinates: (1, 2)>'
        """
        return f"<{self.__class__.__name__}: {self.__str__()}>"


class GeocoderResult(BaseAPIObject):
    """A results objects returned by the API.

    Contains the following attributes:

        formatted_address: A string containing the human-readable address of
            this location. Often this address is equivalent to the
            "postal address," which sometimes differs from country to country

        types: A list that indicates the type of the returned result. This
            array contains a set of one or more tags identifying the type of
            feature returned in the result. For example, a geocode of "Chicago"
            returns "locality" which indicates that "Chicago" is a city, and
            also returns "political" which indicates it is a political entity.

        address_components: A list of the different parts of the address
            as AddressComponent class objects

        geometry: A collection of geometric data about the result, packaged
            as a Geoometry class object
    """

    def __init__(self, d: dict[str, Any]) -> None:
        """Wrap a result and convert its parts to objects.

        Args:
            d: The result dictionary from Google.

        Examples:
            >>> GeocoderResult(_sample_result()).geometry.location.lat
            42.1
        """
        self.__dict__ = d
        self.address_components = [AddressComponent(i) for i in d["address_components"]]
        self.geometry = Geometry(d["geometry"])

    def __unicode__(self) -> str:
        """Return the formatted address.

        Returns:
            The formatted address.

        Examples:
            >>> str(GeocoderResult(_sample_result()))
            'Winnetka, IL, USA'
        """
        return f"{self.formatted_address}"


class AddressComponent(BaseAPIObject):
    """A piece of an address returned by the API.

    Contains the following attributes:

        long_name: The full text description or name of the address component
            as returned by the Geocoder.

        short_name: is an abbreviated textual name for the address component,
            if available. For example, an address component for the state of
             Alaska may have a long_name of "Alaska" and a short_name of "AK"
            using the 2-letter postal abbreviation

        type: A list indicating the type(s) of the address component.
    """

    def __unicode__(self) -> str:
        """Return the long name.

        Returns:
            The long name of the component.

        Examples:
            >>> str(AddressComponent({"long_name": "Alaska"}))
            'Alaska'
        """
        return f"{self.long_name}"


class Geometry(BaseAPIObject):
    """A collection of geometric data about a geocoder result.

    Contains the following attributes:

        location: The geocoded latitude and longitude as a Coordinate object.

        location_type: Additional meta data about the location, could be:
            "ROOFTOP", "RANGE_INTERPOLATED", "GEOMETRIC_CENTER", "APPROXIMATE"

        viewport: The recommended viewport for the returned result, returned as
            a Bounds class object.

        bounds: The bounding box that fully contains the result
            but may be bigger than the recommended viewport.

        partial_match: Indicates that the geocoder did not return an exact
            match for the original request, though it did match part of the
            requested address
    """

    def __init__(self, d: dict[str, Any]) -> None:
        """Wrap geometry data and convert its parts to objects.

        Args:
            d: The geometry dictionary from Google.

        Examples:
            >>> Geometry(_sample_result()["geometry"]).bounds is None
            True
        """
        self.__dict__ = d
        if hasattr(self, "bounds"):
            self.bounds = Bounds(d["bounds"])
        else:
            self.bounds = None
        self.viewport = Bounds(d["viewport"])
        self.location = Coordinates(d["location"])
        self.partial_match = hasattr(self, "partial_match")

    def __repr__(self) -> str:
        """Return a developer-friendly text form.

        Returns:
            The class name in angle brackets.

        Examples:
            >>> repr(Geometry(_sample_result()["geometry"]))
            '<Geometry>'
        """
        return f"<{self.__class__.__name__}>"

    def __unicode__(self) -> str:
        """Return a fixed label.

        Returns:
            The text "Geometry".

        Examples:
            >>> str(Geometry(_sample_result()["geometry"]))
            'Geometry'
        """
        return "Geometry"


class Bounds(BaseAPIObject):
    """A bounding box that contains the `southwest` and `northeast` corners as lnt/lng pairs."""

    def __init__(self, d: dict[str, Any]) -> None:
        """Wrap a bounding box and convert its corners to objects.

        Args:
            d: The bounds dictionary from Google.

        Examples:
            >>> str(
            ...     Bounds({
            ...         "southwest": {"lat": 1, "lng": 2},
            ...         "northeast": {"lat": 3, "lng": 4},
            ...     })
            ... )
            '((1, 2), (3, 4))'
        """
        self.__dict__ = d
        self.southwest = Coordinates(d["southwest"])
        self.northeast = Coordinates(d["northeast"])

    def __unicode__(self) -> str:
        """Return both corners.

        Returns:
            The southwest and northeast corners.

        Examples:
            >>> bounds = {
            ...     "southwest": {"lat": 1, "lng": 2},
            ...     "northeast": {"lat": 3, "lng": 4},
            ... }
            >>> str(Bounds(bounds))
            '((1, 2), (3, 4))'
        """
        return f"({self.southwest}, {self.northeast})"


class Coordinates(BaseAPIObject):
    """A lat/lng pair."""

    def __unicode__(self) -> str:
        """Return the pair.

        Returns:
            The latitude and longitude in parentheses.

        Examples:
            >>> str(Coordinates({"lat": 1, "lng": 2}))
            '(1, 2)'
        """
        return f"({self.lat}, {self.lng})"

    @property
    def wkt(self) -> str:
        """Return the point as well-known text.

        Returns:
            The point in WKT format, with longitude first.

        Examples:
            >>> Coordinates({"lat": 1, "lng": 2}).wkt
            'POINT(2 1)'
        """
        return f"POINT({self.lng} {self.lat})"
