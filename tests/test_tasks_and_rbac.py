from tests.conftest import auth_header

ADMIN = ("admin@test.com", "AdminPass1!")
MANAGER = ("manager@test.com", "ManagerPass1!")
USER = ("user@test.com", "UserPass1!")


def _make_project(client, admin_headers, name="Project", manager_id=None):
    """Create a project as admin, and optionally scope a manager to it."""
    project = client.post("/projects/", json={"name": name}, headers=admin_headers).json()
    if manager_id is not None:
        client.post(f"/projects/{project['id']}/managers/{manager_id}", headers=admin_headers)
    return project


# ---------- Projects ----------

def test_only_admin_can_create_project(client, admin_user, manager_user):
    admin_headers = auth_header(client, *ADMIN)
    r = client.post("/projects/", json={"name": "Project A", "description": "desc"}, headers=admin_headers)
    assert r.status_code == 201

    manager_headers = auth_header(client, *MANAGER)
    r = client.post("/projects/", json={"name": "Project B"}, headers=manager_headers)
    assert r.status_code == 403


def test_duplicate_project_name_returns_409_not_500(client, admin_user):
    admin_headers = auth_header(client, *ADMIN)
    client.post("/projects/", json={"name": "Unique Name"}, headers=admin_headers)
    r = client.post("/projects/", json={"name": "Unique Name"}, headers=admin_headers)
    # Regression test: an unhandled IntegrityError on the unique constraint
    # used to surface as a raw 500. It must be a clean 409.
    assert r.status_code == 409


# ---------- Creating tasks: missing references ----------

def test_create_task_with_nonexistent_project_returns_404_not_500(client, manager_user):
    manager_headers = auth_header(client, *MANAGER)
    r = client.post(
        "/tasks/",
        json={"title": "Orphan task", "project_id": 9999},
        headers=manager_headers,
    )
    # Regression test: this used to reach the database, break the foreign key,
    # and surface as an unhandled 500.
    assert r.status_code == 404
    assert "Project" in r.json()["detail"]


def test_create_task_with_nonexistent_assignee_returns_404(client, admin_user, manager_user):
    admin_headers = auth_header(client, *ADMIN)
    project = _make_project(client, admin_headers, "Real Project")

    manager_headers = auth_header(client, *MANAGER)
    r = client.post(
        "/tasks/",
        json={"title": "Task", "project_id": project["id"], "assigned_to": 9999},
        headers=manager_headers,
    )
    assert r.status_code == 404
    assert "User" in r.json()["detail"]


# ---------- Role-based access ----------

def test_regular_user_only_sees_assigned_tasks(client, admin_user, manager_user, regular_user):
    admin_headers = auth_header(client, *ADMIN)
    # The manager must be scoped to this project before acting on it
    # (see _ensure_can_act_on_project in app/api/tasks.py).
    project = _make_project(client, admin_headers, "Visible Project", manager_user.id)

    manager_headers = auth_header(client, *MANAGER)
    client.post(
        "/tasks/",
        json={"title": "Assigned to user", "project_id": project["id"], "assigned_to": regular_user.id},
        headers=manager_headers,
    )
    client.post(
        "/tasks/",
        json={"title": "Not assigned to user", "project_id": project["id"]},
        headers=manager_headers,
    )

    user_headers = auth_header(client, *USER)
    r = client.get("/tasks/", headers=user_headers)
    assert r.status_code == 200
    assert [t["title"] for t in r.json()] == ["Assigned to user"]


def test_regular_user_cannot_create_task(client, regular_user):
    user_headers = auth_header(client, *USER)
    r = client.post("/tasks/", json={"title": "Nope", "project_id": 1}, headers=user_headers)
    assert r.status_code == 403


def test_regular_user_cannot_open_a_task_assigned_to_someone_else(
    client, admin_user, manager_user, regular_user
):
    admin_headers = auth_header(client, *ADMIN)
    project = _make_project(client, admin_headers, "Private Tasks", manager_user.id)

    manager_headers = auth_header(client, *MANAGER)
    task = client.post(
        "/tasks/",
        json={"title": "Not yours", "project_id": project["id"]},
        headers=manager_headers,
    ).json()

    user_headers = auth_header(client, *USER)
    r = client.get(f"/tasks/{task['id']}", headers=user_headers)
    assert r.status_code == 403


def test_manager_not_assigned_to_a_project_cannot_create_tasks_in_it(
    client, admin_user, manager_user
):
    admin_headers = auth_header(client, *ADMIN)
    project = _make_project(client, admin_headers, "Not Mine")  # manager is NOT scoped here

    manager_headers = auth_header(client, *MANAGER)
    r = client.post(
        "/tasks/",
        json={"title": "Should be blocked", "project_id": project["id"]},
        headers=manager_headers,
    )
    assert r.status_code == 403


# ---------- Updating tasks: optimistic concurrency ----------

def test_patch_with_stale_version_returns_409(client, admin_user):
    admin_headers = auth_header(client, *ADMIN)
    project = _make_project(client, admin_headers, "Versioned")
    task = client.post(
        "/tasks/", json={"title": "Original", "project_id": project["id"]}, headers=admin_headers
    ).json()
    v = task["version"]

    # First edit uses the current version, so it succeeds and the version goes up by one.
    r1 = client.patch(f"/tasks/{task['id']}", json={"title": "Edit A", "version": v}, headers=admin_headers)
    assert r1.status_code == 200
    assert r1.json()["version"] == v + 1

    # Second edit still carries the old version, so it must be rejected, not applied.
    r2 = client.patch(f"/tasks/{task['id']}", json={"title": "Edit B", "version": v}, headers=admin_headers)
    assert r2.status_code == 409
    assert "Version conflict" in r2.json()["detail"]

    # The rejected edit must not have changed anything.
    current = client.get(f"/tasks/{task['id']}", headers=admin_headers).json()
    assert current["title"] == "Edit A"


def test_patch_without_version_is_rejected_with_422(client, admin_user):
    admin_headers = auth_header(client, *ADMIN)
    project = _make_project(client, admin_headers, "Needs Version")
    task = client.post(
        "/tasks/", json={"title": "Original", "project_id": project["id"]}, headers=admin_headers
    ).json()

    r = client.patch(f"/tasks/{task['id']}", json={"title": "No version sent"}, headers=admin_headers)
    assert r.status_code == 422
