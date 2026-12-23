SELECT count(*) = 2 AND count(*) FILTER (WHERE id IN (1,2)) = 2
       AND bool_and(stock >= 0 AND stock + (
           SELECT count(*) FROM reservations r
           WHERE r.ticket = t.id AND state = 'confirmed'
       ) = CASE t.id WHEN 1 THEN 100 WHEN 2 THEN 80 END)
       AND NOT EXISTS (
           SELECT FROM reservations WHERE state NOT IN ('pending','confirmed','sold_out')
       )
FROM tickets t;
