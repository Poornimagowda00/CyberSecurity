import json
import os
import urllib.error
import urllib.request


class RenderService:
    def __init__(self):
        self.api_key = os.getenv("RENDER_API_KEY", "")
        self.api_base_url = os.getenv("RENDER_API_BASE_URL", "https://api.render.com/v1").rstrip("/")
        self.frontend_service_id = os.getenv("RENDER_FRONTEND_SERVICE_ID", "")
        self.backend_service_id = os.getenv("RENDER_BACKEND_SERVICE_ID", "")

    def _request(self, path: str):
        request = urllib.request.Request(
            f"{self.api_base_url}{path}",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))

    def _latest_deploy(self, service_id: str):
        response = self._request(f"/services/{service_id}/deploys?limit=1")
        deploys = response if isinstance(response, list) else response.get("deploys", [])
        return deploys[0] if deploys else {}

    def _service_status(self, service_id: str, label: str):
        if not self.api_key:
            return {
                "service": label,
                "configured": False,
                "status": "not_configured",
                "message": "RENDER_API_KEY is not configured",
            }
        if not service_id:
            return {
                "service": label,
                "configured": False,
                "status": "not_configured",
                "message": f"RENDER_{label.upper()}_SERVICE_ID is not configured",
            }
        try:
            service = self._request(f"/services/{service_id}")
            deploy = self._latest_deploy(service_id)
            return {
                "service": label,
                "configured": True,
                "status": deploy.get("status", "unknown"),
                "service_name": service.get("name", ""),
                "service_url": service.get("serviceDetails", {}).get("url", ""),
                "latest_deploy_id": deploy.get("id", ""),
                "latest_deployed_commit": deploy.get("commit", ""),
                "latest_deployment_timestamp": deploy.get("finishedAt") or deploy.get("updatedAt") or deploy.get("createdAt", ""),
                "failure_message": deploy.get("error") or deploy.get("failureReason") or "",
            }
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, OSError) as exc:
            return {
                "service": label,
                "configured": True,
                "status": "error",
                "message": str(exc),
            }

    def status(self):
        return {
            "frontend": self._service_status(self.frontend_service_id, "frontend"),
            "backend": self._service_status(self.backend_service_id, "backend"),
        }


render_service = RenderService()
