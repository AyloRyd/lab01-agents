"""Середовище агента: типи населених пунктів OpenStreetMap (тег place=*).

Предметна область пов'язана з кваліфікаційною роботою «Flanr» -- вебзастосунком
для оцінювання відвіданих міст. Flanr імпортує міста з OpenStreetMap і за тегом
place вирішує, що вважати окремим містом, а що -- частиною іншого.

Детермінований код без LLM. Джерела фактів:
- OpenStreetMap Wiki, сторінки Key:place і Tag:place=<тип>
  (https://wiki.openstreetmap.org/wiki/Key:place), включно з таблицею
  «Relationship with admin_level»;
- код імпорту Flanr: packages/data-import/src/osm/tags.ts
  (settlementTypes = city, town, village, hamlet) і osm/extract.ts
  (фільтр nwr/place=city,town,village,hamlet).
"""

PLACE_TYPES: dict[str, dict[str, str]] = {
    "city": {
        "kind": "settlement",
        "description": (
            "Найбільше міське поселення або поселення території, зокрема столиці "
            "країн, штатів і провінцій та інші великі агломерації. "
            "Рекомендований admin_level: 6-9. Flanr імпортує його як місто."
        ),
    },
    "town": {
        "kind": "settlement",
        "description": (
            "Важливий міський центр, більший за village і менший за city, що не є "
            "частиною іншого міста (не suburb); зазвичай має магазини й сервіси для "
            "навколишніх сіл. Рекомендований admin_level: 7-10. Flanr імпортує його "
            "як місто."
        ),
    },
    "village": {
        "kind": "settlement",
        "description": (
            "Менше окреме поселення, ніж town, з невеликою кількістю закладів: за "
            "послугами жителі їздять до найближчих міст; чисельність залежить від "
            "країни. Рекомендований admin_level: 7-10. Flanr імпортує його як місто."
        ),
    },
    "hamlet": {
        "kind": "settlement",
        "description": (
            "Невелика сільська громада, зазвичай менше 100-200 жителів, з мінімальною "
            "інфраструктурою. Рекомендований admin_level: 7-10. Flanr імпортує його "
            "як місто."
        ),
    },
    "isolated_dwelling": {
        "kind": "settlement",
        "description": (
            "Найменший вид поселення: 1-2 домогосподарства. Flanr його не імпортує, "
            "бо фільтр імпорту бере лише city, town, village і hamlet."
        ),
    },
    "suburb": {
        "kind": "subdivision",
        "description": (
            "Частина міста (town або city) з відомою назвою і часто власною "
            "ідентичністю. Рекомендований admin_level: 8-10. Flanr не вважає її "
            "окремим містом, крім випадку, коли це столиця країни (capital=yes)."
        ),
    },
    "quarter": {
        "kind": "subdivision",
        "description": (
            "Названа локалізована частина suburb великого міста або частина town, "
            "більша за neighbourhood. Рекомендований admin_level: 8-11. Flanr не "
            "вважає її окремим містом."
        ),
    },
    "neighbourhood": {
        "kind": "subdivision",
        "description": (
            "Менша названа локалізована частина suburb великого міста, town або "
            "village. Рекомендований admin_level: 8-11. Flanr не вважає її окремим "
            "містом."
        ),
    },
}

NOT_FOUND = "NOT_FOUND"
KINDS = {"settlement", "subdivision"}

_ALIASES = {
    "neighborhood": "neighbourhood",
    "isolated-dwelling": "isolated_dwelling",
    "isolated dwelling": "isolated_dwelling",
}


def normalize_place(name: str) -> str:
    """Зводить ' Place=Town ', 'TOWN', 'isolated dwelling' до ключа середовища."""
    key = name.strip().lower()
    if key.startswith("place="):
        key = key.removeprefix("place=")
    key = _ALIASES.get(key, key)
    return key.replace(" ", "_").replace("-", "_")


def lookup_place_type(name: str) -> str:
    """Return verified information about one OpenStreetMap place type (place=*).

    Use it when the user asks about a specific value of the OSM place tag:
    city, town, village, hamlet, isolated_dwelling, suburb, quarter or
    neighbourhood, including whether the Flanr importer treats it as a city.

    Args:
        name: place type, for example "town", "place=village" or "suburb".

    Returns:
        "<id>: <description>" or a line starting with NOT_FOUND.
    """
    key = normalize_place(name)
    if key not in PLACE_TYPES:
        return f"{NOT_FOUND}: no verified information about place type '{name}'."
    return f"{key}: {PLACE_TYPES[key]['description']}"


def list_place_types_by_kind(kind: str) -> str:
    """Return the OSM place types of one kind.

    Use it when the user asks which place values are separate settlements
    ("settlement") or which are parts of another settlement ("subdivision").

    Args:
        kind: "settlement" or "subdivision".

    Returns:
        "<kind>: <comma-separated ids>" or a line starting with NOT_FOUND.
    """
    key = kind.strip().lower()
    if key not in KINDS:
        return f"{NOT_FOUND}: unknown kind '{kind}', use settlement or subdivision."
    ids = [pid for pid, item in PLACE_TYPES.items() if item["kind"] == key]
    return f"{key}: {', '.join(ids)}"
