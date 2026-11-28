-- Calendario completo: LAG(12) corresponde exactamente a doce meses.
WITH RECURSIVE meses(fecha) AS (
 SELECT date(min(fecha),'start of month') FROM observaciones
 UNION ALL SELECT date(fecha,'+1 month') FROM meses WHERE fecha < :ultimo_mes
), mensual AS (
 SELECT s.id_serie,date(o.fecha,'start of month') fecha,AVG(o.valor) nivel,COUNT(o.valor) n_validos
 FROM observaciones o JOIN series s USING(id_serie) JOIN temas t ON s.id_tema=t.id_tema
 WHERE o.fecha<=:corte GROUP BY s.id_serie,date(o.fecha,'start of month')
), panel AS (
 SELECT m.fecha,s.id_serie,a.nivel,coalesce(a.n_validos,0) n_validos
 FROM meses m CROSS JOIN series s LEFT JOIN mensual a ON a.fecha=m.fecha AND a.id_serie=s.id_serie
), rezagos AS (
 SELECT *,LAG(nivel,1) OVER(PARTITION BY id_serie ORDER BY fecha) lag1,
 LAG(nivel,12) OVER(PARTITION BY id_serie ORDER BY fecha) lag12 FROM panel
)
SELECT *,100.0*(nivel/NULLIF(lag12,0)-1) var12,100.0*(nivel/NULLIF(lag1,0)-1) var1 FROM rezagos ORDER BY fecha,id_serie;
