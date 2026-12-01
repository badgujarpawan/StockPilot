from app.routers import auth


def test_manager_must_verify_email_before_login(client, monkeypatch):
    sent_email = {}

    def capture_email(to_email, subject, body):
        sent_email["body"] = body
        return False

    monkeypatch.setattr(auth, "send_email", capture_email)

    registration = client.post(
        "/auth/register",
        json={
            "email": "manager@example.com",
            "password": "strong-password-123",
        },
    )
    assert registration.status_code == 201

    login_before_verification = client.post(
        "/auth/login",
        json={
            "email": "manager@example.com",
            "password": "strong-password-123",
        },
    )
    assert login_before_verification.status_code == 403

    token = sent_email["body"].split("verify_token=")[-1]
    verification = client.post(
        "/auth/verify-email",
        json={"token": token},
    )
    assert verification.status_code == 200

    login_after_verification = client.post(
        "/auth/login",
        json={
            "email": "manager@example.com",
            "password": "strong-password-123",
        },
    )
    assert login_after_verification.status_code == 200
    assert login_after_verification.json()["token_type"] == "bearer"


def test_email_address_can_only_register_once(client, monkeypatch):
    monkeypatch.setattr(auth, "send_email", lambda *args: False)

    first = client.post(
        "/auth/register",
        json={
            "email": "manager@example.com",
            "password": "strong-password-123",
        },
    )
    second = client.post(
        "/auth/register",
        json={
            "email": "MANAGER@example.com",
            "password": "another-password-456",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 409