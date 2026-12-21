"""Guided walkthrough page tests."""

def test_guide_page_is_public(client):
    response = client.get("/guide")

    assert response.status_code == 200
    assert b"How BloodLink works" in response.data
    assert b"WALKTHROUGH" in response.data
    assert b"/static/js/guide.js" in response.data


def test_guide_has_all_workflow_chapters(client):
    response = client.get("/guide")
    body = response.data.decode("utf-8")

    for label in (
        "Sign in",
        "Post a request",
        "Find donors",
        "Ask directly",
        "Contact shared",
        "Offers",
        "Stay ready",
    ):
        assert label in body
    assert body.count('data-scene') == 7
    assert body.count('data-goto=') == 14  # dots + chapter buttons


def test_guide_has_no_inline_event_handlers(client):
    response = client.get("/guide")

    assert b"onclick=" not in response.data


def test_guide_player_script_is_served(client):
    response = client.get("/static/js/guide.js")

    assert response.status_code == 200
    assert b"guidePlayer" in response.data


def test_guide_is_linked_from_nav_and_hero(app, client, make_user, login_as):
    anonymous = client.get("/")
    assert b'href="/guide"' in anonymous.data

    user = make_user(email="guide@example.com", blood_group="A+", is_donor=False)
    auth_client = app.test_client()
    login_as(auth_client, user.email)
    page = auth_client.get("/")

    assert b'href="/guide"' in page.data
    assert b"Play guide video" in page.data


def test_guide_has_video_style_play_overlay(client):
    page = client.get("/guide").data
    script = client.get("/static/js/guide.js").data

    for marker in (
        b'id="guideOverlay"',
        b'id="guideVideoPlay"',
        b'id="guideRestart"',
        b'id="guideTime"',
        b"Play the BloodLink walkthrough",
    ):
        assert marker in page
    assert b"startVideo" in script
    assert b"guideVideoPlay" in script
