# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign in with a student or administrator account
- Sign up for activities as the signed-in student
- Unregister yourself from activities

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements-dev.txt
   ```

2. Configure a session key and user accounts. Do not commit these values:

   ```sh
   export SESSION_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
   export AUTH_USERS_JSON='{"teacher":{"password":"replace-with-a-strong-password","role":"admin"},"student@mergington.edu":{"password":"replace-with-a-strong-password","role":"student"}}'
   ```

   Student usernames are also their email addresses. Set `COOKIE_SECURE=true` when serving the application over HTTPS.

3. Run the application:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                | Description                                               |
| ------ | --------------------------------------- | --------------------------------------------------------- |
| POST   | `/auth/login`                           | Sign in with a configured username and password           |
| POST   | `/auth/logout`                          | Sign out                                                   |
| GET    | `/auth/me`                              | Get the current sign-in state                              |
| GET    | `/activities`                           | View activities and their current participants            |
| POST   | `/activities/{activity_name}/signup`    | Sign up the authenticated student                         |
| DELETE | `/activities/{activity_name}/unregister`| Unregister the authenticated student from an activity     |

Run the API tests with `python -m unittest discover -s tests`.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

Account credentials are provided through `AUTH_USERS_JSON`; passwords and `SESSION_SECRET` must be managed outside the repository. Signed session cookies expire after eight hours. Activity data is stored in memory and resets when the server restarts.
