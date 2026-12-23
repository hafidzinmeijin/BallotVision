"""Ballot image import and AI image classification."""

from pathlib import Path
from html import escape

from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QComboBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ballot_classifier import BallotClassifier
from app.widgets.components import Card, SectionTitle


IMAGE_FILTER = (
    "Ballot images (*.png *.jpg *.jpeg);;"
    "All files (*.*)"
)

ALLOWED = {".png", ".jpg", ".jpeg"}


# =============================================================
# DROP ZONE
# =============================================================

class DropZone(QFrame):

    def __init__(self, on_files, parent=None) -> None:
        super().__init__(parent)

        self.on_files = on_files

        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(64)
        self.setMaximumHeight(88)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Drop ballot images here")
        title.setObjectName("sectionTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hint = QLabel("Supported types: PNG, JPG, JPEG")
        hint.setObjectName("mutedLabel")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(hint)

    def _set_active(self, active: bool) -> None:

        self.setProperty(
            "active",
            "true" if active else "false"
        )

        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, event) -> None:

        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_active(True)

    def dragLeaveEvent(self, event) -> None:

        self._set_active(False)

    def dropEvent(self, event) -> None:

        self._set_active(False)

        paths = []

        for url in event.mimeData().urls():

            path = url.toLocalFile()

            if Path(path).suffix.lower() in ALLOWED:
                paths.append(path)

        if paths:
            self.on_files(paths)

        event.acceptProposedAction()


# =============================================================
# SCAN PAGE
# =============================================================

