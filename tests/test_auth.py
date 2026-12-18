import json
import os
import unittest
from unittest.mock import patch

import httpx


test_users = {
    "student@mergington.edu": {
        "password": "student-password",
        "role": "student",
    },
    "teacher": {
        "password": "teacher-password",
        "role": "admin",
    },
}

with patch.dict(
    os.environ,
    {
        "SESSION_SECRET": "test-session-secret-with-at-least-32-characters",
        "AUTH_USERS_JSON": json.dumps(test_users),
    },
):
    from src.app import activities, app


class AuthenticationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )
        for activity in activities.values():
            if "student@mergington.edu" in activity["participants"]:
                activity["participants"].remove("student@mergington.edu")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def login(
        self,
        username="student@mergington.edu",
        password="student-password",
    ):
        return await self.client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )

    async def test_activity_list_remains_public(self):
        response = await self.client.get("/activities")

        self.assertEqual(response.status_code, 200)

    async def test_signup_requires_login_and_uses_authenticated_student(self):
        unauthenticated = await self.client.post(
            "/activities/Chess%20Club/signup?email=other@mergington.edu"
        )
        self.assertEqual(unauthenticated.status_code, 401)

        self.assertEqual((await self.login()).status_code, 200)
        signed_up = await self.client.post(
            "/activities/Chess%20Club/signup?email=other@mergington.edu"
        )

        self.assertEqual(signed_up.status_code, 200)
        participants = activities["Chess Club"]["participants"]
        self.assertIn("student@mergington.edu", participants)
        self.assertNotIn("other@mergington.edu", participants)

    async def test_student_cannot_unregister_another_student(self):
        self.assertEqual((await self.login()).status_code, 200)

        response = await self.client.delete(
            "/activities/Chess%20Club/unregister?email=michael@mergington.edu"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("michael@mergington.edu", activities["Chess Club"]["participants"])

    async def test_student_can_unregister_their_own_registration(self):
        self.assertEqual((await self.login()).status_code, 200)
        self.assertEqual(
            (await self.client.post("/activities/Chess%20Club/signup")).status_code,
            200,
        )

        response = await self.client.delete(
            "/activities/Chess%20Club/unregister"
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            "student@mergington.edu",
            activities["Chess Club"]["participants"],
        )

    async def test_admin_cannot_use_student_registration_routes(self):
        self.assertEqual(
            (await self.login("teacher", "teacher-password")).status_code,
            200,
        )

        response = await self.client.post("/activities/Chess%20Club/signup")

        self.assertEqual(response.status_code, 403)

    async def test_logout_clears_the_authenticated_session(self):
        self.assertEqual((await self.login()).status_code, 200)
        self.assertEqual((await self.client.post("/auth/logout")).status_code, 200)

        response = await self.client.post("/activities/Chess%20Club/signup")

        self.assertEqual(response.status_code, 401)

    async def test_invalid_password_is_rejected(self):
        response = await self.login(password="incorrect")

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
