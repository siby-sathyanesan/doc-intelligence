-- Runs once, on first creation of the postgres_data volume.
-- Separate database for the Taskiq dashboard (schema isolation from the app).
CREATE DATABASE taskiq_dashboard;
