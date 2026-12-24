from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QApplication
)

from app.services.ai_recognition import (
    classify_ballot_image
)


class AiClassificationPanel(QWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.image_path = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setSpacing(8)

        # Panel title

        title = QLabel("AI Image Classification")
        title.setObjectName("sectionTitle")

        layout.addWidget(title)

        # Model information

        self.model_label = QLabel(
            "Model: MobileNetV2 V3"
        )

        layout.addWidget(self.model_label)

        # Experimental warning

        warning = QLabel(
            "Experimental AI predictions only. "
            "Does not affect vote counting."
        )

        warning.setWordWrap(True)
        warning.setStyleSheet("color: #F59E0B;")

        layout.addWidget(warning)

        # Classification button

        self.classify_button = QPushButton(
            "Classify Image"
        )

        self.classify_button.setObjectName(
            "primaryButton"
        )

        self.classify_button.setEnabled(False)

        self.classify_button.clicked.connect(
            self.classify
        )

        layout.addWidget(self.classify_button)

        # Ballot status

        self.status_label = QLabel(
            "No image selected."
        )

        self.status_label.setWordWrap(True)

        layout.addWidget(self.status_label)

        # AI predictions

        self.results_label = QLabel(
            "No AI classification performed yet."
        )

        self.results_label.setWordWrap(True)

        self.results_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(self.results_label)

    def set_image(self, image_path):

        self.image_path = image_path

        self.classify_button.setEnabled(
            bool(image_path)
        )

        self.status_label.setText(
            "Ready for AI classification."
        )

        self.status_label.setStyleSheet("")

        self.results_label.setText(
            "Click Classify Image to analyze "
            "the voting boxes."
        )

    def classify(self):

        if not self.image_path:
            return

        self.classify_button.setEnabled(False)

        self.status_label.setText(
            "MobileNetV2 is analyzing the ballot..."
        )

        self.status_label.setStyleSheet(
            "color: #22D3EE;"
        )

        self.results_label.setText("")

        QApplication.setOverrideCursor(
            Qt.CursorShape.WaitCursor
        )

        try:

            result = classify_ballot_image(
                self.image_path
            )

            status = result["status"]

            colors = {
                "VALID": "#34D399",
                "INVALID": "#FB7185",
                "NEEDS REVIEW": "#FBBF24"
            }

            color = colors.get(
                status,
                "#94A3B8"
            )

            self.status_label.setText(
                f"AI Prediction: {status}"
            )

            self.status_label.setStyleSheet(
                f"color: {color};"
                "font-weight: bold;"
                "font-size: 16px;"
            )

            lines = [
                f"Reason: {result['reason']}",
                ""
            ]

            for box in result["boxes"]:

                label = box["label"].replace(
                    "_", " "
                ).title()

                confidence = box["confidence"]

                lines.append(
                    f"Voting Box {box['row']}: "
                    f"{label} ({confidence:.2f}%)"
                )

            lines.append("")

            selected = result["selected_row"]

            if selected is not None:

                lines.append(
                    f"Predicted candidate row: {selected}"
                )

            else:

                lines.append(
                    "Predicted candidate: Not confirmed"
                )

            self.results_label.setText(
                "\n".join(lines)
            )

        except Exception as error:

            self.status_label.setText(
                "AI classification failed."
            )

            self.status_label.setStyleSheet(
                "color: #FB7185;"
            )

            self.results_label.setText(
                str(error)
            )

        finally:

            QApplication.restoreOverrideCursor()

            self.classify_button.setEnabled(True)