import hashlib

from actions_toolkit.dtos.summary_dtos import ErrorScannerRequest, ErrorScannerResponse


class ErrorScanner:
    DEFAULT_ERROR_PATTERNS: list[str] = [
        "Unable to clone",
        "failed to read",
        "repository not found",
        "does not exist",
        "The runs.using key",
        "No such file",
        "Error:",
    ]

    def execute(self, request: ErrorScannerRequest) -> ErrorScannerResponse:
        patterns = request.error_patterns or self.DEFAULT_ERROR_PATTERNS
        seen_hashes: set[str] = set()
        errors: list[str] = []

        for line in request.log_lines:
            if not line or line.isspace():
                continue

            for pattern in patterns:
                if pattern.lower() not in line.lower():
                    continue

                err_hash = hashlib.md5(line.encode()).hexdigest()
                if err_hash in seen_hashes:
                    continue
                seen_hashes.add(err_hash)

                cleaned = line.lstrip()
                cleaned = cleaned.split("] ", 1)[-1] if "] " in cleaned else cleaned
                errors.append(cleaned)
                break

        return ErrorScannerResponse(errors=errors)
