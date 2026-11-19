"""Custom exception hierarchy of the importer."""


class HotelImportError(Exception):
    """Base class: `except HotelImportError` catches every importer problem."""


class ConfigurationError(HotelImportError):
    """config.yaml is missing, malformed or has invalid values."""


class DataSourceError(HotelImportError):
    """Input file cannot be opened or decoded."""


class RecordValidationError(HotelImportError):
    """One CSV record is invalid. Keeps line number, field and value."""

    def __init__(self, line: int, field: str, value: object, reason: str) -> None:
        self.line, self.field, self.value, self.reason = line, field, value, reason
        super().__init__(f"line {line}: field '{field}'={value!r} - {reason}")


class ExportError(HotelImportError):
    """Output file could not be written."""
