"""
/***************************************************************************
 * Integrator Uslug Danych Przestrzennych                                  *
 *                                 A QGIS plugin                           *
 * Wtyczka umożliwia prezentację danych z serwisów WMS, WMTS, WFS i WCS    *
 * w postaci warstw w QGIS. Wtyczka wykorzystuje dane z Ewidencji Zbiorów  *
 * i Usług oraz strony geoportal.gov.pl                                    *
 * ----------------------------------------------------------------------- *
 *       begin                : 2026-05-28                                 *
 *       copyright            : (C) 2026 by EnviroSolutions Sp. z o.o.     *
 *       email                : office@envirosolutions.pl                  *
 *       git sha              : $Format:%H$                                *
 ***************************************************************************/
"""

from dataclasses import dataclass
from xml.etree import ElementTree as ET  # nosec B405

import lxml
import requests
from owslib.util import ServiceException
from owslib.wcs import WebCoverageService
from owslib.wfs import WebFeatureService
from owslib.wms import WebMapService
from owslib.wmts import WebMapTileService
from qgis.core import QgsProject, QgsRasterLayer, QgsVectorLayer
from qgis.PyQt.QtCore import QEventLoop, QObject, QTimer

from ..constants import SERVICES_NAMESPACES, SERVICES_REQUEST_TIMEOUT_SECONDS
from ..utils import MessageUtils, ServiceAPI


class legacyWebCoverageService:
    """Klasa dla QGIS w wersji 3.28 i 3.34, gdzie występują problemy z SSL"""

    def __init__(self, url: str):
        self.service_api = ServiceAPI()
        self.contents = []
        self.updateContents(url=url)

    def updateContents(self, url: str):
        self.contents = []
        parser = lxml.etree.XMLParser(
            resolve_entities=False,  # Prevent XXE
            no_network=True,  # Disable network access
            recover=False,  # Avoid silent error recovery
        )

        try:
            is_ok, capabilities_xml = self.service_api.getRequest(url)
            if not is_ok:
                return False
            capabilities_root = lxml.etree.fromstring(
                capabilities_xml.encode("utf-8"), parser=parser
            )
        except ET.ParseError:
            return False
        except Exception:
            return False

        ns = SERVICES_NAMESPACES.get("WCS")
        for node in capabilities_root.findall(".//wcs:CoverageSummary", ns):
            cid = node.find("wcs:CoverageId", ns)
            if cid is None or not cid.text:
                continue
            name = cid.text.strip()
            self.contents.append(name)
        return True

    def getContents(self):
        return self.contents


@dataclass
class _LayerDefinition:
    uri: str
    display_name: str
    provider: str
    layer_type: str
    layer_id: str
    title: str


