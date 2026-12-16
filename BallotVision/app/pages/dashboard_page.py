"""Election overview with sample metrics, charts, and system status."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.utils import format_number
from app.widgets.charts import candidate_bar_chart, classification_chart
from app.widgets.components import Card, NoticeBar, SectionTitle, StatCard, StatusBadge


class DashboardPage(QScrollArea):
    def __init__(self, store, parent=None) -> None:
        super().__init__(parent)
        self.store = store
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setObjectName("pageScroll")

        body = QWidget()
        body.setObjectName("pageBody")
        self.setWidget(body)
        self.root = QVBoxLayout(body)
        self.root.setContentsMargins(28, 18, 28, 28)
        self.root.setSpacing(16)

        self.root.addWidget(
            NoticeBar( "AI-assisted sample ballot results. Not official election results.",
    "info")
        )

        stats_row = QGridLayout()
        stats_row.setHorizontalSpacing(12)
        
        self.card_total = StatCard(
            "Total Ballots Processed",
            "0",
            "Classified sample ballots"
        )

        self.card_valid = StatCard(
            "Valid Ballots",
            "0",
            "Accepted sample votes"
        )

        self.card_flagged = StatCard(
            "Pending Reviews",
            "0",
            "Need officer verification"
        )

        self.card_accuracy = StatCard(
            "Rejected Ballots",
            "0",
            "Invalid or manually rejected"
        )

        for column, card in enumerate(
            (self.card_total, self.card_valid, self.card_flagged, self.card_accuracy)
        ):
            stats_row.addWidget(card, 0, column)
            stats_row.setColumnStretch(column, 1)
        self.root.addLayout(stats_row)

        charts = QHBoxLayout()
        charts.setSpacing(12)
        self.activity_card = Card()
        self.activity_card.layout.addWidget(
            SectionTitle(
                "Candidate Vote Comparison",
                "Vote totals from classified sample ballots"
            )
        )
        self.activity_holder = QVBoxLayout()
        self.activity_card.layout.addLayout(self.activity_holder, 1)
        self.class_card = Card()
        self.class_card.layout.addWidget(SectionTitle("Ballot Classification", "Valid, rejected, and needs review"))
        self.class_holder = QVBoxLayout()
        self.class_card.layout.addLayout(self.class_holder, 1)
        charts.addWidget(self.activity_card, 3)
        charts.addWidget(self.class_card, 2)
        self.root.addLayout(charts, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        table_card = Card()
        table_card.layout.addWidget(
            SectionTitle(
                "Recent Ballot Processing",
                "Latest AI classification and review results"
            )
        )
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            "Ballot ID",
            "Time",
            "Candidate",
            "Party",
            "Source",
            "Status"
        ])
        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(220)
        table_card.layout.addWidget(self.table)
        bottom.addWidget(table_card, 3)

        status_card = Card()
        status_card.layout.addWidget(SectionTitle("System Status", "Prototype health checks"))
        self.status_grid = QGridLayout()
        self.status_grid.setHorizontalSpacing(12)
        self.status_grid.setVerticalSpacing(14)
        self._status_rows = []
        rows = (
            ("Image Input", "Supported", "success"),
            ("Recognition Engine", "MobileNetV2", "info"),
            ("Audit Log", "Available", "success"),
            ("Data Storage", "In Memory", "warning"),
            ("Model Evaluation", "Pending", "warning"),
        )
        
        for index, (label, value, kind) in enumerate(rows):
            name = QLabel(label)
            name.setObjectName("mutedLabel")
            badge = StatusBadge(value, kind)

            self.status_grid.addWidget(
                name, index, 0
            )

            self.status_grid.addWidget(
                badge,
                index,
                1,
                Qt.AlignmentFlag.AlignRight
            )

        note = QLabel(
            "MobileNetV2 is integrated for sample ballot "
            "classification. The model loads when classification "
            "is requested. Uncertain ballots require human verification."
        )

        note.setObjectName("hintLabel")
        note.setWordWrap(True)

        status_card.layout.addLayout(self.status_grid)
        status_card.layout.addWidget(note)
        status_card.layout.addStretch()

        bottom.addWidget(status_card, 2)
        self.root.addLayout(bottom)



        self.store.changed.connect(self.refresh)
        self.refresh()

    def _replace_chart(self, holder: QVBoxLayout, widget: QWidget) -> None:
        while holder.count():
            item = holder.takeAt(0)
            old = item.widget()
            if old is not None:
                old.deleteLater()
        holder.addWidget(widget)

    
    def refresh(self) -> None:

        # Get AI sample ballot statistics

        data = self.store.get_ai_results()

        stats = data["stats"]

        self.card_total.set_value(
            format_number(stats["total_processed"])
        )

        self.card_valid.set_value(
            format_number(stats["valid"])
        )

        self.card_flagged.set_value(
            format_number(stats["pending_reviews"])
        )

        self.card_accuracy.set_value(
            format_number(stats["rejected"])
        )

        # Candidate vote comparison chart

        self._replace_chart(
            self.activity_holder,
            candidate_bar_chart(data["candidates"])
        )

        # Ballot classification chart

        classification = data["classification"]

        self._replace_chart(
            self.class_holder,
            classification_chart(
                classification["valid"],
                classification["rejected"],
                classification["needs_review"],
            ),
        )

        # Retrieve recorded AI sample ballots

        records = list(
            self.store.data["ai_ballots"].values()
        )

        # Show the latest classified ballots first

        records.sort(
            key=lambda record: record["time"],
            reverse=True
        )

        # Retrieve human verification decisions

        reviewed_ballots = {
            ballot["id"]: ballot
            for ballot in self.store.data["flagged"]
            if ballot.get("ai_generated")
        }

        # Display the latest 10 records

        records = records[:10]

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):

            status = record["status"]
            candidate = record["candidate"]
            party = record["party"]
            source = "AI"

            reviewed = reviewed_ballots.get(
                record["id"]
            )

            # Apply the final human verification result

            if reviewed and reviewed["status"] == "Reviewed":

                status = reviewed.get(
                    "final_result",
                    status
                )

                candidate = reviewed.get(
                    "verified_candidate"
                )

                party = reviewed.get(
                    "verified_party"
                )

                source = "Manual Review"

            values = [
                record["id"],
                record["time"].strftime("%H:%M:%S"),
                candidate or "-",
                party or "-",
                source,
                status,
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                self.table.setItem(
                    row,
                    column,
                    item
                )

       