import httpx
from typing import Dict, Any, Optional
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    RetryError
)

from app.config import settings
from app.utils import get_logger
from app.models import (
    TCExtractInput,
    TCExtractOutput,
    TCSourcesInput,
    TCSourcesOutput,
    TCReportInput,
    TCReportOutput,
)


logger = get_logger(__name__)


class CoreAPIError(Exception):
    """Custom exception for Core API errors."""

    def __init__(self, message: str, status_code: Optional[int] = None, debug_code: str = "CORE_API_ERROR"):
        self.message = message
        self.status_code = status_code
        self.debug_code = debug_code
        super().__init__(self.message)


class CoreAPIClient:
    """Client for communicating with ToolChecker Core API."""

    def __init__(self):
        self.base_url = settings.core_api_base_url.rstrip("/")
        self.api_key = settings.core_api_key
        self.timeout = settings.request_timeout

    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for API requests."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @retry(
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TimeoutException)),
        stop=stop_after_attempt(settings.max_retries + 1),
        wait=wait_exponential(multiplier=settings.retry_backoff_factor, min=1, max=10),
        reraise=True
    )
    async def _make_request(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        request_id: str
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Core API with retry logic.

        Args:
            endpoint: API endpoint path
            payload: Request payload
            request_id: Request ID for logging

        Returns:
            Response data as dictionary

        Raises:
            CoreAPIError: If request fails after retries
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        logger.info(f"Making request to Core API: {url}", extra={"request_id": request_id})

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers=self._get_headers(),
                    timeout=self.timeout
                )

                # Raise exception for 4xx/5xx status codes
                if response.status_code == 429:
                    logger.warning(
                        f"Rate limited by Core API (429), will retry",
                        extra={"request_id": request_id}
                    )
                    response.raise_for_status()
                elif response.status_code >= 500:
                    logger.error(
                        f"Core API server error ({response.status_code}), will retry",
                        extra={"request_id": request_id}
                    )
                    response.raise_for_status()
                elif response.status_code >= 400:
                    error_msg = f"Core API client error: {response.status_code}"
                    logger.error(error_msg, extra={"request_id": request_id})
                    raise CoreAPIError(error_msg, response.status_code, "CORE_API_CLIENT_ERROR")

                data = response.json()
                logger.info(
                    f"Core API request successful: {url}",
                    extra={"request_id": request_id}
                )
                return data

        except httpx.TimeoutException as e:
            logger.error(
                f"Core API request timeout: {url}",
                extra={"request_id": request_id}
            )
            raise CoreAPIError(
                f"Request to Core API timed out after {self.timeout}s",
                debug_code="CORE_API_TIMEOUT"
            )
        except httpx.HTTPStatusError as e:
            raise CoreAPIError(
                f"Core API returned error: {e.response.status_code}",
                e.response.status_code,
                "CORE_API_HTTP_ERROR"
            )
        except RetryError as e:
            logger.error(
                f"Core API request failed after {settings.max_retries} retries",
                extra={"request_id": request_id}
            )
            raise CoreAPIError(
                "Core API request failed after multiple retries",
                debug_code="CORE_API_RETRY_EXHAUSTED"
            )
        except Exception as e:
            logger.exception(
                f"Unexpected error calling Core API: {str(e)}",
                extra={"request_id": request_id}
            )
            raise CoreAPIError(
                f"Unexpected error: {str(e)}",
                debug_code="CORE_API_UNEXPECTED_ERROR"
            )

    async def extract(
        self,
        input_data: TCExtractInput,
        request_id: str
    ) -> TCExtractOutput:
        """
        Call Core API /extract endpoint.

        Args:
            input_data: Extract input data
            request_id: Request ID for logging

        Returns:
            Extract output data
        """
        payload = input_data.model_dump()
        response_data = await self._make_request("/extract", payload, request_id)
        return TCExtractOutput(**response_data)

    async def sources(
        self,
        input_data: TCSourcesInput,
        request_id: str
    ) -> TCSourcesOutput:
        """
        Call Core API /sources endpoint.

        Args:
            input_data: Sources input data
            request_id: Request ID for logging

        Returns:
            Sources output data
        """
        payload = input_data.model_dump()
        response_data = await self._make_request("/sources", payload, request_id)
        return TCSourcesOutput(**response_data)

    async def report(
        self,
        input_data: TCReportInput,
        request_id: str
    ) -> TCReportOutput:
        """
        Call Core API /report endpoint.

        Args:
            input_data: Report input data
            request_id: Request ID for logging

        Returns:
            Report output data
        """
        payload = input_data.model_dump()
        response_data = await self._make_request("/report", payload, request_id)
        return TCReportOutput(**response_data)
