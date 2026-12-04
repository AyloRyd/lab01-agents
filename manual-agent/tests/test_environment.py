from agent.environment import NOT_FOUND, list_place_types_by_kind, lookup_place_type


def test_existing_place_type():
    assert lookup_place_type("town").startswith("town:")


def test_name_is_normalized():
    assert lookup_place_type(" Place=Isolated Dwelling ").startswith("isolated_dwelling:")
    assert lookup_place_type("Neighborhood").startswith("neighbourhood:")


def test_unknown_place_type():
    assert lookup_place_type("megacity").startswith(NOT_FOUND)


def test_list_by_kind():
    assert list_place_types_by_kind("settlement").startswith("settlement: city, town")
    assert "suburb" in list_place_types_by_kind("subdivision")


def test_list_unknown_kind():
    assert list_place_types_by_kind("country").startswith(NOT_FOUND)
