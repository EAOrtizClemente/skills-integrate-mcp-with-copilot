"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import hmac
import json
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware


def load_auth_users() -> dict[str, dict[str, str]]:
    raw_users = os.getenv("AUTH_USERS_JSON")
    if not raw_users:
        return {}

    configured_users: object = json.loads(raw_users)
    if not isinstance(configured_users, dict):
        raise ValueError("AUTH_USERS_JSON must be a JSON object")

    users: dict[str, dict[str, str]] = {}
    for username, account in configured_users.items():
        if not isinstance(username, str) or not username:
            raise ValueError("Every configured account must have a username")
        if not isinstance(account, dict):
            raise ValueError(f"Account {username!r} must be a JSON object")

        password = account.get("password")
        role = account.get("role")
        if not isinstance(password, str) or not password:
            raise ValueError(f"Account {username!r} must have a password")
        if not isinstance(role, str) or role not in {"student", "admin"}:
            raise ValueError(
                f"Account {username!r} role must be 'student' or 'admin'"
            )

        users[username] = {"password": password, "role": role}
        if role == "student":
            users[username]["email"] = username

    return users


SESSION_SECRET = os.getenv("SESSION_SECRET")
if SESSION_SECRET and len(SESSION_SECRET) < 32:
    raise ValueError("SESSION_SECRET must contain at least 32 characters")

AUTH_USERS = load_auth_users()
AUTH_CONFIGURED = bool(SESSION_SECRET and AUTH_USERS)

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

if SESSION_SECRET:
    app.add_middleware(
        SessionMiddleware,
        secret_key=SESSION_SECRET,
        max_age=8 * 60 * 60,
        same_site="lax",
        https_only=os.getenv("COOKIE_SECURE", "").lower() == "true",
    )

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


class LoginRequest(BaseModel):
    username: str
    password: str


def get_current_user(request: Request) -> dict[str, str]:
    if not AUTH_CONFIGURED:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured",
        )

    username = request.session.get("username")
    if not isinstance(username, str) or username not in AUTH_USERS:
        raise HTTPException(status_code=401, detail="Authentication required")

    account = AUTH_USERS[username]
    user = {"username": username, "role": account["role"]}
    if "email" in account:
        user["email"] = account["email"]
    return user


def require_student(
    user: dict[str, str] = Depends(get_current_user),
) -> dict[str, str]:
    if user["role"] != "student":
        raise HTTPException(status_code=403, detail="Student role required")
    return user


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.post("/auth/login")
def login(credentials: LoginRequest, request: Request):
    if not AUTH_CONFIGURED:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured",
        )

    account = AUTH_USERS.get(credentials.username)
    password_matches = account is not None and hmac.compare_digest(
        account["password"].encode("utf-8"),
        credentials.password.encode("utf-8"),
    )
    if not password_matches:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    request.session.clear()
    request.session["username"] = credentials.username
    return {
        "username": credentials.username,
        "role": account["role"],
        "email": account.get("email"),
    }


@app.post("/auth/logout")
def logout(request: Request):
    if not AUTH_CONFIGURED:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured",
        )
    request.session.clear()
    return {"message": "Logged out"}


@app.get("/auth/me")
def get_session_user(request: Request):
    if not AUTH_CONFIGURED:
        return {"authenticated": False}

    username = request.session.get("username")
    if not isinstance(username, str) or username not in AUTH_USERS:
        return {"authenticated": False}

    account = AUTH_USERS[username]
    return {
        "authenticated": True,
        "username": username,
        "role": account["role"],
        "email": account.get("email"),
    }


@app.get("/activities")
def get_activities():
    return activities


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    user: dict[str, str] = Depends(require_student),
):
    """Sign up a student for an activity"""
    email = user["email"]

    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    user: dict[str, str] = Depends(require_student),
):
    """Unregister a student from an activity"""
    email = user["email"]

    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
