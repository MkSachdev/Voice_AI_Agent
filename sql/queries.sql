-- 1) Tomorrow's final schedule, grouped by technician (run after postgres_seed.sql).
SELECT
    t.technician_id,
    t.name AS technician,
    f.scheduled_date,
    f.slot,
    f.visit_id,
    c.name AS customer,
    f.status
FROM final_schedule AS f
JOIN technicians AS t ON t.technician_id = f.technician_id
JOIN customers AS c ON c.customer_id = f.customer_id
WHERE f.scheduled_date = CURRENT_DATE + 1
ORDER BY t.technician_id, f.slot;

-- 2) Optional audit query: active duplicate technician slots should return zero rows.
SELECT technician_id, scheduled_date, slot, COUNT(*)
FROM visits
WHERE technician_id IS NOT NULL
  AND status IN ('booked', 'confirmed', 'rescheduled')
GROUP BY technician_id, scheduled_date, slot
HAVING COUNT(*) > 1;

-- 3) Show the saved call responses for a demo call.
SELECT call_id, visit_id, customer_id, event_type, response_text, created_at
FROM call_responses
WHERE call_id = 'case-3'
ORDER BY call_response_id;
