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

from qgis.PyQt.QtCore import QEventLoop, QObject, Qt
from qgis.PyQt.QtWidgets import QDialog, QProgressDialog

from .. import PLUGIN_NAME as plugin_name
from ..constants import SERVICE_TYPES
from ..integrator_uslug_danych_przestrzennych_dialog_which_layers import (
    ChooseLayersDialog,
)
from ..modules.add_service import AddOGCService
from ..modules.country_urls_fetcher import CountryUrlsFetcher
from ..utils import MessageUtils, QtCompat


class ContentManager(QObject):
    def __init__(self, dialog_parent):
        super().__init__()
        self.dialog_parent = dialog_parent
        self.ogc_service = AddOGCService()
        self.qt_compat = QtCompat()
        # Sekcja API
        self.country_urls_fetcher = CountryUrlsFetcher()
        self.country_services_cache: list[dict[str, str]] = []

    def getCountryServicesCache(self):
        """Zwraca listę z usługami na poziomie krajowym"""
        return self.country_services_cache

    def getCountryUrlsByServiceType(
        self, service_type: str
    ) -> list[dict[str, str]]:
        """
        Zwraca listę z usługami na poziomie krajowym,
        według wybranego typu usługi
        """
        normalized_type = service_type.strip().upper()
        return [
            row
            for row in self.country_services_cache
            if row.get("service_type") == normalized_type
        ]

    def servicesCacheInit(self) -> bool:
        "Pobieranie danych krajowych z API. Pobiera tylko gdy cache"
        "jest pusty. Zwraca False, gdy cache jest dalej pusty."
        # Próba pobrania danych z serwera API
        if len(self.country_services_cache) == 0:
            self.country_services_cache = []
            for service_type in SERVICE_TYPES:
                self.country_services_cache.extend(
                    self.country_urls_fetcher.fetchCountryUrls(
                        "PL", service_type.upper()
                    )
                )
            if len(self.country_services_cache) > 0:
                MessageUtils.logInfo(
                    f"Pobrano dane o usługach z zewnętrznego API. "
                    "Ilość dostępnych usług na dzień dzisiejszy "
                    f"to: {len(self.country_services_cache)}"
                )
                return True
            return False
        return True

    def addServiceFromSelection(
        self,
        table_proxy_model,
        selected_table_indexes,
        selected_service_type: str,
    ):
        """Dodaje usługi do mapy według podanych: tabeli i zaznaczenia"""
        # Pobranie wyboru usług z tabeli
        selected_services = {}
        for index in selected_table_indexes:
            name_index = table_proxy_model.index(index.row(), 0)
            value_index = table_proxy_model.index(index.row(), 1)
            selected_services[table_proxy_model.data(value_index)] = (
                table_proxy_model.data(name_index)
            )

        if not selected_services:
            MessageUtils.pushMessageBoxWarning(
                self.dialog_parent,
                "Ostrzeżenie",
                "Nie wybrano żadnej usługi z listy.",
            )
            return

        progress = self._createProgressWindow(len(selected_table_indexes))

        if not self._createSkeletInMemory(
            selected_services, selected_service_type, progress
        ):
            progress.deleteLater()
            return

        progress.setValue(progress.maximum())
        progress.hide()

        selected_layers = self.collectAllLayersFromOGC(selected_services)
        if selected_layers is None:
            progress.deleteLater()
            self.ogc_service.clearCache()
            return

        # Finalizowanie dodawania usług poprzez dodanie ich do projektu QGIS
        successfully_add = self.ogc_service.addServices(selected_layers)

        if successfully_add:
            MessageUtils.pushMessageBoxInfo(
                self.dialog_parent,
                "Informacja",
                "\n".join(
                    f"Dodano usługę {value} - ilość warstw: "
                    f"{len(selected_layers.get(key, []))}"
                    if len(selected_layers.get(key, []))
                    else f"Nie dodano usługi {value}"
                    for key, value in selected_services.items()
                ),
            )
        else:
            MessageUtils.pushMessageBoxInfo(
                self.dialog_parent, "Informacja", "Nie dodano żadnych usług"
            )

        progress.deleteLater()

    def _createProgressWindow(self, selected_services_count):
        # Utworzenie okna progresu
        progress = QProgressDialog(
            "Pobieranie i dodawanie usług. Proces może potrwać kilka minut..",
            "Anuluj",
            0,
            selected_services_count + 1,
            self.dialog_parent,
        )
        self._appendDefaultProgressDialogSettings(progress)
        progress.show()
        return progress

    def _createSkeletInMemory(
        self, selected_services, selected_service_type, progress
    ):
        # Utworzenie szkieletu warstw w pamięci
        loop = QEventLoop(self.dialog_parent)
        for url, name in selected_services.items():
            downloaded = self.ogc_service.downloadServices(
                name, url, selected_service_type
            )
            if not downloaded:
                MessageUtils.pushMessageBoxWarning(
                    self.dialog_parent,
                    "Nie udało się pobrać usługi",
                    f"Usługa „{name}” nie odpowiedziała "
                    "poprawnie i została pominięta.",
                )
            if progress.value() < progress.maximum():
                progress.setValue(progress.value() + 1)
                loop.processEvents()
            if progress.wasCanceled():
                self.ogc_service.clearCache()
                return False
        return True

    def collectAllLayersFromOGC(self, selected_services):
        # Zebranie wszystkich warstw dostarczanych przez konkretne OGC
        selected_layers = {}
        for url, name in selected_services.items():
            available_layers = self.ogc_service.getDownloadedLayerDescriptions(
                url
            )

            if len(available_layers) < 2:
                selected_layers[url] = [
                    layer_desc["id"] for layer_desc in available_layers
                ]
                continue

            selected_layer_ids = self._chooseLayerFromOgc(
                name, available_layers
            )
            if selected_layer_ids is None:
                return None

            selected_layers[url] = selected_layer_ids

        return selected_layers

    def _chooseLayerFromOgc(self, name, available_layers):
        # Uruchomienie okna dialogowego pozwalającego
        # na wybór warstw konkretnej usługi OGC
        dialog = ChooseLayersDialog(
            name, available_layers, parent=self.dialog_parent
        )
        result = dialog.exec()
        accepted = self.qt_compat.getEnum(QDialog, "DialogCode", "Accepted")
        if result != accepted:
            return None
        return dialog.getSelectedLayerIds()

    def _appendDefaultProgressDialogSettings(self, progress_dialog):
        """Przypisuje postawowe zachowanie okna progresu"""

        def _cancelProgressDialog():
            """Obsługuje przycik Anuluj"""
            self.ogc_service.cancelTasks()  # wysyła sygnał do klasy dodającej
            progress_dialog.setLabelText(
                "Przerywanie operacji. Proszę czekać..."
            )
            progress_dialog.show()  # zapobiega chowaniu się okna

        progress_dialog.canceled.connect(_cancelProgressDialog)

        progress_dialog.setWindowTitle(plugin_name)
        progress_dialog.setWindowModality(
            self.qt_compat.getEnum(Qt, "WindowModality", "WindowModal")
        )
        progress_dialog.setAutoClose(False)
        progress_dialog.setAutoReset(False)
        progress_dialog.setMinimumDuration(0)  # natychmiast pokaż
        progress_dialog.setCancelButtonText("Anuluj")
