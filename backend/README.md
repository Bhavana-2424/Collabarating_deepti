
# Women-for-Women Services - Module A Backend

## Project Overview

This backend is part of the AI-Driven Women's Safety
Mapping and Women-Led Community Support Network project.

Module A provides a platform for discovering, booking,
and reviewing women-led services.

## Technologies Used

- Python
- FastAPI
- SQLAlchemy
- SQLite
- JWT Authentication
- Argon2 Password Hashing
- Pydantic
- Swagger UI

## Implemented Features

- User registration and login
- JWT-based authentication
- Service provider registration
- Provider searching and filtering
- Service booking
- Booking acceptance and rejection
- Booking completion
- Reviews and ratings
- Provider profile management
- Availability management
- Booking conflict validation
- Administrator-based provider approval
- Role-based access control

## Installation

Run the following commands from the backend folder.

Create a virtual environment:

    python -m venv venv

Activate the virtual environment on Windows:

    venv\Scripts\activate

Install dependencies:

    python -m pip install -r requirements.txt

## Environment Configuration

Create a .env file using .env.example as a reference.

Generate a secret key:

    python -c "import secrets; print(secrets.token_hex(32))"

Set the generated key as SECRET_KEY in the .env file.

## Run the Backend

    python -m uvicorn main:app --reload

## API Documentation

Swagger UI:
http://127.0.0.1:8000/docs

ReDoc:
http://127.0.0.1:8000/redoc

## Database

SQLite is currently used for local development.
Database tables are created automatically when
the application starts.

## Current Limitations

- Administrator approval is prototype-level verification.
- Actual identity verification is not implemented.
- One booking per provider per day is supported.
- Concurrent booking protection needs improvement.
- Customer address privacy requires further refinement.
- Production security and rate limiting are pending.

## Development Status

Module A core backend functionality is implemented
and manually tested using Swagger UI.

Module B integration is pending.
