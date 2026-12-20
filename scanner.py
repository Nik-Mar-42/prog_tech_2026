import os


class FileScanner:
    def scan(self, directory):
        for folder, _, filenames in os.walk(directory, onerror=self.raise_error):
            for file_path in filenames:
                yield f"{folder}/{file_path}"

    @staticmethod
    def raise_error(error):
        raise error
