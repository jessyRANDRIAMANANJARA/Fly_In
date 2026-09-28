"""Custom exceptions for parser module."""


class ConfigError(Exception):
    """Exception raised when configuration parsing fails.

    Attributes:
        line_num: Line number where error occurred (1-indexed).
        message: Error description.
    """
    
    def __init__(self, line_num: int, message: str) -> None:
        """Initialize configuration error.
        
        Args:
            line_num: Line number in config file.
            message: Error message.
        """
        self.line_num: int = line_num
        super().__init__(f"Line {line_num}: {message}")
