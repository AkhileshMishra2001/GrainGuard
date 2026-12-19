-- Synthetic USD at whole-dollar precision. The same column path changes grain.
CREATE TABLE previous_snapshot(claim_id TEXT PRIMARY KEY, paid_amount INTEGER NOT NULL);
INSERT INTO previous_snapshot VALUES ('CL-01',120),('CL-02',80),('CL-03',120);
CREATE TABLE service(claim_id TEXT, line_id INTEGER, paid_amount INTEGER NOT NULL,
                     PRIMARY KEY(claim_id,line_id));
INSERT INTO service VALUES ('CL-01',1,70),('CL-01',2,50),('CL-02',1,30),
('CL-02',2,30),('CL-02',3,20),('CL-03',1,120);
CREATE TABLE settlement(claim_id TEXT PRIMARY KEY, net_paid_usd INTEGER NOT NULL);
INSERT INTO settlement VALUES ('CL-01',120),('CL-02',80),('CL-03',120);
CREATE VIEW claims AS
SELECT s.claim_id, s.line_id, f.net_paid_usd AS paid_amount
FROM service s JOIN settlement f USING (claim_id);
