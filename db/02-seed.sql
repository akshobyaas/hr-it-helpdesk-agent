-- Fictional seed data for "Northwind Technologies". All names, emails and phones are made up.

INSERT INTO employees (emp_id, full_name, email, phone, department, designation, manager_id, location, date_of_joining, status) VALUES
('E101', 'Priya Raman',     'priya.raman@northwind.example',     '+91 98450 11101', 'Engineering', 'Engineering Manager',   NULL,   'Bengaluru', '2019-06-03', 'active'),
('E102', 'Rahul Menon',     'rahul.menon@northwind.example',     '+91 98450 11102', 'Engineering', 'Software Engineer II',  'E101', 'Bengaluru', '2022-01-17', 'active'),
('E103', 'Ananya Iyer',     'ananya.iyer@northwind.example',     '+91 98450 11103', 'Engineering', 'Software Engineer I',   'E101', 'Mysuru',    '2024-07-01', 'active'),
('E104', 'Karthik Shetty',  'karthik.shetty@northwind.example',  '+91 98450 11104', 'People Ops',  'HR Business Partner',   NULL,   'Bengaluru', '2020-03-09', 'active'),
('E105', 'Meera Nair',      'meera.nair@northwind.example',      '+91 98450 11105', 'IT',          'IT Support Lead',       NULL,   'Bengaluru', '2018-11-12', 'active'),
('E106', 'Arjun Rao',       'arjun.rao@northwind.example',       '+91 98450 11106', 'Sales',       'Account Executive',     NULL,   'Mumbai',    '2023-02-20', 'active'),
('E107', 'Sneha Kulkarni',  'sneha.kulkarni@northwind.example',  '+91 98450 11107', 'Finance',     'Financial Analyst',     NULL,   'Pune',      '2021-09-06', 'on_notice'),
('E108', 'Vikram Hegde',    'vikram.hegde@northwind.example',    '+91 98450 11108', 'Engineering', 'Intern',                'E101', 'Mysuru',    '2026-08-01', 'active');

INSERT INTO leave_balances (emp_id, leave_year, leave_type, entitled, carried_fwd, used) VALUES
('E101', 2026, 'casual', 12, 0, 7),   ('E101', 2026, 'sick', 10, 0, 2),  ('E101', 2026, 'earned', 18, 22, 25),
('E102', 2026, 'casual', 12, 0, 9),   ('E102', 2026, 'sick', 10, 0, 4),  ('E102', 2026, 'earned', 18, 6, 11),
('E103', 2026, 'casual', 12, 0, 3),   ('E103', 2026, 'sick', 10, 0, 1),  ('E103', 2026, 'earned', 18, 4, 5),
('E104', 2026, 'casual', 12, 0, 12),  ('E104', 2026, 'sick', 10, 0, 6),  ('E104', 2026, 'earned', 18, 30, 14),
('E105', 2026, 'casual', 12, 0, 5),   ('E105', 2026, 'sick', 10, 0, 0),  ('E105', 2026, 'earned', 18, 12, 20),
('E106', 2026, 'casual', 12, 0, 2),   ('E106', 2026, 'sick', 10, 0, 3),  ('E106', 2026, 'earned', 18, 0, 8),
('E107', 2026, 'casual', 12, 0, 10),  ('E107', 2026, 'sick', 10, 0, 7),  ('E107', 2026, 'earned', 18, 9, 21),
('E108', 2026, 'casual', 5, 0, 1),    ('E108', 2026, 'sick', 4, 0, 0),   ('E108', 2026, 'earned', 0, 0, 0);

INSERT INTO leave_requests (emp_id, leave_type, start_date, end_date, days, status) VALUES
('E102', 'earned', '2026-12-24', '2026-12-31', 5, 'approved'),
('E102', 'casual', '2027-01-12', '2027-01-12', 1, 'pending'),
('E103', 'sick',   '2026-11-03', '2026-11-03', 1, 'approved'),
('E106', 'earned', '2026-12-21', '2026-12-23', 3, 'pending');

INSERT INTO it_assets (asset_id, emp_id, asset_type, model, serial_no, assigned_on, warranty_until, status) VALUES
('LT-2201', 'E102', 'laptop',  'Dell Latitude 7440',     'DL7440-88213', '2024-01-10', '2027-01-09', 'assigned'),
('MN-0912', 'E102', 'monitor', 'Dell P2723QE 27"',       'P27-55102',    '2024-01-10', '2027-01-09', 'assigned'),
('LT-2310', 'E103', 'laptop',  'Lenovo ThinkPad T14 G4', 'TP14-30019',   '2024-07-01', '2027-06-30', 'assigned'),
('LT-1904', 'E101', 'laptop',  'Apple MacBook Pro 14',   'MBP14-11873',  '2023-03-15', '2026-03-14', 'in_repair'),
('LT-2455', 'E108', 'laptop',  'Lenovo ThinkPad E14',    'TPE14-77310',  '2026-08-01', '2029-07-31', 'assigned'),
('HS-0333', 'E106', 'headset', 'Jabra Evolve2 65',       'JB65-40021',   '2023-02-20', '2025-02-19', 'assigned');

INSERT INTO tickets (ticket_id, emp_id, category, priority, summary, status, created_at) VALUES
('TKT-0998', 'E101', 'it', 'high',   'MacBook battery swelling, sent for repair', 'in_progress', '2026-12-08 10:15+05:30'),
('TKT-0999', 'E102', 'it', 'medium', 'VPN disconnects every 30 minutes',          'open',        '2026-12-11 16:40+05:30');