class AddOGCService(QObject):
    def __init__(self):
        super().__init__()
        self.downloaded_layers = []
        self.loop = QEventLoop()
        self.cancel_tasks = False

    def _addMapLayer(self, layer) -> bool:
        """Dodaje poprawna warstwe do projektu QGIS."""
        if not layer.isValid():
            return False
        QgsProject.instance().addMapLayer(layer)
        return True

    def cancelTasks(self):
        """Wystawia flagę wymuszającą zatrzymanie dodwania usług"""
        self.cancel_tasks = True

    def addServices(self, selected_layers):
        """
        Dodaje do płótna te warstwy, które zostały wybrane przez użytkownika.
        """
        result = {}
        for layer in self.downloaded_layers:
            selected_ids = selected_layers.get(layer["url"], [])

            if layer["layer_id"] not in selected_ids:
                continue

            result_name = f"{layer['name']} - {layer['title']}"

            try:
                result[result_name] = self._addMapLayer(layer["layer"])
            except Exception:
                result[result_name] = False

        self.clearCache()
        return result

    def getDownloadedLayerDescriptions(self, url):
        descriptions = []
        for layer_data in self.downloaded_layers:
            if layer_data["url"] == url:
                descriptions_dict = {}
                descriptions_dict["id"] = layer_data["layer_id"]
                descriptions_dict["title"] = layer_data["title"]
                descriptions.append(descriptions_dict)
        return descriptions

    def downloadServices(self, name: str, url: str, service_type: str) -> bool:
        """
        Pobiera GetCapabilities dla wybranego endpointu
        i dodaje znalezione warstwy do QGIS.
        """
        self.cancel_tasks = False
        try:
            if service_type == "WMS":
                return self._processWmsLayer(name, url)
            if service_type == "WMTS":
                return self._processWmtsLayer(name, url)
            if service_type == "WFS":
                return self._processWfsLayer(name, url)
            if service_type == "WCS":
                return self._processWcsLayer(name, url)
        except ServiceException:
            return False
        except requests.exceptions.RequestException:
            return False
        return False

    def clearCache(self):
        """
        Czyści kolejkę usług do dodania, np.
        w przypadku anulowania operacji
        """
        self.downloaded_layers = []

    def _createQgsLayer(
        self, service_uri, service_name, service_type, layer_type="raster"
    ):
        """Przygotowywuje nową wartstwę nie blokując okien dialogowych"""

        def _tick():
            self.loop.processEvents()

        # Zapewnienie obsługi pętli zdarzeń Qt
        timer = QTimer(self)
        timer.timeout.connect(_tick)
        timer.start(200)

        if layer_type == "raster":
            layer = QgsRasterLayer(service_uri, service_name, service_type)
        else:
            layer = QgsVectorLayer(service_uri, service_name, service_type)

        timer.stop()

        if self.cancel_tasks:
            return None, True
        return layer, False

    def _processLayerDefinitions(
        self,
        name: str,
        url: str,
        service_type: str,
        definitions: list[_LayerDefinition],
    ) -> bool:

        ok = False
        for definition in definitions:
            layer, is_canceled = self._createQgsLayer(
                service_uri=definition.uri,
                service_name=definition.display_name,
                service_type=definition.provider,
                layer_type=definition.layer_type,
            )

            if is_canceled:
                return False

            if layer.isValid():
                ok = True
                self.downloaded_layers.append(
                    {
                        "name": name,
                        "layer": layer,
                        "layer_id": definition.layer_id,
                        "title": definition.title,
                        "url": url,
                        "service_type": service_type,
                    }
                )
        return ok

    def _processWmsLayer(self, name: str, url: str) -> bool:
        """
        Tworzy warstwy rastrowe WMS z nazw
        i tytulow warstw w GetCapabilities.
        """
        service = None
        for version in ["1.3.0", "1.1.1"]:
            try:
                service = WebMapService(
                    url,
                    version=version,
                    timeout=SERVICES_REQUEST_TIMEOUT_SECONDS,
                )
                break
            except requests.exceptions.Timeout:
                MessageUtils.pushLogWarning(
                    f"WMS {url}, wersja {version}: "
                    "przekroczono czas połączenia."
                )
            except ServiceException as error:
                MessageUtils.pushLogWarning(
                    f"WMS {url}, wersja {version}: błąd usługi OGC: {error}."
                )
            except Exception as error:
                MessageUtils.pushLogWarning(
                    f"Wms {url}, wersja {version}: błąd {error}."
                )

        if service is None:
            return False

        definitions = []
        for layer_name, layer_info in service.contents.items():
            if layer_info.children:
                continue

            get_map = service.getOperationByName("GetMap")
            format_name = get_map.formatOptions[0]
            # style_name = list(layer_info.styles.keys())[0] if layer_info.styles else ''
            # poprawka dla WMS, gdzie usługa odrzuca GetMap ze stylem, np. WMS GDOŚ - geoserwis
            uri = f'url={service.url}&layers={layer_name}&styles=&format={format_name}'
            title = layer_info.title or layer_name
            definitions.append(
                _LayerDefinition(
                    uri=uri,
                    display_name=f"WMS - {title}",
                    provider="wms",
                    layer_type="raster",
                    layer_id=layer_name,
                    title=title,
                )
            )
        return self._processLayerDefinitions(
            name=name,
            url=url,
            service_type="WMS",
            definitions=definitions,
        )

    def _processWmtsLayer(self, name: str, url: str) -> bool:
        """
        Tworzy warstwy kafelkowe WMTS z
        identyfikatora warstwy i TileMatrixSet.
        """
        service = WebMapTileService(
            url, timeout=SERVICES_REQUEST_TIMEOUT_SECONDS
        )
        encoded_url = url.replace("&", "%26")
        definitions = []
        for layer_name, layer_info in service.contents.items():
            tile_matrix_set_link = (
                next(iter(layer_info.tilematrixsetlinks), None)
                if layer_info.tilematrixsetlinks
                else None
            )
            tile_matrix_set = getattr(
                tile_matrix_set_link, "tilematrixset", tile_matrix_set_link
            )
            if not tile_matrix_set:
                continue
            format_name = layer_info.formats[0]
            style_name = list(layer_info.styles.keys())[0]
            uri = (
                f"format={format_name}&layers={layer_name}&styles={style_name}"
                f"&tileMatrixSet={tile_matrix_set}&url={encoded_url}"
            )
            title = getattr(layer_info, "title", None) or layer_name
            definitions.append(
                _LayerDefinition(
                    uri=uri,
                    display_name=f"WMTS - {layer_name}",
                    provider="wms",
                    layer_type="raster",
                    layer_id=layer_name,
                    title=title,
                )
            )
        return self._processLayerDefinitions(
            name=name,
            url=url,
            service_type="WMTS",
            definitions=definitions,
        )

    def _processWfsLayer(self, name: str, url: str) -> bool:
        """Tworzy warstwy wektorowe WFS z elementow FeatureType."""
        service = WebFeatureService(
            url, version="2.0.0", timeout=SERVICES_REQUEST_TIMEOUT_SECONDS
        )
        base_url = url.split("?")[0]

        definitions = []
        for feature_name, feature_info in service.contents.items():
            title = feature_info.title or feature_name
            uri = f"url='{base_url}' typename='{feature_name}' "
            "pagingEnabled='true' version='auto'"

            definitions.append(
                _LayerDefinition(
                    uri=uri,
                    display_name=f"WFS - {title}",
                    provider="WFS",
                    layer_type="vector",
                    layer_id=feature_name,
                    title=title,
                )
            )
        return self._processLayerDefinitions(
            name=name,
            url=url,
            service_type="WFS",
            definitions=definitions,
        )

    def _processWcsLayer(self, name: str, url: str) -> bool:
        """Tworzy warstwy rastrowe WCS z elementow CoverageSummary."""
        source_not_parsed = True

        for ver in ("1.0.0", "1.1.1"):
            try:
                service = WebCoverageService(
                    url, version=ver, timeout=SERVICES_REQUEST_TIMEOUT_SECONDS
                )
                source_not_parsed = False
                break
            except Exception:
                source_not_parsed = True

        if source_not_parsed:
            service = legacyWebCoverageService(url)

        encoded_url = url.split("?")[0].replace("&", "%26") + "?"
        definitions = []
        for coverage_id in service.contents:
            uri = f"identifier={coverage_id}&url={encoded_url}"
            definitions.append(
                _LayerDefinition(
                    uri=uri,
                    display_name=f"WCS - {coverage_id}",
                    provider="wcs",
                    layer_type="raster",
                    layer_id=coverage_id,
                    title=coverage_id,
                )
            )
        return self._processLayerDefinitions(
            name=name,
            url=url,
            service_type="WCS",
            definitions=definitions,
        )