class ScanPage(QScrollArea):

    def __init__(self, store, parent=None) -> None:
        super().__init__(parent)

        self.store = store

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setObjectName("pageScroll")

        self.classifier = None
        self.model_loading = False

        self._result_path = None
        self._preview_pixmap = QPixmap()

        body = QWidget()
        body.setObjectName("pageBody")

        self.setWidget(body)

        root = QVBoxLayout(body)
        root.setContentsMargins(20, 12, 20, 12)
        root.setSpacing(12)

        # =====================================================
        # COMPACT IMPORT CARD
        # =====================================================

        import_card = Card()

        import_card.layout.addWidget(
            SectionTitle(
                "Import Ballot Images",
                "Upload ballot images for AI classification"
            )
        )

        self.drop_zone = DropZone(self._add_files)

        upload_row = QHBoxLayout()
        upload_row.setSpacing(16)

        upload_row.addWidget(self.drop_zone, 1)

        upload_controls = QVBoxLayout()

        upload = QPushButton("Upload Ballot Images")
        upload.setObjectName("primaryButton")

        upload.clicked.connect(self._choose_files)

        self.count_label = QLabel("Imported images: 0")
        self.count_label.setObjectName("mutedLabel")

        upload_controls.addWidget(upload)
        upload_controls.addWidget(self.count_label)

        upload_row.addLayout(upload_controls)

        import_card.layout.addLayout(upload_row)

        root.addWidget(import_card)

        # =====================================================
        # MAIN THREE-COLUMN LAYOUT
        # =====================================================

        main_row = QHBoxLayout()
        main_row.setSpacing(12)

        # =====================================================
        # LEFT COLUMN - IMPORTED FILES
        # =====================================================

        list_card = Card()

        list_card.layout.addWidget(
            SectionTitle(
                "Imported Files",
                "Select a ballot image"
            )
        )

        self.file_list = QListWidget()

        self.file_list.currentRowChanged.connect(
            self._show_preview
        )

        list_card.layout.addWidget(self.file_list, 1)

        remove = QPushButton("Remove Image")
        remove.setObjectName("ghostButton")

        remove.clicked.connect(
            self._remove_selected
        )

        clear = QPushButton("Clear Selection")
        clear.setObjectName("dangerButton")

        clear.clicked.connect(
            self._clear_all
        )

        list_card.layout.addWidget(remove)
        list_card.layout.addWidget(clear)

        main_row.addWidget(list_card, 2)

        # =====================================================
        # CENTRE COLUMN - IMAGE PREVIEW
        # =====================================================

        preview_card = Card()

        preview_card.layout.addWidget(
            SectionTitle(
                "Image Preview",
                "Selected ballot image"
            )
        )

        self.preview = QLabel("No image selected")

        self.preview.setObjectName("previewFrame")

        self.preview.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.preview.setMinimumSize(120, 140)

        self.preview.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Ignored
        )

        self.preview.setWordWrap(True)

        self.preview.installEventFilter(self)

        preview_card.layout.addWidget(
            self.preview,
            1
        )

        main_row.addWidget(preview_card, 3)

        # =====================================================
        # RIGHT COLUMN - AI CLASSIFICATION
        # =====================================================

        ai_card = Card()

        ai_card.layout.addWidget(
            SectionTitle(
                "AI Classification",
                "Voting mark recognition"
            )
        )

        # Model selection

        model_label = QLabel("Classification Model")
        model_label.setObjectName("mutedLabel")

        self.model_combo = QComboBox()

        self.model_combo.addItem(
            "MobileNetV2 - BallotVision V2"
        )

        ai_card.layout.addWidget(model_label)
        ai_card.layout.addWidget(self.model_combo)

        # Classification button

        self.classify_button = QPushButton(
            "Classify Image"
        )

        self.classify_button.setObjectName(
            "primaryButton"
        )

        self.classify_button.setMinimumHeight(38)

        self.classify_button.clicked.connect(
            self._classify_selected
        )

        ai_card.layout.addWidget(
            self.classify_button
        )

        # Processing status

        self.status_label = QLabel(
            "Ready. Select an image to classify."
        )

        self.status_label.setObjectName("mutedLabel")
        self.status_label.setWordWrap(True)

        ai_card.layout.addWidget(self.status_label)

        # Separator

        separator = QFrame()

        separator.setFrameShape(
            QFrame.Shape.HLine
        )

        separator.setStyleSheet(
            "background-color: #334155;"
            "border: none;"
            "max-height: 1px;"
        )

        ai_card.layout.addWidget(separator)

        # =====================================================
        # CLASSIFICATION SUMMARY
        # =====================================================

        results_title = QLabel("Classification Results")

        results_title.setObjectName("sectionTitle")

        ai_card.layout.addWidget(results_title)

        self.summary_label = QLabel(
            "Select an image and classify it."
        )

        self.summary_label.setWordWrap(True)

        self.summary_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        self.summary_label.setStyleSheet(
            """
            QLabel {
                background-color: #182638;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 12px;
                color: #E2E8F0;
            }
            """
        )

        ai_card.layout.addWidget(self.summary_label)

        # =====================================================
        # SCROLLABLE VOTING BOX ANALYSIS
        # =====================================================

        self.results_label = QLabel(
            "No classification performed yet."
        )

        self.results_label.setWordWrap(True)

        self.results_label.setAlignment(
            Qt.AlignmentFlag.AlignTop |
            Qt.AlignmentFlag.AlignLeft
        )

        self.results_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        details_scroll = QScrollArea()

        details_scroll.setWidgetResizable(True)

        details_scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )

        details_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        details_scroll.setMinimumHeight(80)

        details_scroll.setWidget(self.results_label)

        ai_card.layout.addWidget(details_scroll, 1)

        main_row.addWidget(ai_card, 3)

        root.addLayout(main_row, 1)

        # Refresh page

        self.store.changed.connect(self.refresh)

        self.refresh()

    # =========================================================
    # FILE SELECTION
    # =========================================================

    def _choose_files(self) -> None:

        files, _filter = QFileDialog.getOpenFileNames(
            self,
            "Select ballot images",
            "",
            IMAGE_FILTER
        )

        if files:
            self._add_files(files)

    def _add_files(self, files: list[str]) -> None:

        valid = [
            path
            for path in files
            if Path(path).suffix.lower() in ALLOWED
        ]

        skipped = len(files) - len(valid)

        if valid:
            self.store.add_imported(valid)

        if skipped:

            QMessageBox.warning(
                self,
                "Unsupported files",
                f"{skipped} file(s) were skipped. "
                "Use PNG, JPG, or JPEG."
            )

    # =========================================================
    # REMOVE SELECTED IMAGE
    # =========================================================

    def _remove_selected(self) -> None:

        item = self.file_list.currentItem()

        if not item:

            self.store.message.emit(
                "Select an image to remove.",
                "warning"
            )

            return

        self.store.remove_imported(
            item.data(Qt.ItemDataRole.UserRole)
        )

    # =========================================================
    # CLEAR IMPORTED IMAGES
    # =========================================================

    def _clear_all(self) -> None:

        if not self.store.data["imported"]:
            return

        answer = QMessageBox.question(
            self,
            "Clear images",
            "Remove all imported images?"
        )

        if answer == QMessageBox.StandardButton.Yes:

            self.store.clear_imported()

    # =========================================================
    # RESET CLASSIFICATION DISPLAY
    # =========================================================

    def _reset_results(self) -> None:

        self._result_path = None

        self.summary_label.setText(
            "Select an image and classify it."
        )

        self.results_label.setText(
            "No classification performed yet."
        )

        self.status_label.setText(
            "Ready. Select an image to classify."
        )

    # =========================================================
    # IMAGE PREVIEW
    # =========================================================

    def _show_preview(self, row: int) -> None:

        imported = self.store.data["imported"]

        if row < 0 or row >= len(imported):

            self._preview_pixmap = QPixmap()

            self.preview.setPixmap(QPixmap())

            self.preview.setText(
                "No image selected"
            )

            self._reset_results()

            return

        path = imported[row]["path"]

        # Prevent displaying results from a different ballot

        if self._result_path != path:

            self._reset_results()

        pixmap = QPixmap(path)

        if pixmap.isNull():

            self._preview_pixmap = QPixmap()

            self.preview.setPixmap(QPixmap())

            self.preview.setText(
                "Could not read this image."
            )

            return

        self._preview_pixmap = pixmap

        self._resize_preview()

    # =========================================================
    # AUTOMATIC IMAGE RESIZING
    # =========================================================

    def _resize_preview(self) -> None:

        if self._preview_pixmap.isNull():
            return

        size = self.preview.contentsRect().size()

        if size.width() <= 0 or size.height() <= 0:
            return

        scaled = self._preview_pixmap.scaled(
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.preview.setPixmap(scaled)

    def eventFilter(self, watched, event):

        if (
            watched is getattr(self, "preview", None)
            and event.type() == QEvent.Type.Resize
        ):

            self._resize_preview()

        return super().eventFilter(watched, event)

    # =========================================================
    # LOAD MOBILENETV2 MODEL
    # =========================================================

    def _load_classifier(self) -> bool:

        if self.classifier is not None:
            return True

        try:

            self.status_label.setText(
                "Loading MobileNetV2 AI model..."
            )

            self.classify_button.setEnabled(False)

            self.classifier = BallotClassifier()

            self.status_label.setText(
                "MobileNetV2 loaded successfully."
            )

            return True

        except Exception as error:

            self.classifier = None

            QMessageBox.critical(
                self,
                "AI Model Error",
                "Could not load the AI model.\n\n"
                f"{error}"
            )

            self.status_label.setText(
                "Failed to load AI model."
            )

            return False

        finally:

            self.classify_button.setEnabled(True)

    # =========================================================
    # CLASSIFY SELECTED BALLOT
    # =========================================================

    def _classify_selected(self) -> None:

        item = self.file_list.currentItem()

        if not item:

            QMessageBox.warning(
                self,
                "No image selected",
                "Please select an image first."
            )

            return

        image_path = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not Path(image_path).exists():

            QMessageBox.warning(
                self,
                "Image not found",
                "The selected image could not be found."
            )

            return

        if not self._load_classifier():
            return

        try:

            self.classify_button.setEnabled(False)

            self.status_label.setText(
                "AI is analyzing the ballot..."
            )

            # Analyse ballot using MobileNetV2 V2

            result = self.classifier.classify_ballot(
                image_path
            )

            status = result["status"]

            reason = result.get(
                "reason",
                "No reason provided."
            )

            candidate = (
                result["selected_candidate"] or "None"
            )

            party = (
                result["selected_party"] or "None"
            )

            # Pending manual verification

            if status == "NEEDS REVIEW":

                candidate = "Pending verification"
                party = "Pending verification"

            # Record ballot in Store

            ballot_id = self.store.record_ai_ballot(
                image_path,
                result
            )

            # =================================================
            # STATUS COLOURS
            # =================================================

            status_colors = {
                "VALID": "#4ADE80",
                "INVALID": "#FB7185",
                "NEEDS REVIEW": "#FBBF24",
            }

            status_backgrounds = {
                "VALID": "#102E29",
                "INVALID": "#391D28",
                "NEEDS REVIEW": "#382D17",
            }

            color = status_colors.get(
                status,
                "#94A3B8"
            )

            background = status_backgrounds.get(
                status,
                "#182638"
            )

            # =================================================
            # ALWAYS-VISIBLE CLASSIFICATION SUMMARY
            # =================================================

            self._result_path = image_path

            self.summary_label.setStyleSheet(
                f"""
                QLabel {{
                    background-color: {background};
                    border: 1px solid {color};
                    border-radius: 8px;
                    padding: 12px;
                    color: #E2E8F0;
                }}
                """
            )

            self.summary_label.setText(
                f'<span style="color:{color};'
                f'font-size:22px;">'
                f'<b>{escape(status)}</b></span>'
                f'<br><br>'
                f'<b>Ballot ID:</b> '
                f'{escape(str(ballot_id))}<br>'
                f'<b>Candidate:</b> '
                f'{escape(candidate)}<br>'
                f'<b>Party:</b> '
                f'{escape(party)}<br>'
                f'<b>Reason:</b> '
                f'{escape(reason)}'
            )

            # =================================================
            # VOTING BOX ANALYSIS
            # =================================================

            detection_labels = {
                "empty": "EMPTY",
                "cross": "CLEAR CROSS",
                "uncertain": "UNCLEAR CROSS",
                "invalid_symbol": "INVALID SYMBOL",
            }

            detection_colors = {
                "empty": "#94A3B8",
                "cross": "#4ADE80",
                "uncertain": "#FBBF24",
                "invalid_symbol": "#FB7185",
            }

            result_lines = [
                "<b>Voting Box Analysis</b>",
                ""
            ]

            for index, box in enumerate(
                result["boxes"],
                start=1
            ):

                name = escape(box["candidate"])
                box_party = escape(box["party"])

                raw_label = box["label"]

                label = detection_labels.get(
                    raw_label,
                    raw_label.upper()
                )

                label_color = detection_colors.get(
                    raw_label,
                    "#94A3B8"
                )

                confidence = box["confidence"]

                result_lines.append(
                    f"<b>{index}. {name}</b>"
                )

                result_lines.append(
                    f"Party: {box_party}"
                )

                result_lines.append(
                    f'<span style="color:{label_color};">'
                    f'<b>{escape(label)}</b></span>'
                    f' | {confidence:.2f}%'
                )

                result_lines.append(
                    '<hr style="color:#334155;">'
                )

            # =================================================
            # VERIFICATION MESSAGE
            # =================================================

            if status == "NEEDS REVIEW":

                result_lines.append(
                    '<span style="color:#FBBF24;">'
                    '<b>Manual verification required.</b>'
                    '<br>Please check the Review page.'
                    '</span>'
                )

            elif status == "INVALID":

                result_lines.append(
                    '<span style="color:#FB7185;">'
                    '<b>Sample ballot classified as invalid.</b>'
                    '</span>'
                )

            elif status == "VALID":

                result_lines.append(
                    '<span style="color:#4ADE80;">'
                    '<b>One clear cross detected.</b>'
                    '</span>'
                )

            result_lines.append("")

            result_lines.append(
                "<i>AI prediction on a sample ballot. "
                "Not an official election result.</i>"
            )

            self.results_label.setText(
                "<br>".join(result_lines)
            )

            self.status_label.setText(
                f"Ballot analysis completed: {status}"
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "Classification Error",
                "The ballot could not be classified.\n\n"
                f"{error}"
            )

            self._reset_results()

            self.summary_label.setText(
                "Classification failed."
            )

            self.status_label.setText(
                "Classification failed."
            )

        finally:

            self.classify_button.setEnabled(True)

    # =========================================================
    # REFRESH IMPORTED FILES
    # =========================================================

    def refresh(self) -> None:

        current_path = None

        current = self.file_list.currentItem()

        if current:

            current_path = current.data(
                Qt.ItemDataRole.UserRole
            )

        self.file_list.blockSignals(True)

        self.file_list.clear()

        selected_row = -1

        for index, item in enumerate(
            self.store.data["imported"]
        ):

            row = QListWidgetItem(
                item["name"]
            )

            row.setData(
                Qt.ItemDataRole.UserRole,
                item["path"]
            )

            self.file_list.addItem(row)

            if item["path"] == current_path:

                selected_row = index

        self.count_label.setText(
            f"Imported images: "
            f"{len(self.store.data['imported'])}"
        )

        if selected_row == -1 and self.file_list.count():

            selected_row = 0

        self.file_list.setCurrentRow(selected_row)

        self.file_list.blockSignals(False)

        self._show_preview(selected_row)