###########################################################################################################################
import os  # Import the os module for file and directory operations
from builtins import KeyError, OSError, PermissionError, UnicodeDecodeError  # Import various built-in exceptions
from zipfile import BadZipFile  # Import the BadZipFile class from the zipfile module
import docx2txt  # Import the docx2txt module for extracting text from Word documents
from alive_progress import alive_bar  # Import the alive_it method from the alive_progress module for creating progress bars
import logging  # Import the logging module for logging errors

###########################################################################################################################

class WordSearcher:
    def __init__(self, directory, keyword, progress_callback=None, count_callback=None):
        self.directory = directory
        self.keyword = keyword
        self.progress_callback = progress_callback
        self.count_callback = count_callback
        self.extensions = []  # List of extensions to search for
        self.image_extensions = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".ico", ".webp", ".pspimage"}
        self.search_non_predefined = True  # Default to True
        self.count = 0  # Count of successful finds
        self.total_files_searched = 0  # Track total files searched
        self.keyword_found = False
        self.extension_categories = {
            'text': ['.txt', '.doc', '.docx', '.rtf'],
            'image': ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.ico', '.webp', '.pspimage'],
            'audio': ['.mp3', '.wav', '.ogg', '.flac'],
            'video': ['.mp4', '.avi', '.mkv', '.mov'],
            'document': ['.pdf'],
            'spreadsheet': ['.xls', '.xlsx'],
            'presentation': ['.ppt', '.pptx'],
            'code': ['.py', '.java', '.cpp', '.js', '.html', '.css'],
            'archive': ['.zip', '.rar', '.tar', '.gz', '.bz2'],
            'executable': ['.exe', '.dll'],
            'font': ['.ttf', '.otf'],
            'web': ['.html', '.css', '.js'],
            'data': ['.csv', '.json', '.xml'],
            'markdown': ['.md'],
            'executable': ['.exe', '.dll'],
            'font': ['.ttf', '.otf'],
            'web': ['.html', '.css', '.js'],
            'data': ['.csv', '.json', '.xml'],
            'markdown': ['.md']
        }

    def set_extensions(self, extensions):
        """Set the list of file extensions to search for."""
        self.extensions = [ext.lower() for ext in extensions]  # Convert extensions to lowercase

    def should_search_file(self, file_path):
        """Determine if a file should be searched based on its extension."""
        try:
            # Get the file extension
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()
            
            # Skip image files
            if ext in self.image_extensions:
                return False
            
            # If no extensions are specified, search all files
            if not self.extensions:
                return True
            
            # If the extension is not in our predefined list and search_non_predefined is True, allow searching
            all_predefined_extensions = set()
            for category in self.extension_categories.values():
                all_predefined_extensions.update(category)
            
            if ext not in all_predefined_extensions and self.search_non_predefined:
                return True
            
            # Otherwise, only search if the extension is in the selected extensions
            return ext in self.extensions
            
        except Exception as e:
            logging.error(f'Error checking file extension: {str(e)}', exc_info=True)
            return False

    def find_keyword_in_file(self, file_path):
        try:
            with open(file_path, "rb") as f:
                for line in f:
                    if self.keyword in str(line).casefold():
                        print("\n", f"I've found this Text Document @ >>>> {file_path}")
                        return True
            return False
        except (KeyError, BadZipFile, UnicodeDecodeError, PermissionError, OSError):
            return False

    def find_keyword_in_docx(self, file_path):
        try:
            doc = docx2txt.process(file_path)
            if self.keyword in str(doc).casefold():
                print("\n", f"I've found this Word Document @ >>>> {file_path}")
                return True
            return False
        except (KeyError, BadZipFile, UnicodeDecodeError, PermissionError, OSError):
            return False

    def file_finder(self):
        # Count total files first
        total_files = sum([len(files) for _, _, files in os.walk(self.directory)])
        processed_files = 0
        
        for root, directories, files in os.walk(self.directory, onerror=None, followlinks=True):
            # Search in directories
            for directory in directories:
                if self.keyword in directory.casefold():
                    print(f"\nI've found this Directory @ >>>> {os.path.join(root, directory)}")
                    self.keyword_found = True
                processed_files += 1
                if self.progress_callback:
                    if not self.progress_callback((processed_files / total_files) * 100):
                        return self.total_files_searched  # Stop if callback returns False

            # Search in files
            for filename in files:
                file_path = os.path.join(root, filename)
                file_ext = os.path.splitext(file_path)[1].lower()
                
                # Skip image files
                if file_ext in self.image_extensions:
                    processed_files += 1
                    if self.progress_callback:
                        if not self.progress_callback((processed_files / total_files) * 100):
                            return self.total_files_searched  # Stop if callback returns False
                    continue
                
                # Check if we should search this file based on extension
                if not self.should_search_file(file_path):
                    processed_files += 1
                    if self.progress_callback:
                        if not self.progress_callback((processed_files / total_files) * 100):
                            return self.total_files_searched  # Stop if callback returns False
                    continue
                
                self.total_files_searched += 1  # Increment total files counter
                if self.count_callback:
                    if not self.count_callback(self.total_files_searched):
                        return self.total_files_searched  # Stop if callback returns False
                
                if self.find_keyword_in_file(file_path) or self.find_keyword_in_docx(file_path):
                    self.count += 1
                    self.keyword_found = True
                
                processed_files += 1
                if self.progress_callback:
                    if not self.progress_callback((processed_files / total_files) * 100):
                        return self.total_files_searched  # Stop if callback returns False

        if self.keyword_found:
            print("\nYour search was a success!!!")
        else:
            print("\nSorry! That word does not exist in that file structure... Try again with an alternate Root")
        
        return self.total_files_searched  # Return total files searched instead of successful finds

    def scan_files(self):
        total_searched = self.file_finder()
        print(f"\nTotal files searched: {total_searched}")
        print(f"Number of successful finds: {self.count}")

class WordSearcherApp:
    def __init__(self):
        self.searcher = None

    def get_user_input(self):
        big_path = input("Where would you like your search to begin?")
        keyword = input("What word would you like to search for? Lowercase please!!! >>>>")
        return big_path, keyword

    def run(self):
        big_path, keyword = self.get_user_input()
        self.searcher = WordSearcher(big_path, keyword)
        self.searcher.scan_files()

###########################################################################################################################
if __name__ == "__main__":
    app = WordSearcherApp()
    app.run()
########################################################################################################################### 