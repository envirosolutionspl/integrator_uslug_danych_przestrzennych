REST_API_BASE_URL = "https://rest.envirosolutions.pl/integrator"
REST_API_CONNECTION_CHECK_URL = (
    "https://rest.envirosolutions.pl/integrator/docs"
)
REST_ENDPOINT_COUNTRY = "/get-services-urls"
RESULT_SERVICE_TAG = "Service"

ENCODING_SYSTEM = "utf-8"

FEED_URL = "https://qgisfeed.envirosolutions.pl/"
INDUSTRIES_URL = "https://qgisfeed.envirosolutions.pl/api/v1/industries/"
INDUSTRIES_TIMEOUT_MS = 3000

# Klucze QgsSettings wspólne dla wszystkich
# wtyczek EnviroSolutions w profilu QGIS
FEED_KEY_USER_ID = "anonymous_user_id"
FEED_KEY_INDUSTRY = "selected_industry"
FEED_APP_PROPERTY_DIALOG_HANDLED = "envirosolutions_industry_dialog_handled"

HOME_LINK = "https://envirosolutions.pl/"
PLUGIN_PAGE = "wtyczki-qgis/integrator-uslug-danych-przestrzennych/"

FOOTER_LINK_COLORS = {"light": "#4a5250", "dark": "#b8c0bc"}

# Logo w stopce zależne od motywu (pliki w images/).
FOOTER_LOGOS = {"light": "es_logo_h.png", "dark": "es_logo_white.png"}

# Szerokość panelu przy pierwszym zadokowaniu (px) i
# jej limit jako część szerokości okna QGIS.
DOCK_START_WIDTH = 700
DOCK_START_MAX_RATIO = 0.45

RADIOBUTTONS_SERVICES = [
    "wms_rdbtn",
    "wmts_rdbtn",
    "wcs_rdbtn",
    "wfs_rdbtn",
]

SERVICES_NAMESPACES = {
    "WCS": {
        "wcs": "http://www.opengis.net/wcs/2.0",
        "ows": "http://www.opengis.net/ows/2.0",
    },
    "WFS": {
        "wfs": "http://www.opengis.net/wfs/2.0",
        "ows": "http://www.opengis.net/ows/1.1",
    },
    "WMS": {"wms": "http://www.opengis.net/wms"},
    "WMTS": {
        "wmts": "http://www.opengis.net/wmts/1.0",
        "ows": "http://www.opengis.net/ows/1.1",
    },
}
# =============================
# Parametry do klasy VersionUtils
# wersja Qt6
QT_VER = {6: "6."}

# =============================
# Parametry do klasy NetworkUtils
# Nagłówek w requests
USER_AGENT_HEADER = "Integrator-QGIS-Client/1.0"
CONNECTION_HEADER = "close"

TIMEOUT_MS = 5000
MAX_ATTEMPTS = 3
CANCEL_CHECK_MS = 500
HTTP_ERROR_THRESHOLD = 400

# Nazwy atrybutów
NETWORK_ATTRS = {
    "HTTP_STATUS": "HttpStatusCodeAttribute",
    "HTTP_REASON": "HttpReasonPhraseAttribute",
    "REDIRECT": "RedirectPolicyAttribute",
    "TIMEOUT": "TimeoutAttribute",
}

# RedirectPolicy
REDIRECT_POLICY_NAME = "RedirectPolicy"
REDIRECT_POLICY_NO_LESS_SAFE = "NoLessSafeRedirectPolicy"
DEFAULT_REDIRECT_POLICY = 1

# Wartości błędów i statusów
ERR_TIMEOUT = "TimeoutError"
ERR_NONE = "NoError"
ERR_CANCELED = "OperationCanceledError"
STATUS_SUCCESS = "brak_bledow"
STATUS_CANCELED = "anulowano"

# Komunikaty sieciowe
MSG_DOWNLOAD_CANCELED = "Pobieranie zostało anulowane."
MSG_NETWORK_ERROR = "Błąd sieciowy ({}) dla: {}"
MSG_HTTP_ERROR = "Błąd HTTP {}: {}"
MSG_EMPTY_CONTENT = "Serwer zwrócił pustą zawartość dla: {}"
MSG_TIMEOUT = "Przekroczono czas oczekiwania dla: {}"
MSG_FILE_WRITE_ERROR = "Błąd zapisu do pliku: {}"
MSG_JSON_DECODE_ERROR = "Błąd JSON: {}"

MSG_NO_CONNECTION = "Brak połączenia z internetem."
MSG_SERVICES_UNAVAILABLE = (
    "Usługi EnviroSolutions są chwilowo niedostępne. "
    "Przepraszamy za utrudnienia."
)
MSG_GUGIK_SERVICES_UNAVAILABLE = (
    "Usługi GUGiK są chwilowo niedostępne. Przepraszamy za utrudnienia."
)
EZIUDP_BASE_URL = "https://integracja.gugik.gov.pl/eziudp/index.php"
INTERNET_CHECK_URL = "https://www.google.com"

TABLE_CONNECTIONS_CHECK = {INTERNET_CHECK_URL: MSG_NO_CONNECTION}
ADD_SERVICE_CONNECTIONS_CHECK = {
    **TABLE_CONNECTIONS_CHECK,
    EZIUDP_BASE_URL: MSG_GUGIK_SERVICES_UNAVAILABLE,
}


# =============================
# Parametry do klasy ContentManager
SERVICE_TYPES = (
    "wms",
    "wmts",
    "wfs",
    "wcs",
)

# =============================
# Parametry do klasy AddService

SERVICES_REQUEST_TIMEOUT_SECONDS = 10

SERVICES_NAMESPACES = {
    "WCS": {
        "wcs": "http://www.opengis.net/wcs/2.0",
        "ows": "http://www.opengis.net/ows/2.0",
    },
    "WFS": {
        "wfs": "http://www.opengis.net/wfs/2.0",
        "ows": "http://www.opengis.net/ows/1.1",
    },
    "WMS": {"wms": "http://www.opengis.net/wms"},
    "WMTS": {
        "wmts": "http://www.opengis.net/wmts/1.0",
        "ows": "http://www.opengis.net/ows/1.1",
    },
}
