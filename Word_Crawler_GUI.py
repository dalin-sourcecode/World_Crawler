import os
import sys
import logging
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                            QProgressBar, QTextEdit, QFileDialog, QFrame,
                            QCheckBox, QScrollArea, QGridLayout)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPalette, QColor
from WORD_SEARCHER_CLASS_BASED import WordSearcher

# Configure logging
def setup_logging():
    # Create logs directory if it doesn't exist
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # Create a timestamp for the log file name
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = f'logs/word_searcher_{timestamp}.log'
    
    # Configure logging format
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logging.info('Logging initialized')

class SearchWorker(QThread):
    progress_updated = pyqtSignal(int)
    count_updated = pyqtSignal(int)
    result_ready = pyqtSignal(str)
    search_completed = pyqtSignal()

    def __init__(self, directory, keyword, extensions, search_non_predefined):
        super().__init__()
        self.directory = directory
        self.keyword = keyword
        self.extensions = extensions
        self.search_non_predefined = search_non_predefined
        self.is_running = True  # Flag to control the search
        logging.info(f'SearchWorker initialized with directory: {directory}, keyword: {keyword}, extensions: {extensions}, search_non_predefined: {search_non_predefined}')

    def stop(self):
        """Stop the search operation."""
        self.is_running = False
        logging.info('Search operation stopped by user')

    def run(self):
        try:
            logging.info('Starting search operation')
            def progress_callback(value):
                try:
                    if not self.is_running:
                        return False  # Return False to indicate search should stop
                    # Convert float to int for progress bar
                    int_value = int(value)
                    self.progress_updated.emit(int_value)
                    logging.debug(f'Search progress: {int_value}%')
                    return True
                except (TypeError, ValueError) as e:
                    logging.error(f'Invalid progress value type: {type(value)}, value: {value}', exc_info=True)
                    # Emit 0 as fallback
                    self.progress_updated.emit(0)
                    return True
            
            def count_callback(count):
                try:
                    if not self.is_running:
                        return False  # Return False to indicate search should stop
                    self.count_updated.emit(count)
                    logging.debug(f'Files scanned: {count}')
                    return True
                except (TypeError, ValueError) as e:
                    logging.error(f'Invalid count value type: {type(count)}, value: {count}', exc_info=True)
                    # Emit 0 as fallback
                    self.count_updated.emit(0)
                    return True
            
            searcher = WordSearcher(self.directory, self.keyword, progress_callback, count_callback)
            searcher.set_extensions(self.extensions)  # Set the extensions to search for
            searcher.search_non_predefined = self.search_non_predefined  # Set whether to search non-predefined extensions
            
            # Override the print function to use our signal
            def custom_print(*args, **kwargs):
                try:
                    if not self.is_running:
                        return False  # Return False to indicate search should stop
                    message = ' '.join(str(arg) for arg in args)
                    self.result_ready.emit(message)
                    logging.info(f'Search result: {message}')
                    return True
                except Exception as e:
                    logging.error(f'Error in custom_print: {str(e)}', exc_info=True)
                    return True
            
            # Store original print function
            original_print = print
            
            # Replace print function temporarily
            import builtins
            builtins.print = custom_print
            
            # Run the search
            searcher.scan_files()
            
            # Restore original print function
            builtins.print = original_print
            
            if self.is_running:
                logging.info('Search operation completed successfully')
            else:
                logging.info('Search operation stopped by user')
            
            self.search_completed.emit()
            
        except Exception as e:
            error_msg = f"Error during search: {str(e)}"
            logging.error(error_msg, exc_info=True)
            self.result_ready.emit(error_msg)
            self.search_completed.emit()

class WordSearcherGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        logging.info('Initializing WordSearcherGUI')
        self.setWindowTitle("Word Searcher GUI")
        self.setMinimumSize(800, 600)
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Directory selection
        dir_frame = QFrame()
        dir_frame.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        dir_layout = QHBoxLayout(dir_frame)
        
        dir_label = QLabel("Directory Selection:")
        self.dir_path = QLineEdit()
        self.dir_path.setReadOnly(True)
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self.browse_directory)
        
        dir_layout.addWidget(dir_label)
        dir_layout.addWidget(self.dir_path)
        dir_layout.addWidget(browse_button)
        
        # Keyword input
        keyword_frame = QFrame()
        keyword_frame.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        keyword_layout = QHBoxLayout(keyword_frame)
        
        keyword_label = QLabel("Search Keyword:")
        self.keyword_entry = QLineEdit()
        
        keyword_layout.addWidget(keyword_label)
        keyword_layout.addWidget(self.keyword_entry)
        
        # File extensions selection
        extensions_frame = QFrame()
        extensions_frame.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        extensions_layout = QVBoxLayout(extensions_frame)
        
        extensions_label = QLabel("File Extensions to Search:")
        extensions_layout.addWidget(extensions_label)
        
        # Manual extension input
        manual_ext_frame = QFrame()
        manual_ext_layout = QHBoxLayout(manual_ext_frame)
        
        manual_ext_label = QLabel("Additional Extensions (semicolon-separated):")
        self.manual_ext_entry = QLineEdit()
        self.manual_ext_entry.setPlaceholderText("e.g., .pdf;.doc;.xls")
        
        manual_ext_layout.addWidget(manual_ext_label)
        manual_ext_layout.addWidget(self.manual_ext_entry)
        extensions_layout.addWidget(manual_ext_frame)
        
        # Add checkbox for searching non-predefined extensions
        self.search_non_predefined = QCheckBox("Search files with non-predefined extensions")
        self.search_non_predefined.setChecked(True)  # Default to True
        extensions_layout.addWidget(self.search_non_predefined)
        
        # Create scroll area for extensions
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameStyle(QFrame.Shape.NoFrame)
        
        # Create widget to hold checkboxes
        extensions_widget = QWidget()
        extensions_grid = QGridLayout(extensions_widget)
        
        # Define extensions by category
        self.extension_categories = {
            "Microsoft Office": [
                '.doc', '.docx', '.docm', '.dot', '.dotx', '.dotm',  # Word
                '.xls', '.xlsx', '.xlsm', '.xlt', '.xltx', '.xltm',  # Excel
                '.ppt', '.pptx', '.pptm', '.pot', '.potx', '.potm',  # PowerPoint
                '.accdb', '.accde', '.accdt', '.accdr',  # Access
                '.pst', '.ost', '.msg', '.eml',  # Outlook
                '.pub', '.pubx',  # Publisher
                '.vsd', '.vsdx', '.vss', '.vssx', '.vst', '.vstx',  # Visio
                '.one', '.onetoc2', '.onepkg'  # OneNote
            ],
            "Text and Code": [
                '.txt', '.py', '.java', '.cpp', '.c', '.h', '.hpp', '.cs', '.js', '.html',
                '.css', '.xml', '.json', '.yaml', '.yml', '.md', '.ini', '.conf', '.log', '.csv',
                '.php', '.rb', '.swift', '.kt', '.go', '.rs', '.ts', '.tsx', '.vue', '.scala',
                '.r', '.m', '.sh', '.bash', '.ps1', '.bat', '.cmd', '.sql', '.pl', '.pm'
            ],
            "Documents": [
                '.pdf', '.epub', '.mobi', '.azw3', '.djvu', '.fb2', '.lit', '.prc',
                '.rtf', '.odt', '.ods', '.odp', '.odg', '.odf', '.sxw', '.sxc', '.sxi',
                '.sxd', '.pages', '.numbers', '.key', '.tex', '.latex', '.wpd', '.wps'
            ],
            "Images": [
                '.pspimage', '.psd', '.jpg', '.jpeg', '.png', '.tiff', '.heic', '.gif',
                '.bmp', '.webp', '.svg', '.ai', '.eps', '.raw', '.cr2', '.nef', '.arw',
                '.dng', '.ico', '.cur', '.tga', '.xcf', '.kra', '.ora', '.cdr'
            ],
            "Archives": [
                '.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz', '.lzma', '.iso',
                '.dmg', '.tgz', '.tbz2', '.txz', '.lz', '.lz4', '.zst', '.zstd'
            ],
            "Media": [
                '.mp3', '.wav', '.flac', '.m4a', '.aac', '.ogg', '.wma', '.aiff',
                '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v',
                '.mpg', '.mpeg', '.3gp', '.3g2', '.m2v', '.mxf', '.vob'
            ],
            "Databases": [
                '.db', '.sqlite', '.sqlite3', '.mdb', '.sql', '.dbf', '.mdf', '.ldf',
                '.ndf', '.bak', '.backup', '.dump', '.restore', '.db-shm', '.db-wal'
            ],
            "Virtual Machines": [
                '.vmdk', '.vdi', '.vhd', '.vhdx', '.qcow2', '.raw', '.img', '.iso',
                '.ova', '.ovf', '.vmx', '.vmsd', '.vmsn', '.vmss', '.vmtm', '.vmxf'
            ]
        }
        
        # Create checkboxes for each extension, organized by category
        self.extension_checkboxes = {}
        self.category_checkboxes = {}  # Store category select all checkboxes
        row = 0
        
        for category, extensions in self.extension_categories.items():
            # Add category label and select all checkbox
            category_frame = QFrame()
            category_layout = QHBoxLayout(category_frame)
            category_layout.setContentsMargins(0, 0, 0, 0)
            
            category_label = QLabel(f"<b>{category}</b>")
            category_label.setStyleSheet("color: #4CAF50; margin-top: 10px; font-size: 14px; font-weight: bold;")
            
            # Create select all checkbox for this category
            select_all = QCheckBox("Select All")
            select_all.setChecked(False)
            select_all.stateChanged.connect(lambda state, cat=category: self.select_category_extensions(cat, state))
            self.category_checkboxes[category] = select_all
            
            category_layout.addWidget(category_label)
            category_layout.addWidget(select_all)
            category_layout.addStretch()
            
            extensions_grid.addWidget(category_frame, row, 0, 1, 4)
            row += 1
            
            # Add checkboxes for this category
            for i, ext in enumerate(extensions):
                checkbox = QCheckBox(ext)
                checkbox.setChecked(False)
                checkbox.stateChanged.connect(lambda state, cat=category: self.update_category_select_all(cat))
                self.extension_checkboxes[ext] = checkbox
                extensions_grid.addWidget(checkbox, row + (i // 4), i % 4)
            row += (len(extensions) + 3) // 4  # Move to next row after category
        
        scroll.setWidget(extensions_widget)
        extensions_layout.addWidget(scroll)
        
        # Search button
        button_layout = QHBoxLayout()
        self.search_button = QPushButton("Start Search")
        self.search_button.clicked.connect(self.start_search)
        self.stop_button = QPushButton("Stop Search")
        self.stop_button.clicked.connect(self.stop_search)
        self.stop_button.setEnabled(False)  # Initially disabled
        
        button_layout.addWidget(self.search_button)
        button_layout.addWidget(self.stop_button)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        
        # Counter Label
        self.counter_label = QLabel("Files Scanned: 0")
        self.counter_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        
        # Results display
        results_frame = QFrame()
        results_frame.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        results_layout = QVBoxLayout(results_frame)
        
        results_label = QLabel("Search Results:")
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        
        results_layout.addWidget(results_label)
        results_layout.addWidget(self.results_text)
        
        # Add all widgets to main layout
        main_layout.addWidget(dir_frame)
        main_layout.addWidget(keyword_frame)
        main_layout.addWidget(extensions_frame)
        main_layout.addLayout(button_layout)  # Add button layout instead of just search button
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.counter_label)
        main_layout.addWidget(results_frame)
        
        # Set dark theme
        self.set_dark_theme()
        
        # Initialize search worker
        self.search_worker = None
        logging.info('WordSearcherGUI initialization completed')

    def set_dark_theme(self):
        try:
            logging.debug('Setting up dark theme')
            palette = QPalette()
            palette.setColor(QPalette.ColorRole.Window, QColor(43, 43, 43))
            palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.Base, QColor(60, 63, 65))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor(43, 43, 43))
            palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.Button, QColor(60, 63, 65))
            palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
            palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
            palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
            palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
            palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
            
            self.setPalette(palette)
            
            # Set stylesheet for additional styling
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #2b2b2b;
                }
                QFrame {
                    background-color: #2b2b2b;
                }
                QLabel {
                    color: white;
                }
                QLineEdit {
                    background-color: #3c3f41;
                    color: white;
                    border: 1px solid #555555;
                    padding: 5px;
                }
                QPushButton {
                    background-color: #3c3f41;
                    color: white;
                    border: none;
                    padding: 5px 15px;
                    border-radius: 3px;
                }
                QPushButton:hover {
                    background-color: #4c5052;
                }
                QPushButton:disabled {
                    background-color: #2b2b2b;
                }
                QProgressBar {
                    border: 1px solid #555555;
                    border-radius: 3px;
                    text-align: center;
                    background-color: #3c3f41;
                }
                QProgressBar::chunk {
                    background-color: #4CAF50;
                }
                QTextEdit {
                    background-color: #3c3f41;
                    color: white;
                    border: 1px solid #555555;
                }
                QCheckBox {
                    color: white;
                }
                QCheckBox::indicator {
                    width: 15px;
                    height: 15px;
                }
                QCheckBox::indicator:unchecked {
                    border: 1px solid #555555;
                    background-color: #3c3f41;
                }
                QCheckBox::indicator:checked {
                    border: 1px solid #4CAF50;
                    background-color: #4CAF50;
                }
                QScrollArea {
                    border: none;
                }
            """)
            logging.debug('Dark theme setup completed')
        except Exception as e:
            logging.error(f'Error setting up dark theme: {str(e)}', exc_info=True)

    def browse_directory(self):
        try:
            logging.debug('Opening directory browser')
            directory = QFileDialog.getExistingDirectory(self, "Select Directory")
            if directory:
                self.dir_path.setText(directory)
                logging.info(f'Selected directory: {directory}')
        except Exception as e:
            logging.error(f'Error browsing directory: {str(e)}', exc_info=True)

    def update_results(self, message):
        try:
            self.results_text.append(message)
            self.results_text.verticalScrollBar().setValue(
                self.results_text.verticalScrollBar().maximum()
            )
            logging.debug(f'Updated results with message: {message}')
        except Exception as e:
            logging.error(f'Error updating results: {str(e)}', exc_info=True)

    def select_category_extensions(self, category, state):
        """Select/deselect all extensions in a category."""
        try:
            for ext in self.extension_categories[category]:
                if ext in self.extension_checkboxes:
                    self.extension_checkboxes[ext].setChecked(state == Qt.CheckState.Checked.value)
            logging.debug(f'{"Selected" if state == Qt.CheckState.Checked.value else "Deselected"} all extensions in category: {category}')
        except Exception as e:
            logging.error(f'Error selecting category extensions: {str(e)}', exc_info=True)

    def update_category_select_all(self, category):
        """Update the category's select all checkbox based on individual selections."""
        try:
            category_checkbox = self.category_checkboxes[category]
            all_checked = all(self.extension_checkboxes[ext].isChecked() 
                            for ext in self.extension_categories[category])
            category_checkbox.setChecked(all_checked)
            logging.debug(f'Updated select all checkbox for category: {category}')
        except Exception as e:
            logging.error(f'Error updating category select all checkbox: {str(e)}', exc_info=True)

    def select_all_extensions(self):
        """Select all extension checkboxes and category select all checkboxes."""
        try:
            for checkbox in self.extension_checkboxes.values():
                checkbox.setChecked(True)
            for checkbox in self.category_checkboxes.values():
                checkbox.setChecked(True)
            logging.debug('All extensions and category select all checkboxes selected')
        except Exception as e:
            logging.error(f'Error selecting all extensions: {str(e)}', exc_info=True)

    def get_selected_extensions(self):
        """Get all selected extensions including manually entered ones."""
        selected = []
        # Get checked extensions
        for ext, checkbox in self.extension_checkboxes.items():
            if checkbox.isChecked():
                selected.append(ext)
        
        # Get manually entered extensions
        manual_exts = self.manual_ext_entry.text().strip()
        if manual_exts:
            try:
                # Split by semicolon and clean up each extension
                additional_exts = [ext.strip().lower() for ext in manual_exts.split(';') if ext.strip()]
                # Add only valid extensions (starting with dot)
                selected.extend([ext for ext in additional_exts if ext.startswith('.')])
                logging.debug(f'Added manual extensions: {additional_exts}')
            except Exception as e:
                logging.error(f'Error processing manual extensions: {str(e)}', exc_info=True)
        
        return selected

    def start_search(self):
        try:
            directory = self.dir_path.text()
            keyword = self.keyword_entry.text()
            extensions = self.get_selected_extensions()
            search_non_predefined = self.search_non_predefined.isChecked()
            
            if not directory or not keyword:
                error_msg = "Please select a directory and enter a keyword."
                logging.warning(error_msg)
                self.update_results(error_msg)
                return
            
            if not extensions and not search_non_predefined:
                error_msg = "Please select at least one file extension to search or enable searching non-predefined extensions."
                logging.warning(error_msg)
                self.update_results(error_msg)
                return
            
            logging.info(f'Starting search with directory: {directory}, keyword: {keyword}, extensions: {extensions}, search_non_predefined: {search_non_predefined}')
            
            # Clear previous results
            self.results_text.clear()
            self.progress_bar.setValue(0)
            self.search_button.setEnabled(False)
            self.stop_button.setEnabled(True)  # Enable stop button
            
            # Create and start search worker
            self.search_worker = SearchWorker(directory, keyword, extensions, search_non_predefined)
            self.search_worker.progress_updated.connect(self.progress_bar.setValue)
            self.search_worker.count_updated.connect(
                lambda count: self.counter_label.setText(f"Files Scanned: {count}")
            )
            self.search_worker.result_ready.connect(self.update_results)
            self.search_worker.search_completed.connect(self.search_complete)
            self.search_worker.start()
            logging.debug('Search worker started')
        except Exception as e:
            error_msg = f"Error starting search: {str(e)}"
            logging.error(error_msg, exc_info=True)
            self.update_results(error_msg)

    def stop_search(self):
        """Stop the current search operation."""
        try:
            if self.search_worker and self.search_worker.isRunning():
                self.search_worker.stop()
                self.update_results("\nSearch operation stopped by user.")
                logging.info('Search operation stopped by user')
        except Exception as e:
            logging.error(f'Error stopping search: {str(e)}', exc_info=True)

    def search_complete(self):
        try:
            self.search_button.setEnabled(True)
            self.stop_button.setEnabled(False)  # Disable stop button
            self.progress_bar.setValue(100)
            logging.info('Search completed')
        except Exception as e:
            logging.error(f'Error completing search: {str(e)}', exc_info=True)

if __name__ == "__main__":
    try:
        # Setup logging before creating the application
        setup_logging()
        
        # Create and run the application
        app = QApplication(sys.argv)
        window = WordSearcherGUI()
        window.show()
        logging.info('Application started')
        sys.exit(app.exec())
    except Exception as e:
        logging.critical(f'Critical error in main: {str(e)}', exc_info=True)
        sys.exit(1) 