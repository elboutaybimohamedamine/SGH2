USE sgh;

ALTER TABLE service_requests
  ADD COLUMN client_name VARCHAR(150) NULL AFTER currency_snapshot,
  ADD COLUMN client_id VARCHAR(100) NULL AFTER client_name,
  ADD COLUMN client_languages VARCHAR(255) NULL AFTER client_id,
  ADD COLUMN client_photo VARCHAR(255) NULL AFTER client_languages;

UPDATE service_requests SET status='COMPLETED' WHERE status='PENDING';

-- The application now treats a deleted employee as blocked/inactive.
-- No physical employee row deletion is required because service history references employees.
