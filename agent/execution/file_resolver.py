from pathlib import Path
from typing import Union


class FileResolver:
    """
    Resolves file paths supplied by execution steps.

    Supports:
        - Filename-only lookup
        - Relative paths
        - Absolute paths
        - Multiple files
        - Recursive search
        - File existence validation
        - Directory validation
        - Ambiguous filename detection

    This service does not interact with Playwright.
    """

    def __init__(
        self,
        test_data_dir: Union[str, Path] = "test_data",
        allowed_directories=None
    ):

        self.test_data_dir = Path(
            test_data_dir
        ).expanduser().resolve()

        if allowed_directories is None:
            allowed_directories = [
                self.test_data_dir
            ]

        self.allowed_directories = [
            Path(directory).expanduser().resolve()
            for directory in allowed_directories
        ]

    # --------------------------------------------------
    # Validate Allowed Directory
    # --------------------------------------------------

    def _is_allowed_path(self, path: Path) -> bool:

        return any(
            path == directory or directory in path.parents
            for directory in self.allowed_directories
        )

    # --------------------------------------------------
    # Validate File
    # --------------------------------------------------

    def _validate_file(self, path: Path) -> Path:

        resolved_path = path.expanduser().resolve()

        if not self._is_allowed_path(resolved_path):
            raise PermissionError(
                f"File path is outside allowed directories: "
                f"{resolved_path}"
            )

        if not resolved_path.exists():
            raise FileNotFoundError(
                f"Upload file not found: {resolved_path}"
            )

        if not resolved_path.is_file():
            raise ValueError(
                f"Upload path is not a file: {resolved_path}"
            )

        return resolved_path

    # --------------------------------------------------
    # Resolve Single File
    # --------------------------------------------------

    def resolve_file(self, file_path: str) -> str:

        if not isinstance(file_path, str):
            raise TypeError(
                "File path must be a string."
            )

        if not file_path.strip():
            raise ValueError(
                "Upload filename cannot be empty."
            )

        requested_path = Path(
            file_path
        ).expanduser()

        # ----------------------------------------------
        # Absolute Path
        # ----------------------------------------------

        if requested_path.is_absolute():

            resolved = self._validate_file(
                requested_path
            )

            return str(resolved)

        # ----------------------------------------------
        # Relative Path
        # ----------------------------------------------

        candidate = (
            self.test_data_dir / requested_path
        ).resolve()

        if candidate.exists():

            resolved = self._validate_file(
                candidate
            )

            return str(resolved)

        # ----------------------------------------------
        # Filename-only Recursive Lookup
        # ----------------------------------------------

        if requested_path.parent == Path("."):

            matches = [
                path.resolve()
                for path in self.test_data_dir.rglob(
                    requested_path.name
                )
                if path.is_file()
                and self._is_allowed_path(
                    path.resolve()
                )
            ]

            if len(matches) == 1:

                return str(
                    self._validate_file(matches[0])
                )

            if len(matches) > 1:

                raise ValueError(
                    "Multiple files found with filename "
                    f"'{requested_path.name}': "
                    f"{[str(path) for path in matches]}"
                )

        # ----------------------------------------------
        # File Not Found
        # ----------------------------------------------

        return str(
            self._validate_file(candidate)
        )

    # --------------------------------------------------
    # Resolve Single or Multiple Files
    # --------------------------------------------------

    def resolve(
        self,
        value: Union[str, list[str]]
    ) -> Union[str, list[str]]:

        if isinstance(value, str):

            return self.resolve_file(value)

        if isinstance(value, list):

            if not value:
                raise ValueError(
                    "Upload file list cannot be empty."
                )

            return [
                self.resolve_file(file_path)
                for file_path in value
            ]

        raise TypeError(
            "Upload value must be a filename "
            "or list of filenames."
        )