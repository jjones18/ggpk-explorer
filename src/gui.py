"""
GGPK Explorer - PyQt6 GUI

A graphical interface for exploring Path of Exile's Content.ggpk archive.
"""

import sys
import os
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
    QPushButton, QFileDialog, QLabel, QSplitter, QProgressBar,
    QMessageBox, QHeaderView, QGroupBox, QLineEdit, QStatusBar,
    QTabWidget, QTextEdit, QMenuBar, QMenu
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QAction, QFont, QIcon

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ggpk import GGPKReader
from ggpk.records import DirectoryRecord, FileRecord
from analysis import GGPKAnalyzer


class LoaderThread(QThread):
    """Background thread for loading GGPK file."""
    progress = pyqtSignal(str)
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    
    def __init__(self, ggpk_path: str):
        super().__init__()
        self.ggpk_path = ggpk_path
        
    def run(self):
        try:
            self.progress.emit("Opening GGPK file...")
            reader = GGPKReader(self.ggpk_path)
            reader.open()
            
            self.progress.emit("Building directory tree...")
            reader.build_tree(show_progress=False)
            
            self.progress.emit("Ready")
            self.finished.emit(reader)
        except Exception as e:
            self.error.emit(str(e))


class AnalyzerThread(QThread):
    """Background thread for analyzing GGPK."""
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, reader: GGPKReader):
        super().__init__()
        self.reader = reader
        
    def run(self):
        try:
            self.progress.emit("Analyzing files...")
            analyzer = GGPKAnalyzer(self.reader)
            result = analyzer.analyze()
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class GGPKExplorerGUI(QMainWindow):
    """Main window for GGPK Explorer."""
    
    def __init__(self):
        super().__init__()
        self.reader: Optional[GGPKReader] = None
        self.current_directory: Optional[DirectoryRecord] = None
        self.ggpk_path: Optional[str] = None
        
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("GGPK Explorer")
        self.setMinimumSize(1200, 700)
        
        # Create menu bar
        self.create_menu_bar()
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Top bar - file selection
        top_bar = QHBoxLayout()
        
        self.path_label = QLabel("No file loaded")
        self.path_label.setStyleSheet("color: #888;")
        top_bar.addWidget(self.path_label, 1)
        
        self.open_btn = QPushButton("Open GGPK...")
        self.open_btn.clicked.connect(self.open_file_dialog)
        top_bar.addWidget(self.open_btn)
        
        layout.addLayout(top_bar)
        
        # Main content - splitter with tree and details
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - directory tree
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        tree_label = QLabel("Directory Tree")
        tree_label.setStyleSheet("font-weight: bold;")
        left_layout.addWidget(tree_label)
        
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemClicked.connect(self.on_tree_item_clicked)
        self.tree.itemExpanded.connect(self.on_tree_item_expanded)
        left_layout.addWidget(self.tree)
        
        splitter.addWidget(left_panel)
        
        # Right panel - tabs for different views
        right_panel = QTabWidget()
        
        # Files tab
        files_widget = QWidget()
        files_layout = QVBoxLayout(files_widget)
        files_layout.setContentsMargins(5, 5, 5, 5)
        
        # Current path
        path_bar = QHBoxLayout()
        path_bar.addWidget(QLabel("Path:"))
        self.current_path_label = QLabel("/")
        self.current_path_label.setStyleSheet("font-family: monospace;")
        path_bar.addWidget(self.current_path_label, 1)
        files_layout.addLayout(path_bar)
        
        # File table
        self.file_table = QTableWidget()
        self.file_table.setColumnCount(4)
        self.file_table.setHorizontalHeaderLabels(["Name", "Type", "Size", "Extension"])
        self.file_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.file_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.file_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.file_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.file_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.file_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.file_table.doubleClicked.connect(self.on_file_double_clicked)
        files_layout.addWidget(self.file_table)
        
        # Extract button
        extract_bar = QHBoxLayout()
        extract_bar.addStretch()
        self.extract_btn = QPushButton("Extract Selected")
        self.extract_btn.setEnabled(False)
        self.extract_btn.clicked.connect(self.extract_selected)
        extract_bar.addWidget(self.extract_btn)
        files_layout.addLayout(extract_bar)
        
        right_panel.addTab(files_widget, "Files")
        
        # Analysis tab
        analysis_widget = QWidget()
        analysis_layout = QVBoxLayout(analysis_widget)
        analysis_layout.setContentsMargins(5, 5, 5, 5)
        
        analyze_btn_bar = QHBoxLayout()
        self.analyze_btn = QPushButton("Run Analysis")
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.clicked.connect(self.run_analysis)
        analyze_btn_bar.addWidget(self.analyze_btn)
        analyze_btn_bar.addStretch()
        
        self.export_btn = QPushButton("Export to CSV...")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self.export_csv)
        analyze_btn_bar.addWidget(self.export_btn)
        analysis_layout.addLayout(analyze_btn_bar)
        
        self.analysis_text = QTextEdit()
        self.analysis_text.setReadOnly(True)
        self.analysis_text.setFont(QFont("Consolas", 10))
        analysis_layout.addWidget(self.analysis_text)
        
        right_panel.addTab(analysis_widget, "Analysis")
        
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 700])
        
        layout.addWidget(splitter)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready - Open a GGPK file to begin")
        
        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
    def create_menu_bar(self):
        """Create the menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        open_action = QAction("Open GGPK...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file_dialog)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        export_action = QAction("Export File List...", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self.export_csv)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def open_file_dialog(self):
        """Open file dialog to select GGPK file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open GGPK File",
            "",
            "GGPK Files (*.ggpk);;All Files (*)"
        )
        
        if file_path:
            self.load_ggpk(file_path)
            
    def load_ggpk(self, path: str):
        """Load a GGPK file in the background."""
        # Close existing reader
        if self.reader:
            self.reader.close()
            self.reader = None
            
        self.ggpk_path = path
        self.path_label.setText(f"Loading: {path}")
        self.path_label.setStyleSheet("color: #f90;")
        
        # Show progress
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        
        # Disable buttons
        self.open_btn.setEnabled(False)
        
        # Clear tree
        self.tree.clear()
        self.file_table.setRowCount(0)
        
        # Start loader thread
        self.loader = LoaderThread(path)
        self.loader.progress.connect(self.on_load_progress)
        self.loader.finished.connect(self.on_load_finished)
        self.loader.error.connect(self.on_load_error)
        self.loader.start()
        
    def on_load_progress(self, message: str):
        """Handle progress updates from loader."""
        self.status_bar.showMessage(message)
        
    def on_load_finished(self, reader: GGPKReader):
        """Handle successful load."""
        self.reader = reader
        self.progress_bar.setVisible(False)
        self.open_btn.setEnabled(True)
        self.analyze_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        self.extract_btn.setEnabled(True)
        
        # Update path label
        file_size = Path(self.ggpk_path).stat().st_size / (1024**3)
        self.path_label.setText(f"{self.ggpk_path} ({file_size:.2f} GB, v{reader.version})")
        self.path_label.setStyleSheet("color: #0a0;")
        
        # Populate tree
        self.populate_tree()
        
        # Show root directory
        if reader.root_directory:
            self.show_directory(reader.root_directory)
            
        self.status_bar.showMessage(f"Loaded successfully - {self.count_items()} items")
        
    def on_load_error(self, error: str):
        """Handle load error."""
        self.progress_bar.setVisible(False)
        self.open_btn.setEnabled(True)
        self.path_label.setText("Load failed")
        self.path_label.setStyleSheet("color: #f00;")
        
        QMessageBox.critical(self, "Error", f"Failed to load GGPK file:\n\n{error}")
        self.status_bar.showMessage("Load failed")
        
    def count_items(self) -> str:
        """Count files and directories."""
        if not self.reader or not self.reader.root_directory:
            return "0 files"
            
        files = sum(1 for _ in self.reader.iter_all_files())
        dirs = sum(1 for _ in self.reader.iter_all_directories())
        return f"{files:,} files, {dirs:,} directories"
        
    def populate_tree(self):
        """Populate the directory tree."""
        self.tree.clear()
        
        if not self.reader or not self.reader.root_directory:
            return
            
        root = self.reader.root_directory
        root_item = QTreeWidgetItem(self.tree, [root.name or "/"])
        root_item.setData(0, Qt.ItemDataRole.UserRole, root)
        
        # Add placeholder children for lazy loading
        if root.children:
            QTreeWidgetItem(root_item, ["Loading..."])
            
        self.tree.addTopLevelItem(root_item)
        root_item.setExpanded(True)
        
    def on_tree_item_expanded(self, item: QTreeWidgetItem):
        """Handle tree item expansion - lazy load children."""
        directory = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(directory, DirectoryRecord):
            return
            
        # Check if already loaded (first child is not "Loading...")
        if item.childCount() == 1 and item.child(0).text(0) == "Loading...":
            item.takeChildren()  # Remove placeholder
            
            # Add actual children
            for child_dir in sorted(directory.children, key=lambda x: x.name.lower()):
                child_item = QTreeWidgetItem(item, [child_dir.name])
                child_item.setData(0, Qt.ItemDataRole.UserRole, child_dir)
                
                # Add placeholder for subdirectories
                if child_dir.children:
                    QTreeWidgetItem(child_item, ["Loading..."])
                    
    def on_tree_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle tree item click."""
        directory = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(directory, DirectoryRecord):
            self.show_directory(directory)
            
    def show_directory(self, directory: DirectoryRecord):
        """Show contents of a directory in the file table."""
        self.current_directory = directory
        self.current_path_label.setText(directory.full_path or "/")
        
        self.file_table.setRowCount(0)
        
        # Add subdirectories
        for d in sorted(directory.children, key=lambda x: x.name.lower()):
            row = self.file_table.rowCount()
            self.file_table.insertRow(row)
            
            name_item = QTableWidgetItem(d.name)
            name_item.setData(Qt.ItemDataRole.UserRole, d)
            self.file_table.setItem(row, 0, name_item)
            self.file_table.setItem(row, 1, QTableWidgetItem("Directory"))
            self.file_table.setItem(row, 2, QTableWidgetItem(f"{len(d.children)} dirs, {len(d.files)} files"))
            self.file_table.setItem(row, 3, QTableWidgetItem(""))
            
        # Add files
        for f in sorted(directory.files, key=lambda x: x.name.lower()):
            row = self.file_table.rowCount()
            self.file_table.insertRow(row)
            
            name_item = QTableWidgetItem(f.name)
            name_item.setData(Qt.ItemDataRole.UserRole, f)
            self.file_table.setItem(row, 0, name_item)
            self.file_table.setItem(row, 1, QTableWidgetItem("File"))
            self.file_table.setItem(row, 2, QTableWidgetItem(self.format_size(f.data_length)))
            self.file_table.setItem(row, 3, QTableWidgetItem(f.extension))
            
    def on_file_double_clicked(self, index):
        """Handle double-click on file table."""
        row = index.row()
        item = self.file_table.item(row, 0)
        if item:
            data = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(data, DirectoryRecord):
                self.show_directory(data)
                # Also expand in tree
                self.expand_to_directory(data)
                
    def expand_to_directory(self, directory: DirectoryRecord):
        """Expand tree to show a directory."""
        # Build path from root
        path = []
        current = directory
        while current:
            path.append(current)
            current = current.parent
        path.reverse()
        
        # Expand each level
        current_item = self.tree.topLevelItem(0)
        for dir_record in path[1:]:  # Skip root
            if current_item:
                current_item.setExpanded(True)
                # Find matching child
                for i in range(current_item.childCount()):
                    child = current_item.child(i)
                    if child.data(0, Qt.ItemDataRole.UserRole) == dir_record:
                        current_item = child
                        break
                        
    def extract_selected(self):
        """Extract selected files."""
        selected = self.file_table.selectedItems()
        if not selected:
            return
            
        # Get selected files
        files_to_extract = []
        for item in selected:
            if item.column() == 0:
                data = item.data(Qt.ItemDataRole.UserRole)
                if isinstance(data, FileRecord):
                    files_to_extract.append(data)
                    
        if not files_to_extract:
            QMessageBox.information(self, "Extract", "Please select files to extract (not directories)")
            return
            
        # Ask for output directory
        output_dir = QFileDialog.getExistingDirectory(self, "Select Output Directory")
        if not output_dir:
            return
            
        # Extract files
        extracted = 0
        for file in files_to_extract:
            try:
                output_path = Path(output_dir) / file.name
                self.reader.extract_file(file, output_path)
                extracted += 1
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to extract {file.name}:\n{e}")
                
        QMessageBox.information(self, "Extract", f"Extracted {extracted} file(s) to:\n{output_dir}")
        
    def run_analysis(self):
        """Run analysis in background."""
        if not self.reader:
            return
            
        self.analyze_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        
        self.analyzer_thread = AnalyzerThread(self.reader)
        self.analyzer_thread.progress.connect(self.on_analysis_progress)
        self.analyzer_thread.finished.connect(self.on_analysis_finished)
        self.analyzer_thread.error.connect(self.on_analysis_error)
        self.analyzer_thread.start()
        
    def on_analysis_progress(self, message: str):
        """Handle analysis progress."""
        self.status_bar.showMessage(message)
        
    def on_analysis_finished(self, result: dict):
        """Handle analysis completion."""
        self.progress_bar.setVisible(False)
        self.analyze_btn.setEnabled(True)
        
        # Format results
        text = self.format_analysis(result)
        self.analysis_text.setPlainText(text)
        self.status_bar.showMessage("Analysis complete")
        
    def on_analysis_error(self, error: str):
        """Handle analysis error."""
        self.progress_bar.setVisible(False)
        self.analyze_btn.setEnabled(True)
        QMessageBox.critical(self, "Error", f"Analysis failed:\n\n{error}")
        
    def format_analysis(self, result: dict) -> str:
        """Format analysis result as text."""
        lines = []
        lines.append("=" * 60)
        lines.append("GGPK ANALYSIS REPORT")
        lines.append("=" * 60)
        lines.append("")
        
        lines.append("OVERVIEW")
        lines.append("-" * 40)
        lines.append(f"Total Files:        {result['total_files']:,}")
        lines.append(f"Total Directories:  {result['total_directories']:,}")
        lines.append(f"Total Content Size: {self.format_size(result['total_size'])}")
        lines.append("")
        
        lines.append("TOP DIRECTORIES BY SIZE")
        lines.append("-" * 40)
        for dir_info in result.get('top_directories', [])[:10]:
            name = dir_info['name'][:30]
            size = self.format_size(dir_info['size'])
            pct = dir_info['percentage']
            lines.append(f"{name:<30} {size:>12} ({pct:5.1f}%)")
        lines.append("")
        
        lines.append("FILE TYPES BY SIZE")
        lines.append("-" * 40)
        for ext_info in result.get('extensions', [])[:15]:
            ext = ext_info['extension'] or "(no ext)"
            ext = ext[:15]
            count = ext_info['count']
            size = self.format_size(ext_info['size'])
            pct = ext_info['percentage']
            lines.append(f"{ext:<15} {count:>8} files  {size:>12} ({pct:5.1f}%)")
        lines.append("")
        
        lines.append("LARGEST FILES")
        lines.append("-" * 40)
        for file_info in result.get('largest_files', [])[:20]:
            path = file_info['path']
            if len(path) > 45:
                path = "..." + path[-42:]
            size = self.format_size(file_info['size'])
            lines.append(f"{path:<45} {size:>12}")
            
        return "\n".join(lines)
        
    def export_csv(self):
        """Export file list to CSV."""
        if not self.reader:
            QMessageBox.information(self, "Export", "Please open a GGPK file first")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export File List",
            "ggpk_files.csv",
            "CSV Files (*.csv);;All Files (*)"
        )
        
        if file_path:
            try:
                analyzer = GGPKAnalyzer(self.reader)
                analyzer.export_file_list(file_path)
                QMessageBox.information(self, "Export", f"File list exported to:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Export failed:\n\n{e}")
                
    def format_size(self, size: int) -> str:
        """Format file size for display."""
        if size >= 1024 * 1024 * 1024:
            return f"{size / (1024**3):.2f} GB"
        elif size >= 1024 * 1024:
            return f"{size / (1024**2):.2f} MB"
        elif size >= 1024:
            return f"{size / 1024:.2f} KB"
        else:
            return f"{size} B"
            
    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About GGPK Explorer",
            "GGPK Explorer v1.0.0\n\n"
            "A tool for exploring Path of Exile's Content.ggpk archive.\n\n"
            "Supports GGPK v3 format.\n\n"
            "Read-only - will never modify your game files."
        )
        
    def closeEvent(self, event):
        """Handle window close."""
        if self.reader:
            self.reader.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Modern look
    
    # Set dark palette (optional - comment out for light theme)
    # from PyQt6.QtGui import QPalette, QColor
    # palette = QPalette()
    # palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
    # palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    # palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
    # palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
    # palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
    # palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
    # palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
    # app.setPalette(palette)
    
    window = GGPKExplorerGUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

