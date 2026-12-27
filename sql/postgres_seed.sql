-- Mock seed data only. CURRENT_DATE + 1 means tomorrow in the database timezone.
INSERT INTO customers (customer_id, name, phone, language) VALUES
('C001', 'Meena Sharma', '+91-90000-00001', 'en'),
('C002', 'Arjun Mehta', '+91-90000-00002', 'en'),
('C003', 'Sunita Rao', '+91-90000-00003', 'hi'),
('C004', 'Imran Khan', '+91-90000-00004', 'en'),
('C005', 'Priya Nair', '+91-90000-00005', 'en'),
('C006', 'Rohan Das', '+91-90000-00006', 'en'),
('C007', 'Kavita Joshi', '+91-90000-00007', 'hi'),
('C008', 'Amit Verma', '+91-90000-00008', 'en'),
('C009', 'Neha Kulkarni', '+91-90000-00009', 'en'),
('C010', 'Suresh Menon', '+91-90000-00010', 'en'),
('C011', 'Waiting Customer One', '+91-90000-00011', 'en'),
('C012', 'Waiting Customer Two', '+91-90000-00012', 'hi'),
('C013', 'Waiting Customer Three', '+91-90000-00013', 'en'),
('C014', 'Waiting Customer Four', '+91-90000-00014', 'en')
ON CONFLICT DO NOTHING;

INSERT INTO technicians (technician_id, name, skills) VALUES
('T01', 'Ravi Kumar', ARRAY['AC', 'refrigerator', 'washing machine']),
('T02', 'Neha Patil', ARRAY['AC', 'microwave', 'washing machine']),
('T03', 'Vikram Singh', ARRAY['refrigerator', 'washing machine', 'microwave'])
ON CONFLICT DO NOTHING;

INSERT INTO visits (visit_id, customer_id, technician_id, scheduled_date, slot, appliance, status) VALUES
('V001', 'C001', 'T01', CURRENT_DATE + 1, '09:00-10:00', 'AC', 'booked'),
('V002', 'C002', 'T02', CURRENT_DATE + 1, '09:00-10:00', 'washing machine', 'booked'),
('V003', 'C003', 'T03', CURRENT_DATE + 1, '09:00-10:00', 'washing machine', 'booked'),
('V004', 'C004', 'T01', CURRENT_DATE + 1, '10:00-11:00', 'refrigerator', 'booked'),
('V005', 'C005', 'T02', CURRENT_DATE + 1, '10:00-11:00', 'refrigerator', 'booked'),
('V006', 'C006', 'T03', CURRENT_DATE + 1, '10:00-11:00', 'microwave', 'booked'),
('V007', 'C007', 'T01', CURRENT_DATE + 1, '11:00-12:00', 'AC', 'booked'),
('V008', 'C008', 'T02', CURRENT_DATE + 1, '11:00-12:00', 'washing machine', 'booked'),
('V009', 'C009', 'T03', CURRENT_DATE + 1, '11:00-12:00', 'refrigerator', 'booked'),
('V010', 'C010', 'T03', CURRENT_DATE + 1, '13:00-14:00', 'washing machine', 'booked')
ON CONFLICT DO NOTHING;

INSERT INTO waiting_list (waitlist_id, customer_id, appliance, preferred_slot, status) VALUES
('WL001', 'C011', 'AC', '09:00-10:00', 'waiting'),
('WL002', 'C012', 'refrigerator', '10:00-11:00', 'waiting'),
('WL003', 'C013', 'washing machine', '09:00-10:00', 'waiting'),
('WL004', 'C014', 'microwave', '14:00-15:00', 'waiting')
ON CONFLICT DO NOTHING;

INSERT INTO final_schedule (visit_id, customer_id, technician_id, scheduled_date, slot, status, reason)
SELECT visit_id, customer_id, technician_id, scheduled_date, slot, status, 'Seeded tomorrow schedule'
FROM visits
ON CONFLICT DO NOTHING;
