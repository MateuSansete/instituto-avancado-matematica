from app.core.security import create_access_token, hash_password
from app.modules.auth.models import User


def add_user(db_session, *, full_name, email, role, is_active=True):
    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password("test-password"),
        role=role,
        is_active=is_active,
    )
    db_session.add(user)
    db_session.flush()
    return user


def auth_headers(user):
    token = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


def test_health_checks_database(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_login_valid_and_invalid_credentials(client, db_session):
    add_user(
        db_session,
        full_name="Admin",
        email="admin@example.com",
        role="ADMIN",
    )

    valid = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "test-password"},
    )
    invalid = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "wrong-password"},
    )

    assert valid.status_code == 200
    assert valid.json()["token_type"] == "bearer"
    assert invalid.status_code == 401


def test_auth_me_does_not_expose_password_hash(client, db_session):
    user = add_user(
        db_session,
        full_name="Admin",
        email="admin@example.com",
        role="ADMIN",
    )

    response = client.get("/api/v1/auth/me", headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()["email"] == "admin@example.com"
    assert "password_hash" not in response.json()


def test_auth_me_rejects_missing_bearer_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Credenciais inválidas ou expiradas."


def test_admin_can_create_list_filter_and_update_users(client, db_session):
    admin = add_user(
        db_session,
        full_name="Admin",
        email="admin@example.com",
        role="ADMIN",
    )
    headers = auth_headers(admin)
    create_response = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "full_name": "Teacher",
            "email": "teacher@example.com",
            "password": "teacher-password",
            "role": "TEACHER",
            "specialty": "Álgebra",
        },
    )

    assert create_response.status_code == 201
    assert "password_hash" not in create_response.json()
    user_id = create_response.json()["id"]
    duplicate = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "full_name": "Teacher",
            "email": "teacher@example.com",
            "password": "teacher-password",
            "role": "TEACHER",
        },
    )
    filtered = client.get("/api/v1/users?role=TEACHER", headers=headers)
    updated = client.patch(
        f"/api/v1/users/{user_id}",
        headers=headers,
        json={"full_name": "Updated Teacher", "is_active": False},
    )
    inactive_users = client.get("/api/v1/users?is_active=false", headers=headers)

    assert duplicate.status_code == 409
    assert len(filtered.json()) == 1
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Teacher"
    assert updated.json()["is_active"] is False
    assert [user["id"] for user in inactive_users.json()] == [user_id]


def test_teacher_cannot_manage_users(client, db_session):
    teacher = add_user(
        db_session,
        full_name="Teacher",
        email="teacher@example.com",
        role="TEACHER",
    )

    response = client.get("/api/v1/users", headers=auth_headers(teacher))

    assert response.status_code == 403


def test_inactive_user_cannot_login_or_use_token(client, db_session):
    user = add_user(
        db_session,
        full_name="Inactive",
        email="inactive@example.com",
        role="TEACHER",
        is_active=False,
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "test-password"},
    )
    me_response = client.get("/api/v1/auth/me", headers=auth_headers(user))

    assert login_response.status_code == 401
    assert me_response.status_code == 401
