"""Files compliance findings as Asana tasks."""
import logging

import asana
from asana.rest import ApiException

from config import asana_configured, env

log = logging.getLogger(__name__)


def create_asana_task(task_name: str, task_notes: str) -> bool:
    """Create a task in the configured Asana project. Returns True on success."""
    if not asana_configured():
        log.info("Asana not configured; skipping task creation.")
        return False

    configuration = asana.Configuration()
    configuration.access_token = env("ASANA_PAT")
    tasks_api = asana.TasksApi(asana.ApiClient(configuration))
    body = {"data": {"name": task_name, "notes": task_notes, "projects": [env("ASANA_PROJECT_GID")]}}
    try:
        tasks_api.create_task(body, {})
    except ApiException as exc:
        log.error("Asana task creation failed: %s", exc.status)
        return False
    log.info("Created Asana task: %s", task_name)
    return True
