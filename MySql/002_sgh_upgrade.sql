USE sgh;

ALTER TABLE services
  ADD COLUMN estimated_duration_minutes INT NULL AFTER currency;

ALTER TABLE service_requests
  ADD COLUMN price_snapshot DECIMAL(10,2) NOT NULL DEFAULT 0 AFTER employee_id,
  ADD COLUMN currency_snapshot VARCHAR(10) NOT NULL DEFAULT 'EUR' AFTER price_snapshot;

CREATE TABLE IF NOT EXISTS audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  action VARCHAR(100) NOT NULL,
  entity VARCHAR(100) NULL,
  entity_id INT NULL,
  metadata_json TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_audit_user (user_id),
  INDEX idx_audit_action (action),
  INDEX idx_audit_created (created_at)
);
